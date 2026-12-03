"""Run new recipes inside the socket-blocked test process."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "filename",
    [
        "05_audit_openai_logs.py",
        "06_audit_anthropic_logs.py",
        "07_audit_langfuse_export.py",
        "08_anthropic_sdk.py",
        "09_openai_sdk.py",
        "10_langchain.py",
        "11_fastapi.py",
        "12_batch_csv.py",
        "13_structured.py",
    ],
)
def test_new_offline_recipe(filename, monkeypatch):
    if filename.startswith("12_"):
        import stepdown

        if not hasattr(stepdown.CompiledStep, "route_batch"):
            pytest.skip("Core batch API is not merged")
    if filename.startswith("13_"):
        import inspect

        import stepdown

        if "output_schema" not in inspect.signature(stepdown.compile_step).parameters:
            pytest.skip("Core structured API is not merged")
    if filename.startswith("10_"):
        pytest.importorskip("langchain_core")
    if filename.startswith("11_"):
        pytest.importorskip("fastapi")
        pytest.importorskip("httpx")
    monkeypatch.syspath_prepend(str(ROOT / "examples"))
    spec = importlib.util.spec_from_file_location(
        "recipe_" + filename[:-3], ROOT / "examples" / filename
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if filename.startswith(("05_", "06_", "07_")):
        kind = {"05": "openai", "06": "anthropic", "07": "langfuse"}[filename[:2]]
        module.main(kind)
    else:
        module.main()
