"""Reusable synthetic teacher logs and certified classifiers."""

import pytest

from stepdown import CompiledStep, Record, compile_step


def rule_rows(n=1600):
    for index in range(n):
        label = "refund" if index % 2 else "shipping"
        phrase = "request a refund" if label == "refund" else "track my package"
        yield Record(f"{phrase} {index}", label)


def model_rows(n=2200):
    for index in range(n):
        label = "refund" if index % 2 else "shipping"
        word = "refund" if label == "refund" else "shipping"
        yield Record(f"please ref{index} {word} case{index} {word} item{index} {word}", label)


@pytest.fixture(scope="session")
def rule_compiled() -> CompiledStep:
    return compile_step("rules", rule_rows(), target_error=0.08, shadow_rate=0)


@pytest.fixture(scope="session")
def model_compiled() -> CompiledStep:
    return compile_step("model", model_rows(), target_error=0.12, shadow_rate=0)
