#!/usr/bin/env python3
"""Explicit, free model download; inference never downloads or calls a provider."""

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks.teachers.local import (  # noqa: E402 -- source-checkout CLI bootstrap
    CATALOG,
    default_model_dir,
    sha256_file,
    verify_model,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--manifest", type=Path, default=CATALOG)
    args = parser.parse_args()
    spec = json.loads(args.manifest.read_text())
    root = Path(__file__).resolve().parents[1]
    directory = (args.out or default_model_dir(root, spec)).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    print(f"Free weights: {spec['repo_id']}@{spec['revision']}; license={spec['license']}")
    print(f"Download size: {sum(row['size'] for row in spec['files']) / 1e9:.3f} GB; API spend $0")
    for row in spec["files"]:
        filename = row["filename"]
        if Path(filename).name != filename:
            raise ValueError("Invalid model filename")
        path = directory / filename
        if path.is_file() and not path.is_symlink() and sha256_file(path) == row["sha256"]:
            continue
        if not row["url"].startswith(
            f"https://huggingface.co/{spec['repo_id']}/resolve/{spec['revision']}/"
        ):
            raise ValueError("Model URL must name the pinned public revision")
        part = path.with_suffix(path.suffix + ".part")
        descriptor = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with (
                os.fdopen(descriptor, "wb") as output,
                urlopen(row["url"], timeout=120) as response,
            ):
                while block := response.read(4 * 1024 * 1024):
                    output.write(block)
            if part.stat().st_size != row["size"] or sha256_file(part) != row["sha256"]:
                raise ValueError(f"Download checksum mismatch: {filename}")
            part.replace(path)
        finally:
            part.unlink(missing_ok=True)
        print(f"Verified {filename}", flush=True)
    verify_model(directory, spec)
    print(f"Ready for offline inference: {directory}")


if __name__ == "__main__":
    main()
