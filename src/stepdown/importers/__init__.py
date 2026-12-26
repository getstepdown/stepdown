"""Offline import of classifier logs into isolated Stepdown record groups."""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import chain, islice
from pathlib import Path
from statistics import median
from threading import Lock
from typing import Any

from ..probabilities import KEY
from ..store import MAX_JSONL_ROW_BYTES, Record
from ._formats import BadRow, Turn, chat, decoded, detected, field, object_row, otel, trace
from ._grouping import fingerprint, prompt_text, template
from .redact import make_redactor

FORMATS = ("auto", "native", "jsonl", "csv", "openai", "anthropic", "langfuse", "langsmith", "otel")
_MAX_ROW = MAX_JSONL_ROW_BYTES
_MAX_DOCUMENT = 64 * _MAX_ROW
_MIN_COMPILE_ROWS = 200
_CSV_LOCK = Lock()
# Common names for the two fields, used only when exactly one of each is present.
_INPUT_NAMES = ("input", "text", "prompt", "query", "question", "message", "utterance")
_OUTPUT_NAMES = ("output", "label", "completion", "answer", "response", "category", "intent")


@dataclass(frozen=True)
class ImportedLogs:
    """Grouped records and diagnostics. Rows read includes rejected source rows."""

    format: str
    rows_read: int
    groups: dict[str, list[Record]]
    dropped: dict[str, int]
    label_variants: dict[str, dict[str, int]]
    redactors: tuple[str, ...]
    group_size_distribution: dict[int, int]
    teacher_counts: dict[str, dict[str, int]]
    warnings: tuple[str, ...]
    truncated_after_row: int | None


def _document(path: Path) -> Iterator[Any]:
    if path.stat().st_size > _MAX_DOCUMENT:
        raise ValueError("JSON document exceeds 64 MiB. Export as JSONL or CSV.")
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, RecursionError) as exc:
        raise ValueError("Invalid JSON document. Export valid UTF-8 JSON or JSONL.") from exc
    if isinstance(value, list):
        yield from value
    elif isinstance(value, dict):
        for key in ("data", "observations", "runs"):
            if isinstance(value.get(key), list):
                yield from value[key]
                return
        if "resourceSpans" in value:
            try:
                for resource in value["resourceSpans"]:
                    for scope in resource["scopeSpans"]:
                        yield from scope["spans"]
            except (TypeError, KeyError):
                yield BadRow("invalid_otlp_envelope")
        else:
            yield value
    else:
        yield BadRow("expected_object")


def _json_rows(path: Path) -> Iterator[Any]:
    with path.open("rb") as stream:
        line_number = 0
        while line := stream.readline(_MAX_ROW + 1):
            line_number += 1
            if len(line) > _MAX_ROW:
                while line and not line.endswith(b"\n"):
                    line = stream.readline(_MAX_ROW + 1)
                yield BadRow("oversize_row")
                continue
            if not line.strip():
                continue
            try:
                text = line.decode("utf-8-sig" if line_number == 1 else "utf-8")
            except UnicodeDecodeError:
                yield BadRow("invalid_utf8")
                continue
            try:
                yield json.loads(text)
            except (ValueError, RecursionError):
                yield BadRow("invalid_json")


@contextmanager
def _csv_limit() -> Iterator[None]:
    # The stdlib exposes a process-wide limit, so restore it before yielding.
    with _CSV_LOCK:
        previous = csv.field_size_limit(_MAX_ROW)
        try:
            yield
        finally:
            csv.field_size_limit(previous)


def _csv_rows(path: Path) -> Iterator[Any]:
    try:
        with path.open(newline="", encoding="utf-8-sig") as stream:
            reader = csv.DictReader(stream, strict=True)
            with _csv_limit():
                headers = reader.fieldnames or []
            if not headers:
                return
            if not all(headers) or len(set(headers)) != len(headers):
                raise ValueError("CSV needs a header with unique, nonempty field names.")
            while True:
                try:
                    with _csv_limit():
                        row = next(reader)
                except StopIteration:
                    break
                if None in row or any(value is None for value in row.values()):
                    yield BadRow("wrong_column_count")
                elif sum(len(value) for value in row.values()) > _MAX_ROW:
                    yield BadRow("oversize_row")
                else:
                    yield row
    except UnicodeDecodeError as exc:
        raise ValueError("CSV must use UTF-8. Re-export the file as UTF-8 CSV.") from exc
    except csv.Error:
        yield BadRow("invalid_csv_truncated")


def _turn(row: dict[str, Any], fmt: str, ipath: str | None, opath: str | None) -> Turn:
    if fmt in ("openai", "anthropic"):
        return chat(row, anthropic=fmt == "anthropic")
    if fmt in ("langfuse", "langsmith"):
        return trace(row, fmt == "langfuse", ipath, opath)
    if fmt == "otel":
        return otel(row)
    meta = row.get("meta")
    return Turn(
        field(row, ipath or "input"),
        field(row, opath or "output"),
        row.get("step_id", meta.get("step_id") if isinstance(meta, dict) else None),
        row.get("system"),
        row.get("teacher"),
        row.get("ts", ""),
        row.get("prompt_hash", meta.get("prompt_hash") if isinstance(meta, dict) else None),
    )


