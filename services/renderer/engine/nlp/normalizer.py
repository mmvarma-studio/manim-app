"""Deterministic text normalization for English & Telugu prompts."""

from __future__ import annotations

import re
import unicodedata

# Telugu digits ౦-౯ (U+0C66..U+0C6F) -> ASCII 0-9
_TE_DIGITS = str.maketrans("౦౧౨౩౪౫౬౭౮౯", "0123456789")

# Normalize common math Unicode symbols to clean forms while preserving superscripts where helpful
_CHAR_MAP = {
    "\u2013": "-",
    "\u2014": "-",
    "\u2212": "-",
    "\u00d7": "*",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u00a0": " ",
}

_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")
_MULTI_WS_RE = re.compile(r"[ \t]+")


def normalize_text(raw: str) -> str:
    """Normalize Unicode NFC, digits, punctuation, and whitespace deterministically."""
    if not raw:
        return ""
    text = unicodedata.normalize("NFC", raw)
    text = _ZERO_WIDTH_RE.sub("", text)
    text = text.translate(_TE_DIGITS)
    for src, dst in _CHAR_MAP.items():
        text = text.replace(src, dst)
    text = text.replace("²", "^2").replace("³", "^3")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [_MULTI_WS_RE.sub(" ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)
