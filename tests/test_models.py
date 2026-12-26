"""The pinned model download, exercised with local files instead of the network."""

import hashlib

import pytest

from stepdown import cli
from stepdown.config import BGE_CHECKSUMS, BGE_URLS
from stepdown.doctor import diagnose
from stepdown.models import download_model, model_directory, resolve_model
from stepdown.tiers.embedding import LocalEncoder


@pytest.fixture
def source(tmp_path, monkeypatch):
    monkeypatch.setenv("STEPDOWN_HOME", str(tmp_path / "home"))
    folder = tmp_path / "source"
    folder.mkdir()
    urls, checksums = {}, {}
    for name in BGE_CHECKSUMS:
        content = f"fixture {name}".encode() * 1000
        (folder / name).write_bytes(content)
        urls[name] = (folder / name).as_uri()
        checksums[name] = hashlib.sha256(content).hexdigest()
    return folder, urls, checksums


def test_download_verifies_and_is_repeatable(source):
    folder, urls, checksums = source
    lines = []
    target = download_model(urls=urls, checksums=checksums, progress=lines.append)
    assert target == model_directory()
    assert sorted(path.name for path in target.iterdir()) == [
        "LICENSE",
        "model.onnx",
        "tokenizer.json",
    ]
    assert "MIT" in (target / "LICENSE").read_text(encoding="utf-8")
    assert resolve_model("bge-small") == target.resolve()

    for path in folder.iterdir():  # a second call must not need the source
        path.unlink()
    lines.clear()
    download_model(urls=urls, checksums=checksums, progress=lines.append)
    assert lines == ["model.onnx: already verified", "tokenizer.json: already verified"]


def test_corrupt_download_installs_nothing_and_is_repaired(source):
    folder, urls, checksums = source
    good = (folder / "model.onnx").read_bytes()
    (folder / "model.onnx").write_bytes(b"tampered")
    with pytest.raises(ValueError, match=r"Checksum mismatch for model\.onnx"):
        download_model(urls=urls, checksums=checksums)
    assert list(model_directory().iterdir()) == []

    (folder / "model.onnx").write_bytes(good)
    (model_directory() / "model.onnx").write_bytes(b"truncated earlier download")
    target = download_model(urls=urls, checksums=checksums)
    assert (target / "model.onnx").read_bytes() == good


def test_offline_error_says_what_to_do(source, tmp_path):
    _, urls, checksums = source
    urls = {**urls, "model.onnx": (tmp_path / "missing").as_uri()}
    with pytest.raises(OSError, match="copy model.onnx and tokenizer.json into"):
        download_model(tmp_path / "chosen", urls=urls, checksums=checksums)


def test_model_name_needs_a_download_and_folders_win(source, tmp_path, monkeypatch):
    with pytest.raises(FileNotFoundError, match="stepdown download-model"):
        LocalEncoder("bge-small")
    checks = {check.name: check for check in diagnose(resolve_model(tmp_path), None)}
    assert "stepdown download-model" in checks["model.onnx"].detail
    monkeypatch.chdir(tmp_path)
    (tmp_path / "bge-small").mkdir()
    assert resolve_model("bge-small") == (tmp_path / "bge-small").resolve()


def test_cli_download(source, tmp_path, monkeypatch, capsys):
    _, urls, checksums = source
    monkeypatch.setattr(
        cli,
        "download_model",
        lambda directory, progress: download_model(
            directory, urls=urls, checksums=checksums, progress=progress
        ),
    )
    assert cli.main(["download-model", "--dir", str(tmp_path / "here")]) == 0
    output = capsys.readouterr()
    assert output.out.strip() == str((tmp_path / "here").resolve())
    assert "--embedding-model" in output.err


def test_urls_are_pinned():
    assert BGE_URLS.keys() == BGE_CHECKSUMS.keys()
    assert all(url.startswith("https://") and "/main/" not in url for url in BGE_URLS.values())
