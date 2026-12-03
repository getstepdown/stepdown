"""Local JSON Lines and SQLite stores for teacher observations."""

from __future__ import annotations

import json
import os
import random
import sqlite3
from collections.abc import Callable, Iterable, Iterator
from contextlib import closing
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Protocol

from .normalize import normalize


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Record:
    """A text input, teacher label, timestamp, and optional metadata.

    Example:
        >>> Record("Refund!", "billing").normalized_input
        'refund'
    """

    input: str
    output: str
    ts: str = field(default_factory=_timestamp)
    teacher: str | None = None
    meta: dict[str, object] = field(default_factory=dict)
    normalized_input: str = field(init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.input, str) or not isinstance(self.output, str):
            raise TypeError("Record input and output must be strings.")
        object.__setattr__(self, "normalized_input", normalize(self.input))

    def to_json(self) -> str:
        """Encode a log row, for example `Record("hi", "greeting").to_json()`."""
        return json.dumps(asdict(self), ensure_ascii=True, allow_nan=False)

    @classmethod
    def from_json(cls, line: str) -> Record:
        """Read a JSONL row.

        Example:
            `Record.from_json('{"input":"hi","output":"greeting"}')`
        """
        row = json.loads(line)
        if not isinstance(row, dict) or "input" not in row or "output" not in row:
            raise ValueError("Log rows require input and output fields.")
        timestamp = row.get("ts", "")
        teacher = row.get("teacher")
        meta = row.get("meta", {})
        if not isinstance(timestamp, str) or not isinstance(meta, dict):
            raise ValueError("Log rows require string timestamps and object metadata.")
        if teacher is not None and not isinstance(teacher, str):
            raise ValueError("Log row teacher must be a string or null.")
        return cls(row["input"], row["output"], timestamp, teacher, meta)


class LogStore(Protocol):
    """Storage interface, implemented by e.g. `JsonlStore("logs.jsonl")`."""

    def append(self, record: Record) -> None:
        """Append one row, for example `store.append(Record("hi", "greeting"))`."""

    def extend(self, records: Iterable[Record]) -> None:
        """Append multiple rows, for example `store.extend([record])`."""

    def __iter__(self) -> Iterator[Record]:
        """Read stored rows in insertion order, for example `list(store)`."""

    def __len__(self) -> int:
        """Count rows with `len(store)`."""

    def sample(self, n: int, seed: int = 0) -> list[Record]:
        """Draw a sample without replacement, for example `store.sample(10, seed=3)`."""


class _LocalStore:
    def append(self, record: Record) -> None:
        """Append a row, for example `store.append(Record("hi", "greeting"))`."""
        self.extend((record,))

    def extend(self, records: Iterable[Record]) -> None:
        raise NotImplementedError

    def __iter__(self) -> Iterator[Record]:
        raise NotImplementedError

    def sample(self, n: int, seed: int = 0) -> list[Record]:
        """Draw a sample without replacement, for example `store.sample(10, seed=3)`."""
        return random.Random(seed).sample(list(self), n)


_JSONL_LOCKS: dict[Path, Lock] = {}
_JSONL_REGISTRY_LOCK = Lock()
MAX_JSONL_ROW_BYTES = 1_048_576


