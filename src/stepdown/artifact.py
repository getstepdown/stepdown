"""Versioned, hash-verified artifacts and standalone Python rules."""

from __future__ import annotations

import ast
import hashlib
import inspect
import json
import os
import pickle
import platform
import shutil
import tempfile
import unicodedata
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

import joblib
import numpy as np
import scipy
import sklearn
from scipy.sparse import csr_matrix, issparse

from .calibrate import minimum_zero_error_count
from .config import BGE_CHECKSUMS
from .errors import ArtifactVersionError
from .gate import NoveltyGate, Thresholds
from .model_io import read_model, save_model
from .monitor import ShadowMonitor
from .normalize import NORMALIZATION_VERSION, normalize
from .report import CompileReport
from .runtime import CompiledStep
from .signature import SIGNATURE_FILENAME, verify_manifest
from .step import AsyncTeacher, Teacher, split_teacher
from .structured import FIELD_PROPOSAL_BACKEND, OutputSchema, StructuredStep
from .tiers.embedding import LocalEncoder
from .tiers.model import LocalModel
from .tiers.rules import CodeTier, Rule, ngrams

FORMAT_VERSION = 2
_CLASS_NORMALIZED_FORMAT = 3
_GATED_RULES_FORMAT = 5
_LEGACY_FILES = ("rules.py", "model.joblib", "novelty.npz", "REPORT.md")
_FILES = ("rules.py", "model.json", "model.npz", "novelty.npz", "REPORT.md")
_EMBEDDING_FILES = ("embedding/model.onnx", "embedding/tokenizer.json")
_EMBEDDING_LICENSE = "embedding/LICENSE"


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _render_rules(
    code: CodeTier,
    certified: bool,
    disabled: bool,
    unicode_version: str,
    normalization_version: int,
    gated_rules: bool = False,
) -> str:
    exact = "\n".join(
        f"    {text!r}: {label!r}," for text, label in (code.exact.items() if certified else ())
    )
    rules = "\n".join(
        f"    {(rule.phrase, rule.label, rule.precision, rule.support)!r}," for rule in code.rules
    )
    rule_return = (
        "    # Phrase rules require the novelty reference in the full artifact.\n    return None"
        if gated_rules
        else "    rank = min((_RANKS[gram] for gram in ngrams(text) if gram in _RANKS), "
        "default=len(RULES))\n    return RULES[rank][1] if rank < len(RULES) else None"
    )
    run_doc = (
        "Return a certified exact lookup. Load the full artifact to run phrase rules."
        if gated_rules
        else "Return the certified code label if an exact match or rule applies."
    )
    return f'''"""Stepdown-generated classification rules."""
import unicodedata

NORMALIZATION_VERSION = {normalization_version}
UNICODE_VERSION = {unicode_version!r}
CODE_ENABLED = {bool(certified and not disabled)!r}

# Consistent exact matches take precedence over ranked rules.
EXACT = {{
{exact}
}}
# Entries are ordered by precision, specificity, and support.
RULES = (
{rules}
)
_RANKS = {{rule[0]: rank for rank, rule in enumerate(RULES)}}


{inspect.getsource(normalize)}


{inspect.getsource(ngrams)}


def run(text: str) -> str | None:
    """{run_doc}"""
    if unicodedata.unidata_version != UNICODE_VERSION:
        raise RuntimeError("Incompatible Unicode data version. Recompile the Stepdown artifact.")
    if not CODE_ENABLED:
        return None
    text = normalize(text)
    if text in EXACT:
        return EXACT[text]
{rule_return}
'''


def _save_gate(novelty: NoveltyGate | None, path: Path) -> None:
    if novelty is None:
        np.savez_compressed(path, enabled=False)
        return
    matrix = novelty.reference
    data: dict[str, Any] = {
        "enabled": True,
        "distances": novelty.calibration,
        "k": novelty.k,
        "labels": np.asarray(novelty.reference_labels, dtype=str),
    }
    if novelty.normalize_by_class:
        data["normalize_by_class"] = True
    if issparse(matrix):
        data.update(
            data=matrix.data, indices=matrix.indices, indptr=matrix.indptr, shape=matrix.shape
        )
    else:
        data["embedding_reference"] = matrix
    np.savez_compressed(path, **data)


