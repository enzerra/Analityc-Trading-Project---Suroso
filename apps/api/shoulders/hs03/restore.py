"""Opsional. Pulihkan cache publik yang hilang, verifikasi sebelum replay."""

import httpx

from .panels import daily, inputs


def main():
    with httpx.Client(timeout=20) as client:
        for panel in ("base", "v2", "holdout314"):
            hashes = inputs(panel)
            for asset, checksum in hashes.items():
                daily(panel, asset, checksum, client)
            print(panel, len(hashes), "seri terverifikasi")


if __name__ == "__main__":
    main()
