"""Deterministic Text Intelligence Analyzer (zero LLMs / zero generative AI).

Uses strict word-boundary regex matching so words like "Manim" NEVER match "man"
and "moving" inside a multi-scene script never hijacks the concept.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

WORD_NUMBERS: dict[str, int] = {
    "zero": 0,
    "one": 1,
    "a": 1,
    "an": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
}

OBJECT_KEYWORDS: dict[str, str] = {
    "apple": "apple",
    "apples": "apple",
    "banana": "banana",
    "bananas": "banana",
    "orange": "orange",
    "oranges": "orange",
    "ball": "ball",
    "balls": "ball",
    "box": "box",
    "boxes": "box",
    "car": "car",
    "cars": "car",
    "vehicle": "car",
    "human": "human",
    "person": "human",
    "man": "human",
    "woman": "human",
    "boy": "human",
    "girl": "human",
    "stickman": "stickman",
    "house": "house",
    "circle": "circle",
    "square": "square",
    "triangle": "triangle",
    "sun": "sun",
    "cloud": "cloud",
}

COLOR_MAP: dict[str, str] = {
    "red": "#EF4444",
    "blue": "#3B82F6",
    "green": "#22C55E",
    "yellow": "#EAB308",
    "orange": "#F97316",
    "purple": "#A855F7",
    "cyan": "#06B6D4",
    "pink": "#EC4899",
    "white": "#F8FAFC",
}


def _has_word(text: str, words: tuple[str, ...]) -> bool:
    """Strict whole-word boundary check (prevents 'man' matching 'manim')."""
    for w in words:
        if re.search(rf"\b{re.escape(w)}\b", text):
            return True
    return False


def _has_phrase(text: str, phrases: tuple[str, ...]) -> bool:
    for p in phrases:
        if re.search(rf"\b{re.escape(p)}\b", text):
            return True
    return False


@dataclass
class AnalysisResult:
    prompt: str
    normalized: str
    concept: str
    title: str
    primary_object: str = "apple"
    quantities: list[int] = field(default_factory=list)
    color: str = "#3B82F6"
    equation: str | None = None
    beats: list[str] = field(default_factory=list)


def _extract_quantities(text: str) -> list[int]:
    out: list[int] = []
    for token in re.findall(
        r"\b(\d{1,2}|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b",
        text,
    ):
        val = int(token) if token.isdigit() else WORD_NUMBERS[token]
        if 0 <= val <= 12:
            out.append(val)
    return out


def _extract_object(text: str, default: str = "apple") -> str:
    for word in re.findall(r"\b[a-z]+\b", text):
        if word in OBJECT_KEYWORDS:
            return OBJECT_KEYWORDS[word]
    return default


def _extract_color(text: str, default: str = "#3B82F6") -> str:
    for word in re.findall(r"\b[a-z]+\b", text):
        if word in COLOR_MAP:
            return COLOR_MAP[word]
    return default


def _extract_equation(text: str) -> str | None:
    m = re.search(
        r"(\d+(?:\.\d+)?\s*[+\-*/×÷]\s*\d+(?:\.\d+)?(?:\s*=\s*\d+(?:\.\d+)?)?)",
        text,
    )
    if m:
        return re.sub(r"\s+", " ", m.group(1)).strip()
    return None


def analyze_prompt(prompt: str) -> AnalysisResult:
    """Deterministic rule-based analyzer mapping any single-scene prompt to a concept."""
    raw = prompt.strip()
    norm = re.sub(r"\s+", " ", raw).strip()
    lower = norm.lower()
    quantities = _extract_quantities(lower)
    color = _extract_color(lower)
    equation = _extract_equation(norm)

    raw_beats = [b.strip() for b in re.split(r"[.!?\n;]+", norm) if b.strip()]
    beats = raw_beats[:4] if raw_beats else [norm]

    # 1. Pythagorean theorem
    if _has_phrase(lower, ("pythagorean", "pythagoras", "hypotenuse")) or "a^2 + b^2" in lower:
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="pythagorean_theorem",
            title="Pythagorean Theorem",
            primary_object="triangle",
            color=color,
            beats=beats,
        )

    # 2. Water cycle
    if _has_phrase(lower, ("water cycle",)) or (
        _has_word(lower, ("evaporation",)) and _has_word(lower, ("condensation",))
    ):
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="water_cycle",
            title="The Water Cycle",
            primary_object="cloud",
            beats=beats,
        )

    # 3. Car moving / rotating wheels (strict word boundaries)
    if _has_word(lower, ("car", "cars", "vehicle")) and _has_word(
        lower, ("move", "moving", "drive", "driving", "road", "wheel", "wheels", "go")
    ):
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="car_motion",
            title="Car Motion & Rotating Wheels",
            primary_object="car",
            color=color,
            beats=beats,
        )

    # 4. Ball bouncing
    if _has_word(lower, ("ball",)) and _has_word(
        lower, ("bounce", "bouncing", "drop", "ground", "gravity", "fall")
    ):
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="ball_bounce",
            title="Bouncing Ball Physics",
            primary_object="ball",
            color=_extract_color(lower, "#38BDF8"),
            beats=beats,
        )

    # 5. Human walking / running (strict word boundaries: "man" NEVER matches "manim"!)
    if _has_word(lower, ("human", "person", "man", "woman", "boy", "girl", "stickman")) and _has_word(
        lower, ("walk", "walking", "run", "running", "step", "steps")
    ):
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="human_walk",
            title="Human Walking Animation",
            primary_object="human",
            color=color,
            beats=beats,
        )

    # 6. Circle transforming into square
    if _has_phrase(lower, ("transform", "transforming", "morph", "turn into", "change into")) and (
        _has_word(lower, ("circle",)) and _has_word(lower, ("square",))
    ):
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="transform_circle_square",
            title="Circle to Square Transform",
            primary_object="circle",
            color=color,
            beats=beats,
        )

    # 7. Multiplication (groups of objects) — skip if prompt is about matrices
    if not _has_word(lower, ("matrix", "matrices")) and _has_phrase(
        lower, ("multiply", "multiplication", "times", "groups of")
    ):
        obj = _extract_object(lower, "apple")
        qs = quantities if len(quantities) >= 2 else [3, 2]
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="multiplication",
            title="Understanding Multiplication",
            primary_object=obj,
            quantities=[max(1, min(4, qs[0])), max(1, min(4, qs[1]))],
            equation=equation,
            beats=beats,
        )

    # 8. Subtraction — skip if prompt is about matrices
    if not _has_word(lower, ("matrix", "matrices")) and _has_phrase(
        lower, ("subtract", "subtraction", "minus", "remove", "removing", "take away", "taking away")
    ):
        obj = _extract_object(lower, "apple")
        if len(quantities) >= 2:
            total, remove = max(2, min(8, quantities[0])), max(1, min(quantities[0] - 1, quantities[1]))
        else:
            total, remove = 5, 2
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="subtraction",
            title="Understanding Subtraction",
            primary_object=obj,
            quantities=[total, remove],
            equation=equation,
            beats=beats,
        )

    # 9. Addition — skip if prompt is about matrices
    if not _has_word(lower, ("matrix", "matrices")) and _has_word(
        lower, ("add", "addition", "plus", "combine", "sum")
    ):
        obj = _extract_object(lower, "apple")
        if len(quantities) >= 2:
            a, b = max(1, min(5, quantities[0])), max(1, min(5, quantities[1]))
        else:
            a, b = 2, 2
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="addition",
            title="Understanding Addition",
            primary_object=obj,
            quantities=[a, b],
            equation=equation,
            beats=beats,
        )

    # 10. Triangle & labeled sides
    if _has_word(lower, ("triangle",)) and _has_word(lower, ("label", "side", "sides")):
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="triangle_sides",
            title="Triangle & Its Sides",
            primary_object="triangle",
            color=color,
            beats=beats,
        )

    # 11. Basic shape creation
    if _has_word(lower, ("circle", "square", "triangle")) and not _has_phrase(
        lower, ("explain", "what is", "how does", "why")
    ):
        obj = _extract_object(lower, "circle")
        return AnalysisResult(
            prompt=raw,
            normalized=norm,
            concept="basic_shape",
            title=norm[:56].rstrip("."),
            primary_object=obj,
            color=color,
            beats=beats,
        )

    # 12. Universal multi-beat kinetic explainer for ANY topic / paragraph
    title_clean = re.sub(
        r"^(explain|describe|show|teach me|what is|how does|how do|create|make)\s+",
        "",
        norm,
        flags=re.IGNORECASE,
    )
    title = title_clean[:54].strip().rstrip(".!?").title() or "Concept Explainer"
    return AnalysisResult(
        prompt=raw,
        normalized=norm,
        concept="topic_explainer",
        title=title,
        primary_object=_extract_object(lower, "circle"),
        color=color,
        equation=equation,
        beats=beats,
    )
