"""Shared data models for the Universal Multi-Subject Text-to-Manim Engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal, Protocol

SubjectId = Literal[
    "mathematics",
    "physics",
    "chemistry",
    "biology",
    "computer_science",
    "electronics",
    "engineering",
    "environmental_science",
    "geography",
    "astronomy",
    "general_science",
    "unknown",
]


@dataclass(frozen=True)
class SubjectTheme:
    subject: SubjectId
    label: str
    accent: str
    tint_bg: str


SUBJECT_THEMES: dict[SubjectId, SubjectTheme] = {
    "mathematics": SubjectTheme("mathematics", "Mathematics", "#2563EB", "#DBEAFE"),
    "physics": SubjectTheme("physics", "Physics", "#0284C7", "#E0F2FE"),
    "chemistry": SubjectTheme("chemistry", "Chemistry", "#0D9488", "#CCFBF1"),
    "biology": SubjectTheme("biology", "Biology", "#16A34A", "#DCFCE7"),
    "computer_science": SubjectTheme("computer_science", "Computer Science", "#7C3AED", "#EDE9FE"),
    "electronics": SubjectTheme("electronics", "Electronics", "#D97706", "#FEF3C7"),
    "engineering": SubjectTheme("engineering", "Engineering", "#475569", "#E2E8F0"),
    "environmental_science": SubjectTheme("environmental_science", "Environmental Science", "#15803D", "#DCFCE7"),
    "geography": SubjectTheme("geography", "Geography", "#0891B2", "#CFFAFE"),
    "astronomy": SubjectTheme("astronomy", "Astronomy", "#4F46E5", "#E0E7FF"),
    "general_science": SubjectTheme("general_science", "General Science", "#6366F1", "#E0E7FF"),
    "unknown": SubjectTheme("unknown", "Unknown", "#64748B", "#F1F5F9"),
}


@dataclass
class ScientificFactCheck:
    name: str
    ok: bool
    detail: str
    simplified: bool = False


@dataclass
class UniversalPlan:
    supported: bool
    subject: SubjectId
    concept: str
    scene_kind: str
    title: str
    raw_prompt: str
    objects: list[str] = field(default_factory=list)
    relationships: list[str] = field(default_factory=list)
    equations: list[str] = field(default_factory=list)
    checks: list[ScientificFactCheck] = field(default_factory=list)
    simplified_note: str | None = None
    unsupported_reason: str | None = None
    metadata: dict[str, object] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class SubjectModule(Protocol):
    """Extensible contract for registering new educational subjects."""

    subject_id: SubjectId
    display_name: str
    keywords: tuple[str, ...]

    def match(self, lower_prompt: str, raw_prompt: str) -> UniversalPlan | None: ...
