"""Pure rule-based tokenizer and lightweight stemmers for English & Telugu."""

from __future__ import annotations

import re

# Preserve words (Latin or Telugu), math expressions, numbers, and temperature/unit tokens
TOKEN_RE = re.compile(
    r"[A-Za-z0-9\u0C00-\u0C7F]+(?:\.[0-9]+)?(?:°[CFK])?|[+\-*/=^()<>%:,;.]"
)

_EN_SUFFIXES = (
    ("ization", "ize"),
    ("ational", "ate"),
    ("fulness", "ful"),
    ("ousness", "ous"),
    ("iveness", "ive"),
    ("ations", "ate"),
    ("ation", "ate"),
    ("ities", "ity"),
    ("ments", "ment"),
    ("ment", ""),
    ("ness", ""),
    ("ings", ""),
    ("ing", ""),
    ("ies", "y"),
    ("ers", "er"),
    ("ed", ""),
    ("es", ""),
    ("s", ""),
)

# Common Telugu oblique/plural/case suffixes (deterministic rule list)
_TE_SUFFIXES = (
    "లు",
    "ల",
    "లో",
    "కు",
    "కి",
    "తో",
    "పై",
    "నుండి",
    "నుంచి",
    "ని",
    "ను",
    "యొక్క",
)

_EN_NO_STEM = {
    "bus", "gas", "glass", "mass", "plus", "minus", "lens", "axis",
    "physics", "maths", "mathematics", "series", "species", "this", "is", "was",
    "has", "as", "us", "its", "boys", "girls", "class", "less", "press", "across",
    "photosynthesis", "osmosis", "mitosis", "meiosis", "celsius", "radius",
}


def tokenize(text: str) -> list[str]:
    """Split normalized text into ordered tokens preserving math operators and Telugu words."""
    return [m.group(0) for m in TOKEN_RE.finditer(text)]


def word_tokens(text: str) -> list[str]:
    """Return lowercase word tokens (Latin + Telugu)."""
    return [
        t.lower()
        for t in tokenize(text)
        if any(c.isalnum() or (0x0C00 <= ord(c) <= 0x0C7F) for c in t)
    ]


def stem_en(token: str) -> str:
    """Minimal safe English rule-based stemmer (zero ML)."""
    t = token.lower()
    if len(t) <= 3 or t in _EN_NO_STEM or not t.isascii() or not t.isalpha():
        return t
    for suffix, repl in _EN_SUFFIXES:
        if t.endswith(suffix) and len(t) - len(suffix) >= 3:
            if suffix == "s" and t.endswith("ss"):
                return t
            return t[: -len(suffix)] + repl
    return t


def stem_te(token: str) -> str:
    """Strip common Telugu inflectional suffixes deterministically."""
    t = token.strip()
    if len(t) <= 3:
        return t
    for suffix in _TE_SUFFIXES:
        if t.endswith(suffix) and len(t) - len(suffix) >= 2:
            return t[: -len(suffix)]
    return t
