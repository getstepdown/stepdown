"""Exact, local reuse of frozen ONNX feature batches."""

from __future__ import annotations

import hashlib
import os
import platform
from collections.abc import Sequence
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

import numpy as np


class EncodingCache:
    """Cache normalized text hashes together with their exact input batch."""

    def __init__(self, directory: str | Path, model_files: Sequence[Path], runtime: str) -> None:
        identity = hashlib.sha256(
            f"stepdown-onnx-v1:{runtime}:{platform.platform()}:{np.__version__}".encode()
        )
        for path in model_files:
            identity.update(path.name.encode())
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1 << 20), b""):
                    identity.update(block)
        self.directory = Path(directory).expanduser() / identity.hexdigest()
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)

    def path(self, texts: Sequence[str]) -> Path:
        # BGE padding depends on the surrounding requests. Keep batch membership
        # and order in the key so a hit has exactly the original ONNX input.
        digest = hashlib.sha256()
        for text in texts:
            digest.update(hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).digest())
        return self.directory / f"{digest.hexdigest()}.npy"

    def read(self, path: Path, rows: int) -> np.ndarray[Any, np.dtype[np.float32]] | None:
        try:
            if path.stat().st_size > rows * 384 * 4 + 1024:
                return None
            with path.open("rb") as stream:
                array: np.ndarray[Any, np.dtype[np.float32]] = np.load(stream, allow_pickle=False)
                if (
                    array.shape == (rows, 384)
                    and array.dtype == np.float32
                    and np.isfinite(array).all()
                ):
                    return array
        except (OSError, ValueError, EOFError, AttributeError):
            pass
        return None

    def write(self, path: Path, vectors: np.ndarray[Any, np.dtype[np.float32]]) -> None:
        with NamedTemporaryFile(dir=self.directory, delete=False) as stream:
            temporary = Path(stream.name)
            try:
                np.save(stream, vectors, allow_pickle=False)
                stream.close()
                os.replace(temporary, path)
            finally:
                temporary.unlink(missing_ok=True)