def _named_fields(sample: Sequence[Any]) -> tuple[str, str] | None:
    """Find the request and label fields of a plain export by their usual names."""
    rows = [row for row in sample if isinstance(row, dict)]
    if not rows:
        return None
    shared = set(rows[0]).intersection(*rows[1:])
    if "input" in shared and "output" in shared:
        return None
    inputs = [name for name in _INPUT_NAMES if name in shared]
    outputs = [name for name in _OUTPUT_NAMES if name in shared]
    return (inputs[0], outputs[0]) if len(inputs) == len(outputs) == 1 else None


def _label(raw: Any, mapping: Mapping[str, str], insensitive: bool) -> tuple[str, str]:
    original = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=True)
    candidate = decoded(raw)
    if isinstance(candidate, dict) and "label" in candidate:
        candidate = candidate["label"]
    if isinstance(candidate, (bool, int, float)):
        try:
            candidate = json.dumps(candidate, allow_nan=False)
        except ValueError as exc:
            raise BadRow("invalid_numeric_label") from exc
    if candidate is None:
        raise BadRow("empty_output")
    if not isinstance(candidate, str):
        raise BadRow("structured_output")
    candidate = candidate.strip()
    label = mapping.get(original, mapping.get(candidate, candidate))
    label = label.strip().casefold() if insensitive else label.strip()
    if not label:
        raise BadRow("empty_output")
    return original, label


