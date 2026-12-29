"""Deterministic Unicode script + keyword language detection (en, te, hi)."""

from __future__ import annotations

from typing import Literal

LanguageCode = Literal["en", "te", "hi"]


def detect_language(text: str) -> LanguageCode:
    """Detect dominant language strictly by Unicode script blocks (zero ML)."""
    telugu = 0
    devanagari = 0
    latin = 0
    for ch in text:
        cp = ord(ch)
        if 0x0C00 <= cp <= 0x0C7F:
            telugu += 1
        elif 0x0900 <= cp <= 0x097F:
            devanagari += 1
        elif (65 <= cp <= 90) or (97 <= cp <= 122):
            latin += 1
    if telugu >= 2 and telugu >= devanagari:
        return "te"
    if devanagari >= 2 and devanagari > telugu:
        return "hi"
    return "en"


def is_mixed_script(text: str) -> bool:
    has_latin = any((65 <= ord(c) <= 90) or (97 <= ord(c) <= 122) for c in text)
    has_telugu = any(0x0C00 <= ord(c) <= 0x0C7F for c in text)
    return has_latin and has_telugu
