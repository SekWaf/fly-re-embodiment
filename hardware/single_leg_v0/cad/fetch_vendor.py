"""Fetch the pinned official reference CAD without licensing it as project code."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

VENDOR = Path(__file__).resolve().parents[1] / "vendor"


def verify(data: bytes, item: dict) -> None:
    if len(data) != item["bytes"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
        raise ValueError(f"Source mismatch for {item['file']}; review upstream manually")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, default=VENDOR)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    for item in json.loads((VENDOR / "download_manifest.json").read_text()):
        if Path(item["file"]).name != item["file"]:
            raise ValueError("Manifest filenames must be basenames")
        target = args.destination / item["file"]
        if target.exists():
            verify(target.read_bytes(), item)
            print(f"verified {target.name}")
            continue
        if args.verify_only:
            raise FileNotFoundError(target)
        request = Request(
            item["download_url"], headers={"User-Agent": "Fly-re-embodiment-CAD/SL0-R1"}
        )
        with urlopen(request, timeout=90) as response:
            data = response.read(item["bytes"] + 1)
        verify(data, item)
        # Exclusive creation protects a concurrent download or local replacement.
        with target.open("xb") as stream:
            stream.write(data)
        print(f"downloaded and verified {target.name}")


if __name__ == "__main__":
    main()
