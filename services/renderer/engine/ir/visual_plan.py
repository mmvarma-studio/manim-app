"""Strict Pydantic v2 VisualPlanIR produced by AutomaticVisualObjectEngine."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SelectedObjectIR(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    type: str
    category: str
    quantity: int = Field(default=1, ge=1, le=24)
    color: str = "#3B82F6"
    source: Literal["explicit", "synonym", "concept_default", "composed", "environment"]
    score: int = 0
    reasons: list[str] = Field(default_factory=list)
    available_actions: list[str] = Field(default_factory=list)
    positions: list[tuple[float, float]] = Field(default_factory=list)


class RelationshipIR(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    relation: str
    target: str
    description: str


class SubtitleSegmentIR(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_sec: float = Field(ge=0)
    end_sec: float = Field(ge=0)
    text: str = Field(max_length=240)


class PlannedVisualSceneIR(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    type: str
    title: str
    objects: list[str] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)
    duration_sec: float = Field(default=2.0, ge=0.5, le=20.0)
    narration: str = ""
    subtitles: list[SubtitleSegmentIR] = Field(default_factory=list)
    math_data: dict[str, object] = Field(default_factory=dict)


class VisualPlanIR(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal["2.0"] = "2.0"
    supported: bool = True
    unsupported_reason: str | None = None
    prompt: str
    topic: str
    concept: str
    visual_style: str = "2d_cartoon"
    environment: str = "clean_math"
    selected_objects: list[SelectedObjectIR] = Field(default_factory=list)
    relationships: list[RelationshipIR] = Field(default_factory=list)
    scenes: list[PlannedVisualSceneIR] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
