"""Teacher contract; importing this module never loads an API SDK."""

from collections.abc import Sequence
from typing import Protocol


class Teacher(Protocol):
    model_id: str

    def label(self, texts: Sequence[str], label_set: Sequence[str]) -> list[str]: ...
    def estimate_cost(self, texts: Sequence[str]) -> float: ...


class LabelTeacher:
    """Ground-truth stand-in, dev only. Reject contradictory duplicate labels."""

    model_id = "dataset-labels-dev-only"

    def __init__(self, pairs):
        self.labels = {}
        for text, label in pairs:
            if text in self.labels and self.labels[text] != label:
                raise ValueError("Conflicting ground truth for identical input")
            self.labels[text] = label

    def label(self, texts, label_set):
        result = [self.labels[text] for text in texts]
        if any(label not in label_set for label in result):
            raise ValueError("Label outside label set")
        return result

    def estimate_cost(self, texts):
        return 0.0
