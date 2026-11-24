"""Pinned, checksummed real FlyWire v783 data; never downloads into Git by default."""

import hashlib
import json
import os
import time
from pathlib import Path
from urllib.request import urlopen

UPSTREAM_SHA = "a3db62f9436074e485c0278290c2164ed6150808"
UPSTREAM_URL = "https://github.com/eonsystemspbc/fly-brain"
DATA_FILES = {
    "2025_Completeness_783.csv": "52b0ac6094cd32c546f8d4c341e094376f48f4e791f8db9b166de5dff8199ea4",
    "2025_Connectivity_783.parquet": "efeb23fb99098e9c390f6869969b2a121a2ee92c833cfc45ecb2c1d8e1af0347",
}


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_connectome(destination=None):
    """Download immutable upstream files atomically and verify their known hashes."""
    destination = Path(
        destination or Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
    ).expanduser()
    destination.mkdir(parents=True, exist_ok=True)
    for name, expected in DATA_FILES.items():
        path = destination / name
        if path.exists():
            if sha256_file(path) != expected:
                raise ValueError(f"Existing data failed SHA256 verification: {path}")
            continue
        temporary = path.with_suffix(path.suffix + ".part")
        for attempt in range(3):
            try:
                with (
                    urlopen(
                        f"https://raw.githubusercontent.com/eonsystemspbc/fly-brain/{UPSTREAM_SHA}/data/{name}",
                        timeout=60,
                    ) as response,
                    temporary.open("wb") as stream,
                ):
                    while chunk := response.read(1024 * 1024):
                        stream.write(chunk)
                if sha256_file(temporary) != expected:
                    raise ValueError(f"Downloaded data failed SHA256 verification: {name}")
                os.replace(temporary, path)
                break
            except (OSError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
    manifest = {
        "kind": "real_flywire_connectome",
        "connectome_version": "783",
        "upstream_repository": UPSTREAM_URL,
        "upstream_commit": UPSTREAM_SHA,
        "upstream_code_license": "GPL-2.0-or-later (paper code separately MIT)",
        "files_sha256": DATA_FILES,
    }
    (destination / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return destination


def validate_manifest(path, allow_synthetic=False):
    manifest = json.loads((Path(path) / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("kind") == "synthetic_test_fixture":
        if not allow_synthetic:
            raise ValueError(
                "synthetic data requires allow_synthetic=True; it is not biological evidence"
            )
        return manifest
    if (
        manifest.get("kind") != "real_flywire_connectome"
        or manifest.get("upstream_commit") != UPSTREAM_SHA
    ):
        raise ValueError("Dataset is not the supported pinned real FlyWire release")
    for name, digest in DATA_FILES.items():
        if sha256_file(Path(path) / name) != digest:
            raise ValueError(f"Dataset SHA256 mismatch: {name}")
    return manifest
