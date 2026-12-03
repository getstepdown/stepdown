"""Versioned, Unicode-aware input normalization."""

import unicodedata

NORMALIZATION_VERSION = 2


def normalize(text: str, *, version: int = NORMALIZATION_VERSION) -> str:
    """Apply NFKC and casefold, replace Unicode punctuation with spaces, and collapse whitespace.

    All Unicode punctuation categories (P*) become token boundaries.
    Whitespace follows Python's str.split semantics. Other characters are preserved.

    Example:
        >>> normalize("  Ｓtraße—REFUND! ")
        'strasse refund'
    """
    text = unicodedata.normalize("NFKC", text).casefold()
    if version == 2:
        text = unicodedata.normalize("NFKC", text)
    elif version != 1:
        raise ValueError("Unsupported Stepdown normalization version.")
    return " ".join(
        "".join(
            " " if unicodedata.category(char).startswith("P") else char for char in text
        ).split()
    )
