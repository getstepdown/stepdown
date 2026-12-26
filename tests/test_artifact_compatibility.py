"""Guard the generated code that saved artifacts embed."""

import hashlib

import pytest

from stepdown.artifact import _render_rules
from stepdown.runtime import CodeTier


@pytest.mark.parametrize(
    "gated, digest",
    [
        (False, "4340d4c6cc89b4669edad769e9f77243c5dba1297861116358f2ce9466035efe"),
        (True, "9c87c255b20d0643c96340232e8995c4ca5dfca282ce5b420742fb1873d7697e"),
    ],
)
def test_generated_code_is_unchanged(gated, digest):
    """`load` compares rules.py with this template, so any edit locks out saved artifacts.

    The template includes the source of `normalize` and its docstring. Both digests
    come from 0.3.0. To change the template, first teach `load` to accept the old one.
    """
    code = _render_rules(CodeTier({}, ()), True, False, "15.1.0", 2, gated_rules=gated)
    assert hashlib.sha256(code.encode()).hexdigest() == digest