def save(compiled: CompiledStep, directory: str | Path) -> None:
    """Write an artifact into a new or empty directory, e.g. `save(compiled, "build/tickets")`."""
    from . import __version__

    target = Path(directory).absolute()
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise FileExistsError(f"Artifact destination is not empty: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    report = compiled.report
    normalization_version = compiled._normalization_version
    unicode_version = unicodedata.unidata_version
    with tempfile.TemporaryDirectory(prefix=".stepdown-", dir=target.parent) as temporary:
        staging = Path(temporary) / "artifact"
        staging.mkdir()
        disabled_tiers = set(compiled._disabled_tiers)
        if compiled.monitor is not None:
            disabled_tiers.update(compiled.monitor._disabled_tiers())
        if isinstance(compiled, StructuredStep):
            child_files = ["REPORT.md"]
            if report.coverage:
                for index, field in enumerate(compiled._fields.values()):
                    child = f"field-{index}"
                    save(field, staging / child)
                    child_files.append(f"{child}/manifest.json")
            (staging / "REPORT.md").write_text(report.to_markdown(), encoding="utf-8")
            manifest = {
                "format_version": FORMAT_VERSION,
                "stepdown_version": __version__,
                "artifact_kind": "structured",
                "name": compiled.name,
                "data_hash": compiled._data_hash,
                "monitor_key": compiled._monitor_key,
                "normalization_version": normalization_version,
                "unicode_version": unicode_version,
                "output_schema": compiled.output_schema.source,
                "report": report.to_dict(),
                "disabled_tiers": sorted(disabled_tiers),
                "sha256": {name: _digest(staging / name) for name in child_files},
            }
            (staging / "manifest.json").write_text(
                json.dumps(manifest, ensure_ascii=True, indent=2, allow_nan=False) + "\n",
                encoding="utf-8",
            )
            os.rename(staging, target)
            return
        (staging / "rules.py").write_text(
            _render_rules(
                CodeTier(
                    {
                        text: label
                        for text, label in compiled._code.exact.items()
                        if "label:" + label not in disabled_tiers
                    },
                    compiled._code.rules,
                ),
                report.code_enabled,
                "code" in disabled_tiers or report.model_backend == FIELD_PROPOSAL_BACKEND,
                unicode_version,
                normalization_version,
                gated_rules=compiled._rule_thresholds is not None,
            ),
            encoding="utf-8",
        )
        model = compiled._model
        encoder = model.encoder if model is not None else None
        files: tuple[str, ...] = _FILES
        if encoder is not None:
            (staging / "embedding").mkdir()
            for name in _EMBEDDING_FILES:
                shutil.copyfile(encoder.directory / Path(name).name, staging / name)
            files += _EMBEDDING_FILES
            license_file = encoder.directory / "LICENSE"
            if license_file.is_file():
                shutil.copyfile(license_file, staging / _EMBEDDING_LICENSE)
                files += (_EMBEDDING_LICENSE,)
        save_model(model, staging)
        _save_gate(compiled._novelty, staging / "novelty.npz")
        markdown = report.to_markdown()
        if encoder is not None:
            size = sum((staging / name).stat().st_size for name in _EMBEDDING_FILES)
            markdown += f"\nLocal encoder and tokenizer shared payload size {size / 1e6:.1f} MB.\n"
        (staging / "REPORT.md").write_text(markdown, encoding="utf-8")
        manifest = {
            "format_version": (
                _GATED_RULES_FORMAT
                if compiled._rule_thresholds is not None
                else _CLASS_NORMALIZED_FORMAT
                if compiled._novelty is not None and compiled._novelty.normalize_by_class
                else FORMAT_VERSION
            ),
            "stepdown_version": __version__,
            "name": compiled.name,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "normalization_version": normalization_version,
            "unicode_version": unicode_version,
            "data_hash": compiled._data_hash,
            "monitor_key": compiled._monitor_key,
            "label_error_bounds": compiled._label_error_bounds,
            "tier_label_error_bounds": compiled._tier_label_error_bounds,
            "split_seed": report.seed,
            "epsilon": report.target_error,
            "delta": 1 - report.confidence,
            "thresholds": report.thresholds,
            "labels": sorted(report.label_counts),
            "python_version": platform.python_version(),
            "sklearn_version": sklearn.__version__,
            "numpy_version": np.__version__,
            "scipy_version": scipy.__version__,
            "tiers": {tier: stats.to_dict() for tier, stats in report.tiers.items()},
            "report": report.to_dict(),
            "disabled_tiers": sorted(disabled_tiers),
            "sha256": {name: _digest(staging / name) for name in files},
            **({"embedding_backend": "bge-onnx"} if encoder is not None else {}),
            **(
                {"rule_thresholds": compiled._rule_thresholds.to_dict()}
                if compiled._rule_thresholds is not None
                else {}
            ),
        }
        (staging / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=True, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        os.rename(staging, target)


def read_manifest(
    directory: str | Path,
    *,
    verify_key: str | Path | None = None,
    require_signature: bool = False,
    _flat_only: bool = False,
    _covered_by_parent: bool = False,
    _expected_hash: str | None = None,
) -> dict[str, Any]:
    """Read metadata and verify payload checksums without deserializing the model."""
    path = Path(directory)
    try:
        raw = (path / "manifest.json").read_bytes()
        if _expected_hash is not None and hashlib.sha256(raw).hexdigest() != _expected_hash:
            raise ArtifactVersionError("Artifact checksum mismatch for child manifest.json.")
        if not _covered_by_parent:
            key = verify_key or os.getenv("STEPDOWN_VERIFY_KEY")
            if key:
                verify_manifest(path, raw, key)
            elif require_signature or (path / SIGNATURE_FILENAME).exists():
                raise ArtifactVersionError(
                    "Artifact signature verification needs verify_key or STEPDOWN_VERIFY_KEY."
                )
        manifest = json.loads(raw.decode("utf-8"))
        if not isinstance(manifest, dict):
            raise ArtifactVersionError("The artifact manifest must be a JSON object.")
        version = manifest.get("format_version")
        if type(version) is not int or version not in (
            1,
            FORMAT_VERSION,
            _CLASS_NORMALIZED_FORMAT,
            4,
            _GATED_RULES_FORMAT,
        ):
            raise ArtifactVersionError(
                f"Incompatible format_version {version!r}. Recompile from the original logs."
            )
        normalization_version = manifest.get("normalization_version")
        if type(normalization_version) is not int or normalization_version not in (
            1,
            NORMALIZATION_VERSION,
        ):
            raise ArtifactVersionError("Incompatible normalization_version. Recompile from logs.")
        if manifest.get("unicode_version") != unicodedata.unidata_version:
            raise ArtifactVersionError(
                f"Incompatible unicode_version {manifest.get('unicode_version')!r}. "
                f"Expected {unicodedata.unidata_version!r}. "
                "Recompile from logs in this environment."
            )
        kind = manifest.get("artifact_kind")
        backend = manifest.get("embedding_backend")
        if backend not in (None, "bge-onnx"):
            raise ArtifactVersionError(f"Unsupported embedding backend {backend!r}.")
        files = (_LEGACY_FILES if version == 1 else _FILES) + (
            _EMBEDDING_FILES if backend is not None else ()
        )
        hashes = manifest.get("sha256")
        if kind == "structured":
            if _flat_only:
                raise ArtifactVersionError("A structured field must be a flat classifier.")
            schema = OutputSchema.parse(manifest["output_schema"])
            report = CompileReport.from_dict(manifest["report"])
            count = len(schema.fields) if report.coverage else 0
            files = ("REPORT.md", *(f"field-{index}/manifest.json" for index in range(count)))
        elif kind is not None:
            raise ArtifactVersionError("Unsupported artifact kind.")
        elif isinstance(hashes, dict) and backend is not None and _EMBEDDING_LICENSE in hashes:
            files += (_EMBEDDING_LICENSE,)
        if not isinstance(hashes, dict) or set(hashes) != set(files):
            raise ArtifactVersionError("Manifest checksums do not cover the artifact files.")
        for name in files:
            if _digest(path / name) != hashes[name]:
                raise ArtifactVersionError(f"Artifact checksum mismatch for {name}.")
        if kind == "structured":
            for filename in files[1:]:
                read_manifest(
                    (path / filename).parent,
                    _flat_only=True,
                    _covered_by_parent=True,
                    _expected_hash=hashes[filename],
                )
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        if isinstance(exc, ArtifactVersionError):
            raise
        raise ArtifactVersionError(f"Cannot verify artifact at {path}: {exc}") from exc
    return manifest


def _rules_shape(tree: ast.Module) -> dict[str, Any]:
    assignments = {}
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
        ):
            name = node.targets[0].id
            if name in {"EXACT", "RULES"}:
                assignments[name] = ast.literal_eval(node.value)
                node.value = ast.Constant(None)
    return assignments


def _read_rules(
    path: Path,
    *,
    certified: bool,
    disabled: bool,
    normalization_version: int,
    gated_rules: bool = False,
) -> CodeTier:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    values = _rules_shape(tree)
    expected = ast.parse(
        _render_rules(
            CodeTier({}, ()),
            certified,
            disabled,
            unicodedata.unidata_version,
            normalization_version,
            gated_rules=gated_rules,
        )
    )
    _rules_shape(expected)
    actual = ast.dump(tree)
    if actual != ast.dump(expected):
        # Round 1 generated only normalization v1 and had no version argument.
        if normalization_version == 1:
            legacy = next(
                node
                for node in expected.body
                if isinstance(node, ast.FunctionDef) and node.name == "normalize"
            )
            legacy.args.kwonlyargs = []
            legacy.args.kw_defaults = []
            legacy.body = [node for node in legacy.body if not isinstance(node, ast.If)]
        if normalization_version != 1 or actual != ast.dump(expected):
            raise ArtifactVersionError("Unexpected code in rules.py. Recompile the artifact.")
    exact, rules = values["EXACT"], values["RULES"]
    if (
        not isinstance(exact, dict)
        or not all(isinstance(k, str) and isinstance(v, str) for k, v in exact.items())
        or not isinstance(rules, tuple)
        or not all(
            isinstance(r, tuple)
            and len(r) == 4
            and isinstance(r[0], str)
            and isinstance(r[1], str)
            and type(r[2]) in (int, float)
            and 0 <= r[2] <= 1
            and type(r[3]) is int
            and r[3] > 0
            for r in rules
        )
    ):
        raise ArtifactVersionError("Invalid exact or rule literals in rules.py.")
    return CodeTier(exact, tuple(Rule(*rule) for rule in rules))


def _pinned_assets(directory: Path) -> tuple[bytes, bytes]:
    assets: list[bytes] = []
    for name, expected in BGE_CHECKSUMS.items():
        with (directory / name).open("rb") as stream:
            payload = stream.read(160 * 1024 * 1024 + 1)
        if hashlib.sha256(payload).hexdigest() != expected:
            raise ArtifactVersionError(
                f"Unpinned ONNX bundle file {name}. Use allow_custom_encoder=True only "
                "with a trusted custom encoder."
            )
        assets.append(payload)
    return assets[0], assets[1]


def _read_gate(path: Path) -> NoveltyGate | None:
    with np.load(path, allow_pickle=False) as values:
        if not bool(values["enabled"]):
            return None
        if "embedding_reference" in values:
            reference = values["embedding_reference"]
        else:
            reference = csr_matrix(
                (values["data"], values["indices"], values["indptr"]),
                shape=tuple(values["shape"]),
            )
        labels = tuple(values["labels"].tolist()) if "labels" in values else ()
        normalize_by_class = "normalize_by_class" in values and bool(values["normalize_by_class"])
        return NoveltyGate(
            reference, values["distances"], int(values["k"]), labels, normalize_by_class
        )


def load(
    directory: str | Path,
    fallback: Teacher | AsyncTeacher | None = None,
    *,
    legacy_joblib: bool = False,
    async_fallback: AsyncTeacher | None = None,
    verify_key: str | Path | None = None,
    require_signature: bool = False,
    allow_custom_encoder: bool = False,
) -> CompiledStep:
    """Load a local artifact, e.g. `load("build/tickets", fallback=teacher)`.

    Formats 2–5 store model state as numeric arrays and JSON. Format 3
    uses class-normalized novelty distances. Format 4 gates phrase rules.
    Format 5 also restricts model expansion and persists label-level monitor disables. Format 1
    requires explicit legacy_joblib=True and a trusted artifact producer.
    """
    fallback, async_fallback = split_teacher(fallback, async_fallback)
    path = Path(directory)
    key = verify_key or os.getenv("STEPDOWN_VERIFY_KEY")
    manifest = read_manifest(path, verify_key=key, require_signature=require_signature)
    return _load_checked(
        path,
        manifest,
        fallback,
        legacy_joblib=legacy_joblib,
        async_fallback=async_fallback,
        allow_custom_encoder=allow_custom_encoder,
        authenticated=bool(key),
    )


def _load_checked(
    path: Path,
    manifest: dict[str, Any],
    fallback: Teacher | None,
    *,
    legacy_joblib: bool,
    async_fallback: AsyncTeacher | None,
    allow_custom_encoder: bool,
    authenticated: bool,
    field_proposal: bool = False,
) -> CompiledStep:
    legacy = manifest["format_version"] == 1
    if legacy:
        if not legacy_joblib:
            raise ArtifactVersionError(
                "Artifact format 1 requires legacy_joblib=True, which can execute code. "
                "Recompile from logs or enable it only for a trusted artifact."
            )
        warnings.warn(
            "Loading a deprecated format 1 artifact. "
            "Its Joblib payload can execute arbitrary code.",
            FutureWarning,
            stacklevel=2,
        )
    try:
        report = CompileReport.from_dict(manifest["report"])
        proposal = report.model_backend == FIELD_PROPOSAL_BACKEND
        if proposal and not field_proposal:
            raise ArtifactVersionError(
                "Load the parent artifact to use a structured field proposal."
            )
        monitor_key = manifest.get("monitor_key") or _digest(path / "manifest.json")
        if not isinstance(monitor_key, str):
            raise ArtifactVersionError("Invalid monitor policy key.")
        disabled = manifest["disabled_tiers"]
        if not isinstance(disabled, list) or any(
            tier not in ("code", "model")
            and tier not in {"label:" + label for label in report.label_counts}
            for tier in disabled
        ):
            raise ArtifactVersionError("Invalid disabled tier state.")
        if manifest.get("artifact_kind") == "structured":
            schema = OutputSchema.parse(manifest["output_schema"])
            fields = {}
            if report.coverage:
                for index, name in enumerate(schema.fields):
                    child = path / f"field-{index}"
                    child_manifest = read_manifest(
                        child,
                        _flat_only=True,
                        _covered_by_parent=authenticated,
                        _expected_hash=manifest["sha256"][f"field-{index}/manifest.json"],
                    )
                    fields[name] = _load_checked(
                        child,
                        child_manifest,
                        None,
                        legacy_joblib=legacy_joblib,
                        async_fallback=None,
                        allow_custom_encoder=allow_custom_encoder,
                        authenticated=authenticated,
                        field_proposal=True,
                    )
            return StructuredStep(
                schema,
                fields,
                report,
                manifest["data_hash"],
                fallback,
                disabled_tiers=tuple(disabled),
                async_fallback=async_fallback,
                monitor_key=monitor_key,
                normalization_version=manifest["normalization_version"],
            )
        thresholds = Thresholds(**report.thresholds) if report.thresholds is not None else None
        gated_rules = manifest["format_version"] in (4, _GATED_RULES_FORMAT)
        if manifest["format_version"] == 4 and thresholds is not None:
            raise ArtifactVersionError(
                "Recompile format 4 model policies to certify the global familiarity floor."
            )
        rule_thresholds = Thresholds(**manifest["rule_thresholds"]) if gated_rules else None
        if rule_thresholds is not None and (
            not 0 <= rule_thresholds.confidence <= 1
            or not 0 <= rule_thresholds.novelty_p <= 2
            or not 0 <= rule_thresholds.credit_confidence <= 1
            or (
                rule_thresholds.credit_novelty_p is not None
                and not 0 <= rule_thresholds.credit_novelty_p <= 1
            )
        ):
            raise ArtifactVersionError("Invalid rule novelty thresholds.")
        needs_model = thresholds is not None or rule_thresholds is not None
        if needs_model and manifest.get("sklearn_version") != sklearn.__version__:
            raise ArtifactVersionError(
                f"Model requires scikit-learn {manifest.get('sklearn_version')}. "
                f"Found {sklearn.__version__}. Recompile or install the matching version.",
            )
        code = _read_rules(
            path / "rules.py",
            certified=report.code_enabled,
            disabled="code" in disabled or proposal,
            normalization_version=manifest["normalization_version"],
            gated_rules=gated_rules,
        )
        if report.code_enabled and code.rules and not gated_rules:
            raise ArtifactVersionError(
                "This artifact's phrase rules lack a certified familiarity gate. "
                "Recompile from the original logs."
            )
        novelty = _read_gate(path / "novelty.npz")
        if not gated_rules and (manifest["format_version"] == _CLASS_NORMALIZED_FORMAT) != (
            novelty is not None and novelty.normalize_by_class
        ):
            raise ArtifactVersionError("Novelty distance normalization disagrees with the format.")
        model = None
        if needs_model:
            model = joblib.load(path / "model.joblib") if legacy else read_model(path)
        if needs_model and (not isinstance(model, LocalModel) or novelty is None):
            raise ArtifactVersionError("The certified model or novelty reference is missing.")
        if manifest.get("embedding_backend") is not None:
            if not isinstance(model, LocalModel):
                raise ArtifactVersionError("The certified embedding classifier is missing.")
            encoder_directory = path / "embedding"
            model.encoder = (
                LocalEncoder(encoder_directory)
                if allow_custom_encoder
                else LocalEncoder(
                    encoder_directory, _verified_assets=_pinned_assets(encoder_directory)
                )
            )
        label_error_bounds = manifest.get("label_error_bounds", {})
        tier_label_error_bounds = manifest.get("tier_label_error_bounds", {})

        def valid_label_bounds(bounds: Any) -> bool:
            return isinstance(bounds, dict) and all(
                label in report.label_counts and type(bound) in (int, float) and 0 <= bound <= 1
                for label, bound in bounds.items()
            )

        if not valid_label_bounds(label_error_bounds) or (
            not isinstance(tier_label_error_bounds, dict)
            or any(
                tier not in ("code", "model") or not valid_label_bounds(bounds)
                for tier, bounds in tier_label_error_bounds.items()
            )
        ):
            raise ArtifactVersionError("Invalid label error bounds.")
        monitor = None
        if (fallback is not None or async_fallback is not None) and report.shadow_rate:
            delta = 1 - report.confidence
            monitor = ShadowMonitor(
                fallback,
                report.shadow_rate,
                report.target_error,
                delta,
                max(100, minimum_zero_error_count(report.target_error, delta)),
                seed=report.seed,
                labels=tuple(report.label_counts),
                label_error_bounds=label_error_bounds,
                tier_label_error_bounds=tier_label_error_bounds,
            )
            monitor._restore(disabled)
        return CompiledStep(
            manifest["name"],
            code,
            model,
            novelty,
            thresholds,
            report,
            manifest["data_hash"],
            fallback,
            monitor,
            disabled_tiers=tuple(disabled),
            async_fallback=async_fallback,
            monitor_key=monitor_key,
            normalization_version=manifest["normalization_version"],
            rule_thresholds=rule_thresholds,
            label_error_bounds=label_error_bounds,
            tier_label_error_bounds=tier_label_error_bounds,
        )
    except (
        OSError,
        EOFError,
        ValueError,
        TypeError,
        KeyError,
        ImportError,
        AttributeError,
        SyntaxError,
        RecursionError,
        BadZipFile,
        pickle.UnpicklingError,
    ) as exc:
        if isinstance(exc, ArtifactVersionError):
            raise
        raise ArtifactVersionError(f"Cannot load artifact at {path}: {exc}") from exc
