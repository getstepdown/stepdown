"""Offline CPU inference for a BGE-small ONNX encoder and tokenizer."""

import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from ..models import resolve_model
from .encoding_cache import EncodingCache


class LocalEncoder:
    """Encode text with local `model.onnx` and `tokenizer.json` files.

    Example:
        `encoder = LocalEncoder("data/embeddings/bge-small-en-v1.5")`
    """

    def __init__(
        self,
        directory: str | Path,
        *,
        cache: str | Path | None = None,
        _verified_assets: tuple[bytes, bytes] | None = None,
    ) -> None:
        self.directory = resolve_model(directory)
        files = (self.directory / "model.onnx", self.directory / "tokenizer.json")
        if not all(path.is_file() for path in files):
            raise FileNotFoundError(
                f"Expected local model.onnx and tokenizer.json in {self.directory}. "
                "`stepdown download-model` fetches them."
            )
        # Disable the native uploader before ONNX Runtime initializes.
        # The API call also disables platform telemetry on Windows.
        os.environ["ORT_DISABLE_TELEMETRY"] = "1"
        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as exc:
            raise ImportError("Install stepdown[embed] to use a local ONNX encoder.") from exc

        ort.disable_telemetry_events()
        model, tokenizer = files
        self._tokenizer = (
            Tokenizer.from_file(str(tokenizer))
            if _verified_assets is None
            else Tokenizer.from_str(_verified_assets[1].decode("utf-8"))
        )
        pad_id = self._tokenizer.token_to_id("[PAD]")
        if pad_id is None:
            raise ValueError("The local encoder tokenizer must define a [PAD] token.")
        self._tokenizer.enable_truncation(max_length=256)
        self._tokenizer.enable_padding(pad_id=pad_id, pad_token="[PAD]")
        options = ort.SessionOptions()
        try:
            threads = int(os.getenv("STEPDOWN_ONNX_THREADS", "2"))
        except ValueError as exc:
            raise ValueError("STEPDOWN_ONNX_THREADS must be a positive integer.") from exc
        if threads < 1:
            raise ValueError("STEPDOWN_ONNX_THREADS must be a positive integer.")
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        self._session = ort.InferenceSession(
            str(model) if _verified_assets is None else _verified_assets[0],
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self._inputs = {item.name for item in self._session.get_inputs()}
        self._cache: dict[str, np.ndarray[Any, np.dtype[np.float32]]] | None = None
        self._disk_cache = (
            EncodingCache(cache, files, f"{ort.__version__}:{threads}") if cache else None
        )

    def prepare(self, texts: Sequence[str]) -> None:
        """Cache frozen features for the duration of training and calibration."""
        unique = list(dict.fromkeys(texts))
        self._cache = (
            dict(zip(unique, self._encode(unique, self._disk_cache), strict=True)) if unique else {}
        )

    def finish(self) -> None:
        """Release cached training features before deployment."""
        self._cache = None

    def encode(self, texts: Sequence[str]) -> np.ndarray[Any, np.dtype[np.float32]]:
        """Return unit-normalized CLS embeddings, for example `encoder.encode(["refund"])`."""
        if not texts:
            return np.empty((0, 384), dtype=np.float32)
        if self._cache is not None:
            return np.stack([self._cache[text] for text in texts])
        return self._encode(texts)

    def _encode(
        self, texts: Sequence[str], cache: EncodingCache | None = None
    ) -> np.ndarray[Any, np.dtype[np.float32]]:
        batches = []
        for start in range(0, len(texts), 32):
            batch = texts[start : start + 32]
            path = cache.path(batch) if cache is not None else None
            vectors = (
                cache.read(path, len(batch)) if cache is not None and path is not None else None
            )
            if vectors is not None:
                batches.append(vectors)
                continue
            tokens = self._tokenizer.encode_batch(list(batch))
            inputs = {
                "input_ids": [token.ids for token in tokens],
                "attention_mask": [token.attention_mask for token in tokens],
                "token_type_ids": [token.type_ids for token in tokens],
            }
            feed = {name: np.asarray(inputs[name], dtype=np.int64) for name in self._inputs}
            hidden = self._session.run(["last_hidden_state"], feed)[0]
            cls = np.asarray(hidden[:, 0], dtype=np.float32)
            vectors = cls / np.maximum(np.linalg.norm(cls, axis=1, keepdims=True), 1e-12)
            if cache is not None and path is not None:
                cache.write(path, vectors)
            batches.append(vectors)
        return np.concatenate(batches)
