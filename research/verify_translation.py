"""Verify the English edition against the recorded Git revision."""

import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = "ab908fe0afd66e66f0749939587fc45685262b07"


def check(condition, path):
    if not condition:
        raise ValueError(f"Translation integrity check failed for {path}")


def detector(source):
    """Replace only the display strings for the 14 rule names before comparing."""
    tree = ast.parse(source)
    assignments = [
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "REASONS"
    ]
    check(len(assignments) == 1, "REASONS")
    messages = assignments[0].value.args[0].args[1]
    check(isinstance(messages, ast.List) and len(messages.elts) == 14, "REASONS")
    for message in messages.elts:
        check(isinstance(message, ast.Constant) and isinstance(message.value, str), "REASONS")
        message.value = ""
    return ast.dump(tree)


def verify():
    manifest = json.loads((ROOT / "research/translation-manifest.json").read_bytes())
    check(manifest["original_commit"] == ORIGINAL, "original commit")
    files = manifest["files"]
    substitutions = {row["original"]: row["english"] for row in files.values()}

    def replace(match):
        digest = match.group().decode()
        return substitutions.get(digest, digest).encode()

    for path, row in files.items():
        original = subprocess.check_output(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT)
        original = original.replace(b"\r\n", b"\n")
        current = (ROOT / path).read_bytes().replace(b"\r\n", b"\n")
        check(hashlib.sha256(original).hexdigest() == row["original"], path)
        check(hashlib.sha256(current).hexdigest() == row["english"], path)
        if path == "apps/api/app/engine/presets.py":
            check(detector(original) == detector(current), path)
        elif not path.endswith(".md"):
            check(re.sub(rb"[0-9a-f]{64}", replace, original) == current, path)
    print(f"Verified {len(files)} files against {ORIGINAL}.")


if __name__ == "__main__":
    verify()
