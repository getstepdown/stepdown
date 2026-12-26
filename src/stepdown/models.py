"""Download and locate the pinned embedding model."""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
from collections.abc import Callable, Mapping
from importlib.resources import files
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from .config import BGE_CHECKSUMS, BGE_NAME, BGE_URLS

_CHUNK = 1024 * 1024
_TIMEOUT = 60
# Shipped with the model, because saved artifacts redistribute both.
_LICENSE = files(__package__).joinpath("bge_license.txt").read_text(encoding="utf-8")


def model_directory() -> Path:
    """Return the folder `stepdown download-model` uses by default."""
    configured = os.getenv("STEPDOWN_HOME")
    if configured:
        root = Path(configured).expanduser()
    elif sys.platform == "win32" and os.getenv("LOCALAPPDATA"):
        root = Path(os.environ["LOCALAPPDATA"]) / "stepdown"
    else:
        root = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache").expanduser() / "stepdown"
    return root / "models" / "bge-small-en-v1.5"


def resolve_model(directory: str | Path) -> Path:
    """Expand a model path, or the name `bge-small` once it has been downloaded."""
    path = Path(directory).expanduser()
    if str(directory) != BGE_NAME or path.exists():
        return path.resolve()
    target = model_directory()
    if not all((target / name).is_file() for name in BGE_CHECKSUMS):
        raise FileNotFoundError(
            f"The {BGE_NAME} model is not in {target}. Run `stepdown download-model` once."
        )
    return target.resolve()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _fetch(url: str, target: Path, expected: str, progress: Callable[[str], None]) -> None:
    digest = hashlib.sha256()
    handle, name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")
    partial = Path(name)
    try:
        request = Request(url, headers={"User-Agent": "stepdown"})
        with os.fdopen(handle, "wb") as file, urlopen(request, timeout=_TIMEOUT) as response:
            total, done, shown = int(response.headers.get("Content-Length") or 0), 0, 0
            while chunk := response.read(_CHUNK):
                digest.update(chunk)
                file.write(chunk)
                done += len(chunk)
                if total > 10 * _CHUNK and done * 4 // total > shown:
                    shown = done * 4 // total
                    progress(f"{target.name}: {done // _CHUNK} of {total // _CHUNK} MiB")
        if digest.hexdigest() != expected:
            raise ValueError(
                f"Checksum mismatch for {target.name}. Nothing was installed. Try again, and "
                "report it if it repeats."
            )
        partial.chmod(0o644)
        partial.replace(target)
    except URLError as exc:
        raise OSError(
            f"Could not download {url} ({exc.reason}). On a machine without internet access, copy "
            f"model.onnx and tokenizer.json into {target.parent} yourself."
        ) from exc
    finally:
        partial.unlink(missing_ok=True)


def download_model(
    directory: str | Path | None = None,
    *,
    urls: Mapping[str, str] = BGE_URLS,
    checksums: Mapping[str, str] = BGE_CHECKSUMS,
    progress: Callable[[str], None] = lambda _: None,
) -> Path:
    """Download the pinned BGE-small encoder (128 MiB) and check its SHA-256 sums.

    Files that already match are kept, so calling it again is cheap. Nothing else in
    Stepdown downloads anything.

    Example:
        `path = sd.download_model()` then `step.compile(embedding_model="bge-small")`
    """
    target = Path(directory).expanduser().resolve() if directory else model_directory()
    target.mkdir(parents=True, exist_ok=True)
    for name, expected in checksums.items():
        path = target / name
        if path.is_file() and _sha256(path) == expected:
            progress(f"{name}: already verified")
            continue
        _fetch(urls[name], path, expected, progress)
        progress(f"{name}: verified")
    license_file = target / "LICENSE"
    if not license_file.exists():
        license_file.write_text(_LICENSE, encoding="utf-8")
    return target
