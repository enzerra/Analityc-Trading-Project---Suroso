"""Build the upload tree with just FastAPI, locked dependencies and public assets."""

from pathlib import Path
from shutil import copy2

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "apps" / "api"
DIST = ROOT / "apps" / "web" / "dist"
TARGET = ROOT / ".local" / "xemem-auth"


def stage():
    files = {Path("vercel.json"): ROOT / "deploy" / "vercel.json"}
    for name in ("pyproject.toml", "uv.lock"):
        files[Path(name)] = API / name
    for path in (API / "app").rglob("*.py"):
        files[path.relative_to(API)] = path
    for path in DIST.rglob("*"):
        if path.is_file() and not path.name.startswith("."):
            rel = path.relative_to(DIST)
            target = Path("app/workspace.html") if rel.as_posix() == "workspace/index.html" else Path("public") / rel
            files[target] = path
    for path in TARGET.rglob("*"):
        name = path.relative_to(TARGET)
        if name.parts[0] in {".vercel", ".gitignore"}:
            continue
        if path.is_file() and name not in files:
            raise SystemExit(f"Unexpected file in deploy folder: {name}")
    for name, path in files.items():
        target = TARGET / name
        target.parent.mkdir(parents=True, exist_ok=True)
        copy2(path, target)
    print(f"Staged {len(files)} files in {TARGET}")


if __name__ == "__main__":
    stage()
