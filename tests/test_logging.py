"""Unicode normalization, teacher wrappers, and real storage backends."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from stepdown import JsonlStore, Record, SqliteStore, Step, step
from stepdown.normalize import NORMALIZATION_VERSION, normalize
from stepdown.store import open_store


def test_normalization():
    assert NORMALIZATION_VERSION == 2
    assert normalize(" Ｓtraße\t退款—CAFÉ!  🙂 £") == "strasse 退款 café 🙂 £"
    assert normalize("I’m\u00a0here, yes.") == "i m here yes"
    assert normalize("...") == ""


@given(
    st.one_of(
        st.text(max_size=64),
        st.tuples(
            st.text(max_size=32),
            st.text(alphabet=st.characters(categories=("Mn", "Mc", "Me")), max_size=8),
        ).map("".join),
    )
)
@example("ß\u0301")
@example("İ\u0345\u0313")
def test_normalization_is_idempotent_for_unicode(text):
    normalized = normalize(text)
    assert normalize(normalized) == normalized
    assert normalized == " ".join(normalized.split())


@pytest.mark.parametrize("suffix", [".jsonl", ".db"])
def test_store_roundtrip_and_concurrency(tmp_path, suffix):
    path = tmp_path / ("nested/logs" + suffix)
    store = open_store(path)
    another = open_store(path)
    record = Record(" 你好! ", "greeting", "2026-11-23", "teacher-1", {"cost": 0.002})
    assert len(store) == 0
    assert list(store) == []
    store.extend([])
    store.append(record)
    assert list(another) == [record]
    assert record.normalized_input == "你好"

    def write(index):
        [store, another][index % 2].append(Record(f"input {index}", str(index)))

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(write, range(80)))
    assert len(store) == 81
    assert {row.output for row in store} == {"greeting", *map(str, range(80))}
    assert store.sample(10, seed=4) == another.sample(10, seed=4)
    assert store.sample(0) == []
    with pytest.raises(ValueError):
        store.sample(82)


def test_importing_unterminated_jsonl(tmp_path):
    path = tmp_path / "log.jsonl"
    path.write_text('\n{"input":"hi","output":"hello"}', encoding="utf-8")
    store = JsonlStore(path)
    store.append(Record("bye", "goodbye"))
    assert [row.output for row in store] == ["hello", "goodbye"]
    assert len(store) == 2


def test_jsonl_iterator_takes_a_snapshot_and_rejects_oversized_writes(tmp_path):
    store = JsonlStore(tmp_path / "snapshot.jsonl")
    store.extend([Record("one", "yes"), Record("two", "yes")])
    rows = iter(store)
    assert next(rows).input == "one"
    store.append(Record("three", "no"))
    assert [row.input for row in rows] == ["two"]
    with pytest.raises(ValueError, match="exceeds 1 MiB"):
        store.extend([Record("four", "yes"), Record("x" * (1 << 20), "no")])
    assert len(store) == 3


@pytest.mark.parametrize(
    "row",
    [
        "1",
        "{}",
        '{"input":"x","output":"y","meta":[]}',
        '{"input":"x","output":"y","teacher":2}',
    ],
)
def test_invalid_log_record(row):
    with pytest.raises(ValueError):
        Record.from_json(row)


def test_nonstring_record():
    with pytest.raises(TypeError):
        Record("hello", 1)


def test_redaction_bulk_import_and_teacher_exception(tmp_path):
    def teacher(text):
        assert "secret" in text
        if text.endswith("fail"):
            raise RuntimeError("teacher failed")
        return "yes"

    path = tmp_path / "logs.jsonl"
    classifier = Step("tickets", teacher, path, redact=lambda x: x.replace("secret", "[removed]"))
    assert classifier("secret hello") == "yes"
    classifier.record([("secret bulk", "no")])
    with pytest.raises(RuntimeError, match="teacher failed"):
        classifier("secret fail")
    rows = list(classifier.store)
    assert [row.normalized_input for row in rows] == ["removed hello", "removed bulk"]
    assert [row.output for row in rows] == ["yes", "no"]
    assert rows[0].meta["latency_ms"] >= 0
    assert "secret" not in path.read_text()


def test_default_store_decorator_and_store_object(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    @step("tickets")
    def classify(text):
        return text.upper()

    assert classify("hi") == "HI"
    assert classify.__name__ == "classify"
    path = tmp_path / ".stepdown" / "tickets.jsonl"
    assert json.loads(path.read_text())["output"] == "HI"
    sqlite = SqliteStore(tmp_path / "logs.db")
    assert Step("tickets", classify, sqlite).store is sqlite
    with pytest.raises(ValueError, match="step name"):
        Step("", classify)
    with pytest.raises(ValueError, match="explicit log path"):
        Step("../outside", classify)
    with pytest.raises(ValueError, match="SQLite"):
        open_store(tmp_path / "logs.txt")