class JsonlStore(_LocalStore):
    """A UTF-8 line log with per-path thread synchronization.

    Example:
        `store = JsonlStore("tickets.jsonl")`
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).resolve()
        with _JSONL_REGISTRY_LOCK:
            self._lock = _JSONL_LOCKS.setdefault(self.path, Lock())

    def extend(self, records: Iterable[Record]) -> None:
        """Append a batch in one locked write, for example `store.extend(rows)`."""
        lines = [record.to_json() + "\n" for record in records]
        if any(len(line) > MAX_JSONL_ROW_BYTES for line in lines):
            raise ValueError("A log row exceeds 1 MiB. Shorten the row or use a SQLite store.")
        if lines:
            with self._lock:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                needs_separator = False
                if self.path.is_file() and self.path.stat().st_size:
                    with self.path.open("rb") as existing:
                        existing.seek(-1, 2)
                        needs_separator = existing.read(1) != b"\n"
                with self.path.open("a", encoding="utf-8") as stream:
                    if needs_separator:
                        stream.write("\n")
                    stream.writelines(lines)

    def _lines(self) -> Iterator[tuple[int, str]]:
        with self._lock:
            try:
                stream = self.path.open("rb")
            except FileNotFoundError:
                return
            remaining = os.fstat(stream.fileno()).st_size
        with stream:
            line_number = 0
            while remaining and (line := stream.readline(min(remaining, MAX_JSONL_ROW_BYTES + 1))):
                line_number += 1
                remaining -= len(line)
                if len(line) > MAX_JSONL_ROW_BYTES:
                    raise ValueError(
                        f"JSONL line {line_number} exceeds 1 MiB. Shorten or remove this row."
                    )
                if not line.strip():
                    continue
                try:
                    decoded = line.decode("utf-8-sig" if line_number == 1 else "utf-8")
                    if decoded.strip():
                        yield line_number, decoded
                except UnicodeDecodeError as exc:
                    raise ValueError(
                        f"JSONL line {line_number} is not UTF-8. Re-export the log as UTF-8 JSONL."
                    ) from exc

    def __iter__(self) -> Iterator[Record]:
        """Iterate over a snapshot, for example `list(store)`."""
        for line_number, line in self._lines():
            try:
                yield Record.from_json(line)
            except (ValueError, TypeError, RecursionError) as exc:
                raise ValueError(
                    f"Invalid Stepdown JSONL at line {line_number}. Use one JSON object "
                    "per line with string input and output fields, or use stepdown audit "
                    "with --format and field paths for an external export."
                ) from exc

    def __len__(self) -> int:
        """Count rows, for example `len(store)`."""
        return sum(1 for _ in self._lines())


class SqliteStore(_LocalStore):
    """A transactional SQLite log suitable for larger logs or multiple processes.

    Example:
        `store = SqliteStore("tickets.db")`
    """

    def __init__(self, path: str | Path, *, read_only: bool = False) -> None:
        self.path = Path(path).resolve()
        self._read_only = read_only
        if read_only:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, row TEXT)")

    def _connect(self) -> sqlite3.Connection:
        if self._read_only:
            return sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True, timeout=30)
        return sqlite3.connect(self.path, timeout=30)

    def extend(self, records: Iterable[Record]) -> None:
        """Commit a batch transaction, for example `store.extend(rows)`."""
        payload = [(record.to_json(),) for record in records]
        with closing(self._connect()) as db, db:
            db.executemany("INSERT INTO records(row) VALUES (?)", payload)

    def __iter__(self) -> Iterator[Record]:
        """Stream a consistent SQLite snapshot in insertion order."""
        with closing(self._connect()) as db:
            for (row,) in db.execute("SELECT row FROM records ORDER BY id"):
                yield Record.from_json(row)

    def __len__(self) -> int:
        """Count rows, for example `len(store)`."""
        with closing(self._connect()) as db:
            (count,) = db.execute("SELECT COUNT(*) FROM records").fetchone()
        return int(count)


def open_store(path: str | Path, *, read_only: bool = False) -> LogStore:
    """Open by suffix, for example `open_store("tickets.jsonl")` or `open_store("tickets.db")`."""
    suffix = Path(path).suffix.lower()
    if suffix == ".jsonl":
        return JsonlStore(path)
    if suffix in {".db", ".sqlite", ".sqlite3"}:
        return SqliteStore(path, read_only=read_only)
    raise ValueError("Use a .jsonl log or a .db/.sqlite SQLite log.")


class ShadowStateStore:
    """A SQLite table for aggregate shadow state, distinct from the request log."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS stepdown_shadow_state "
                "(policy TEXT PRIMARY KEY, state TEXT NOT NULL)"
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=30)

    @staticmethod
    def _read(db: sqlite3.Connection, policy: str) -> str | None:
        row = db.execute(
            "SELECT state FROM stepdown_shadow_state WHERE policy=?", (policy,)
        ).fetchone()
        return str(row[0]) if row is not None else None

    def read(self, policy: str) -> str | None:
        """Read the current aggregate state for a certified policy."""
        with closing(self._connect()) as db:
            return self._read(db, policy)

    def update(self, policy: str, apply: Callable[[str | None], str]) -> None:
        """Atomically read and update an aggregate state across workers."""
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            updated = apply(self._read(db, policy))
            db.execute(
                "INSERT INTO stepdown_shadow_state(policy, state) VALUES (?, ?) "
                "ON CONFLICT(policy) DO UPDATE SET state=excluded.state",
                (policy, updated),
            )
