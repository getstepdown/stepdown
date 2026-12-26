"""Offline checks for a first Stepdown installation."""

from __future__ import annotations

import shutil
import sys
from dataclasses import dataclass
from importlib.util import find_spec
from json import loads
from pathlib import Path
from platform import machine

import sklearn

from .artifact import _digest, read_manifest
from .config import BGE_CHECKSUMS as _BGE_CHECKSUMS
from .config import BGE_NAME
from .models import model_directory

_EXTRAS = {
    "embed": ("onnxruntime", "tokenizers"),
    "bench": ("matplotlib", "anthropic", "pytest"),
    "dev": ("pytest", "hypothesis", "ruff", "mypy", "pytest_cov"),
    "sign": ("cryptography",),
    "serve": (),
}
_ENCODER_SPACE = 150 * 1024**2


@dataclass(frozen=True)
class Check:
    """Result of a read-only local environment check."""

    name: str
    status: str
    detail: str


def diagnose(encoder: Path | None, artifact: Path | None) -> list[Check]:
    """Inspect installed extras, the local encoder and optional artifact metadata."""
    version = ".".join(map(str, sys.version_info[:3]))
    checks = [
        Check("Python", "ok", version)
        if sys.version_info >= (3, 10)
        else Check("Python", "error", f"Found {version}. Install Python 3.10 or newer.")
    ]
    extras = dict(_EXTRAS)
    if sys.platform == "darwin" and machine() == "arm64":
        extras["local-teacher"] = ("mlx_lm",)
    else:
        checks.append(Check("local-teacher", "optional", "Available on Apple Silicon macOS."))
    for extra, packages in extras.items():
        missing = [package for package in packages if find_spec(package) is None]
        if missing:
            status = "error" if extra == "embed" and encoder is not None else "optional"
            checks.append(
                Check(extra, status, f"Install stepdown[{extra}] for {', '.join(missing)}.")
            )
        else:
            checks.append(Check(extra, "ok", "Installed."))

    if encoder is None:
        checks.append(
            Check(
                "encoder",
                "optional",
                "Run `stepdown download-model`, then supply --embedding-model bge-small.",
            )
        )
    else:
        named = str(encoder) == BGE_NAME and not encoder.exists()
        encoder = (model_directory() if named else encoder.expanduser()).resolve()
        for filename, expected in _BGE_CHECKSUMS.items():
            path = encoder / filename
            if not path.is_file():
                status = "error"
                detail = f"No {filename} in {encoder}. Run `stepdown download-model`."
            else:
                actual = _digest(path)
                status = "ok" if actual == expected else "warning"
                detail = f"SHA-256 {actual}."
                if status == "warning":
                    detail += " This differs from the documented BGE bundle. Verify its source."
            checks.append(Check(filename, status, detail))

    disk_path = Path.cwd() if encoder is None else encoder
    while not disk_path.is_dir():
        disk_path = disk_path.parent
    free = shutil.disk_usage(disk_path).free
    checks.append(
        Check(
            "disk",
            "ok" if free >= _ENCODER_SPACE else "warning",
            f"{free // 1024**2:,} MiB free. Allow about 150 MiB for the documented encoder.",
        )
    )
    if artifact is None:
        checks.append(Check("scikit-learn", "ok", sklearn.__version__))
    else:
        manifest = read_manifest(artifact)
        manifests = [manifest]
        if manifest.get("artifact_kind") == "structured":
            for filename in manifest["sha256"]:
                if filename.endswith("/manifest.json"):
                    manifests.append(loads((artifact / filename).read_bytes()))
        expected_versions = {
            child.get("sklearn_version")
            for child in manifests
            if child.get("thresholds") is not None
        }
        if expected_versions - {sklearn.__version__}:
            checks.append(
                Check(
                    "artifact",
                    "error",
                    f"Requires scikit-learn {', '.join(sorted(map(str, expected_versions)))}, "
                    f"found {sklearn.__version__}. "
                    "Recompile here or install the matching version.",
                )
            )
        else:
            checks.append(Check("artifact", "ok", "Verified manifest and payload checksums."))
    return checks