def load_logs(
    path: str | Path,
    *,
    format: str = "auto",
    strict: bool = True,
    input_field: str | None = None,
    output_field: str | None = None,
    step_field: str | None = None,
    step_key: str | None = None,
    ignore_system_prompt: bool = False,
    exact_system_prompt: bool = False,
    case_insensitive: bool = False,
    label_map: Mapping[str, str] | None = None,
    redact: Callable[[str], str] | None = None,
    redactors: Sequence[str] = (),
    max_labels: int = 500,
    max_median_label_length: int = 60,
    show_examples: bool = False,
) -> ImportedLogs:
    """Import a local export, for example `load_logs("tickets.jsonl", strict=False)`."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Log file does not exist: {path}. Supply the export path.")
    if format not in FORMATS:
        raise ValueError(f"Unknown export format {format!r}. Choose one of {', '.join(FORMATS)}.")
    if min(max_labels, max_median_label_length) < 1:
        raise ValueError("Label count and length limits must be positive.")
    if step_field is not None and step_key is not None:
        raise ValueError("Choose either step_field or step_key.")
    if ignore_system_prompt and exact_system_prompt:
        raise ValueError("Choose either ignore_system_prompt or exact_system_prompt.")
    mapping = dict(label_map or {})
    if any(
        not isinstance(key, str) or not isinstance(value, str) for key, value in mapping.items()
    ):
        raise ValueError("The label mapping must be a JSON object of strings to strings.")
    apply_redaction = make_redactor(redactors)
    is_csv = format == "csv" or path.suffix.lower() == ".csv"
    rows = (
        _csv_rows(path)
        if is_csv
        else _document(path)
        if path.suffix.lower() == ".json"
        else _json_rows(path)
    )
    sample = list(islice(rows, 50))
    if format == "auto":
        formats = {kind for row in sample if isinstance(row, dict) and (kind := detected(row))}
        if input_field or output_field:
            format = "csv" if is_csv else "jsonl"
        elif len(formats) == 1:
            format = formats.pop()
        elif len(formats) > 1:
            raise ValueError("Mixed export formats. Split the export or specify --format.")
        elif is_csv:
            format = "csv"
        else:
            format = "jsonl"
    named = None
    if format in ("jsonl", "csv") and not input_field and not output_field:
        named = _named_fields(sample)
        if named is not None:
            input_field, output_field = named
    groups: dict[str, list[Record]] = defaultdict(list)
    raw_labels: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    raw_prompts: dict[str, set[str]] = defaultdict(set)
    dropped: Counter[str] = Counter()
    truncated = None
    seen = 0
    for seen, item in enumerate(chain(sample, rows), 1):
        try:
            if isinstance(item, BadRow):
                raise item
            row = object_row(item)
            observation = _turn(row, format, input_field, output_field)
            if not isinstance(observation.text, str) or not observation.text.strip():
                raise BadRow("missing_input_text")
            raw, label = _label(observation.answer, mapping, case_insensitive)
            text = apply_redaction(observation.text)
            if redact is not None:
                text = redact(text)
                if not isinstance(text, str):
                    raise ValueError("The redactor must return text.")
            raw_prompt = prompt_text(observation.prompt)
            identity: tuple[Any, ...]
            if step_key is not None:
                step = field(row, step_key)
                if not isinstance(step, (str, int)) or not str(step).strip():
                    raise BadRow("invalid_step_key")
                identity = (step,)
            else:
                step = field(row, step_field) if step_field is not None else observation.step
                prompt = () if ignore_system_prompt else raw_prompt
                if not exact_system_prompt:
                    prompt = template(prompt)
                prompt_id = observation.prompt_identity
                if prompt_id == (None, None):
                    prompt_id = None
                identity = (step, prompt_id or None, prompt)
            extra: dict[str, object] = {}
            native_meta = row.get("meta") if format in ("native", "jsonl") else None
            # Renamed labels would no longer match the names in the probabilities.
            if isinstance(native_meta, dict) and KEY in native_meta and raw == label:
                extra[KEY] = native_meta[KEY]
            group = (
                f"step-{fingerprint(identity)}"
                if step is not None or any(identity[1:])
                else ("default")
            )
            if raw_prompt:
                raw_prompts[group].add(fingerprint(raw_prompt))
            groups[group].append(
                Record(
                    text,
                    label,
                    str(observation.timestamp or ""),
                    observation.teacher if isinstance(observation.teacher, str) else None,
                    extra,
                )
            )
            raw_labels[group][label].add(raw)
        except BadRow as exc:
            dropped[exc.reason] += 1
            if exc.reason == "invalid_csv_truncated":
                truncated = seen - 1
            if strict:
                names = ""
                if exc.reason == "missing_field" and isinstance(item, dict):
                    shown = ", ".join(str(key)[:40] for key in list(item)[:12])
                    names = f" Fields in this row: {shown}."
                raise ValueError(
                    f"Export row {seen}: {exc}.{names} Check the format, name the fields with "
                    "--input-field and --output-field, or use --lenient to skip such rows."
                ) from None
        except RecursionError:
            dropped["nested_too_deep"] += 1
            if strict:
                raise ValueError(f"Export row {seen} is nested too deeply.") from None

    if not seen:
        raise ValueError("The export file is empty. Supply a log containing classification rows.")
    if not groups:
        reasons = ", ".join(f"{reason}={n}" for reason, n in sorted(dropped.items()))
        raise ValueError(
            f"No usable classification rows. Check the file and field paths. {reasons}"
        )
    for group, records in groups.items():
        labels = Counter(row.output for row in records)
        middle = median(len(row.output) for row in records)
        if len(labels) > max_labels or middle > max_median_label_length:
            top = ", ".join(
                f"{count}× / {len(label)} chars"
                + (
                    f" ({make_redactor(('email', 'phone', 'card', 'iban'))(label)[:80]!r})"
                    if show_examples
                    else ""
                )
                for label, count in labels.most_common(5)
            )
            raise ValueError(
                f"{group} has {len(labels)} distinct outputs and median length {middle:g}. "
                f"Stepdown expects a small set of labels. Top outputs by count and length: "
                f"{top}. Check --output-field or supply a label map."
            )
    warnings = []
    if named is not None:
        warnings.append(
            f"Read requests from {named[0]!r} and your LLM's answers from {named[1]!r}. "
            "Use --input-field and --output-field if that is wrong."
        )
    if truncated is not None:
        warnings.append(
            f"CSV import truncated after row {truncated}. Fix quoting or oversized fields "
            "before relying on this report."
        )
    sizes = Counter(map(len, groups.values()))
    total = sum(sizes[size] * size for size in sizes)
    small = sum(count * size for size, count in sizes.items() if size < _MIN_COMPILE_ROWS)
    if len(groups) > 0.10 * seen:
        warnings.append(
            f"{len(groups):,} groups from {seen:,} rows exceeds the 10% group-count threshold. "
            "Check task IDs, prompt versions and dynamic values. Supply --step-key for known "
            "task IDs or --ignore-system-prompt if the export contains a single prompt task."
        )
    if len(groups) > 1 and total and small > 0.20 * total:
        warnings.append(
            f"{small:,} of {total:,} usable rows are in groups below the "
            f"{_MIN_COMPILE_ROWS}-row compile minimum."
        )
    merged = sum(len(variants) > 1 for variants in raw_prompts.values())
    if merged:
        warnings.append(
            f"{merged:,} groups contain multiple raw system prompts. Verify the grouping "
            "before compiling. Use --exact-system-prompt to separate distinct prompt texts."
        )
    teachers = {
        key: dict(Counter(row.teacher for row in records if row.teacher))
        for key, records in groups.items()
    }
    for key, counts in teachers.items():
        if len(counts) > 1:
            warnings.append(
                f"{key} includes {len(counts)} teacher models. The guarantee measures their "
                "observed mixture. Split the export if production uses one teacher."
            )
    return ImportedLogs(
        format,
        seen,
        dict(groups),
        dict(dropped),
        {
            key: {label: len(raws) for label, raws in variants.items()}
            for key, variants in raw_labels.items()
        },
        (*redactors, *(("custom",) if redact is not None else ())),
        dict(sorted(sizes.items())),
        teachers,
        tuple(warnings),
        truncated,
    )
