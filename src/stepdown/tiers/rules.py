"""Mine and apply ranked bigram and trigram rules."""

from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from ..store import Record


def ngrams(text: str) -> set[str]:
    """Return distinct bigrams and trigrams, e.g. `ngrams("send my card")`."""
    tokens = text.split()
    return {
        " ".join(tokens[index : index + size])
        for size in (2, 3)
        for index in range(len(tokens) - size + 1)
    }


@dataclass(frozen=True)
class Rule:
    """A ranked phrase rule, e.g. `Rule("send card", "shipping", 1.0, 10)`."""

    phrase: str
    label: str
    precision: float
    support: int


def learn_rules(
    records: Iterable[Record],
    min_support: int = 8,
    min_precision: float = 0.98,
) -> tuple[Rule, ...]:
    """Mine deterministic rules, e.g. `learn_rules(train, min_support=10)`."""
    if min_support < 1 or not 0 < min_precision <= 1:
        raise ValueError("min_support must be positive and min_precision in (0, 1].")
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for row in records:
        for gram in ngrams(row.normalized_input):
            counts[gram][row.output] += 1
    rules = []
    for phrase, labels in counts.items():
        support = sum(labels.values())
        label = min(labels, key=lambda value: (-labels[value], value))
        precision = labels[label] / support
        if support >= min_support and precision >= min_precision:
            rules.append(Rule(phrase, label, precision, support))
    return tuple(
        sorted(
            rules,
            key=lambda rule: (
                -rule.precision,
                -len(rule.phrase.split()),
                -rule.support,
                rule.phrase,
                rule.label,
            ),
        )
    )


class CodeTier:
    """Index a fixed rule order, e.g. `CodeTier(exact, rules).predict("send card")`."""

    def __init__(self, exact: dict[str, str], rules: tuple[Rule, ...]) -> None:
        self.exact = exact
        self.rules = rules
        self._ranks = {rule.phrase: rank for rank, rule in enumerate(rules)}

    def _rule_label(self, text: str) -> str | None:
        rank = min(
            (self._ranks[gram] for gram in ngrams(text) if gram in self._ranks),
            default=len(self.rules),
        )
        return self.rules[rank].label if rank < len(self.rules) else None

    def predict(self, text: str) -> tuple[str, str] | None:
        """Return an exact or ranked rule answer for an already normalized request."""
        if text in self.exact:
            return self.exact[text], "exact"
        label = self._rule_label(text)
        return (label, "rule") if label is not None else None
