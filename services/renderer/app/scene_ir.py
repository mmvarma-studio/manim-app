"""Strict Pydantic v2 mirror of packages/scene-engine SceneIR v1."""

from __future__ import annotations

import re
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SCENE_IR_VERSION = "1.0"

MAX_SCENES = 5
MAX_OBJECTS_PER_SCENE = 25
MAX_ACTIONS_PER_SCENE = 40
MAX_TOTAL_DURATION_SEC = 60.0

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")

ALLOWED_LATEX_COMMANDS = {
    "frac",
    "sqrt",
    "cdot",
    "times",
    "div",
    "pm",
    "pi",
    "theta",
    "alpha",
    "beta",
    "gamma",
    "leq",
    "geq",
    "neq",
    "approx",
    "text",
    "left",
    "right",
}

DANGEROUS_LATEX_RE = re.compile(
    r"\\(?:input|include|write|read|openin|openout|immediate|catcode|def|let|newcommand|"
    r"renewcommand|usepackage|href|url|directlua|special)\b",
    re.IGNORECASE,
)

SAFE_MATH_CHARS_RE = re.compile(r"^[a-zA-Z0-9\s+\-*/=^_{}()[\].,<>|\\:]+$")

Direction = Literal["left", "right", "up", "down", "center", "forward", "backward"]
ActionType = Literal[
    "create",
    "draw",
    "show",
    "hide",
    "move",
    "rotate",
    "scale",
    "transform",
    "fade",
    "bounce",
    "label_sides",
    "highlight",
    "wait",
]
TemplateId = Literal[
    "custom",
    "arithmetic_equation",
    "triangle_side_labels",
    "pythagorean_theorem",
]
Category = Literal["general", "educational"]
RenderPresetId = Literal["480p15", "720p30", "1080p30"]


def is_safe_math_expression(expr: str) -> bool:
    if not expr or len(expr) > 160:
        return False
    if DANGEROUS_LATEX_RE.search(expr):
        return False
    for match in re.finditer(r"\\([a-zA-Z]+)", expr):
        if match.group(1) not in ALLOWED_LATEX_COMMANDS:
            return False
    return bool(SAFE_MATH_CHARS_RE.match(expr))


def _check_safe_id(value: str) -> str:
    if not SAFE_ID_RE.match(value):
        raise ValueError(f"Unsafe ID: {value!r}")
    return value


def _check_hex_color(value: str) -> str:
    if not HEX_COLOR_RE.match(value):
        raise ValueError(f"Invalid hex color: {value!r}")
    return value


class RenderSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preset: RenderPresetId = "480p15"
    width: int = Field(default=854, ge=320, le=1920)
    height: int = Field(default=480, ge=240, le=1080)
    fps: int = Field(default=15, ge=10, le=30)


class BaseSceneObject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    color: str = "#3B82F6"
    fillOpacity: float = Field(default=0.25, ge=0, le=1)
    strokeWidth: float = Field(default=4, ge=0.5, le=12)
    scale: float = Field(default=1, ge=0.1, le=5)
    position: tuple[float, float, float] = (0.0, 0.0, 0.0)
    label: str | None = Field(default=None, max_length=80)

    @field_validator("id")
    @classmethod
    def validate_id(cls, v: str) -> str:
        return _check_safe_id(v)

    @field_validator("color")
    @classmethod
    def validate_color(cls, v: str) -> str:
        return _check_hex_color(v)

    @field_validator("position")
    @classmethod
    def validate_position(cls, v: tuple[float, float, float]) -> tuple[float, float, float]:
        x, y, z = v
        if not (-10 <= x <= 10 and -6 <= y <= 6 and -5 <= z <= 5):
            raise ValueError(f"Position out of bounds: {v}")
        return v


class CircleObject(BaseSceneObject):
    type: Literal["circle"]
    radius: float = Field(default=1.2, ge=0.1, le=3.5)


class SquareObject(BaseSceneObject):
    type: Literal["square"]
    sideLength: float = Field(default=2.0, ge=0.2, le=5.0)


class RectangleObject(BaseSceneObject):
    type: Literal["rectangle"]
    width: float = Field(default=2.8, ge=0.2, le=8.0)
    height: float = Field(default=1.6, ge=0.2, le=5.0)


class TriangleObject(BaseSceneObject):
    type: Literal["triangle"]
    sideLength: float = Field(default=2.6, ge=0.4, le=5.0)
    rightTriangle: bool = False
    legA: float = Field(default=2.4, ge=0.5, le=5.0)
    legB: float = Field(default=3.2, ge=0.5, le=6.0)
    sideLabels: tuple[str, str, str] | None = None
    showRightAngle: bool = False


class LineObject(BaseSceneObject):
    type: Literal["line"]
    endPosition: tuple[float, float, float] = (2.0, 0.0, 0.0)


class ArrowObject(BaseSceneObject):
    type: Literal["arrow"]
    endPosition: tuple[float, float, float] = (2.0, 0.0, 0.0)


class DotObject(BaseSceneObject):
    type: Literal["dot"]
    radius: float = Field(default=0.12, ge=0.04, le=0.6)


class TextObject(BaseSceneObject):
    type: Literal["text"]
    text: str = Field(min_length=1, max_length=160)
    fontSize: float = Field(default=36, ge=14, le=96)


class EquationObject(BaseSceneObject):
    type: Literal["equation"]
    latex: str = Field(min_length=1, max_length=160)
    fallbackText: str = Field(min_length=1, max_length=160)
    fontSize: float = Field(default=56, ge=18, le=108)

    @field_validator("latex")
    @classmethod
    def validate_latex(cls, v: str) -> str:
        if not is_safe_math_expression(v):
            raise ValueError(f"Unsafe or disallowed LaTeX expression: {v!r}")
        return v


class GraphObject(BaseSceneObject):
    type: Literal["graph"]
    expression: str = Field(default="x", min_length=1, max_length=80)
    xRange: tuple[float, float] = (-4.0, 4.0)
    yRange: tuple[float, float] = (-3.0, 3.0)


class StickmanObject(BaseSceneObject):
    type: Literal["stickman"]
    height: float = Field(default=2.0, ge=0.6, le=4.0)


SceneObject = Annotated[
    Union[
        CircleObject,
        SquareObject,
        RectangleObject,
        TriangleObject,
        LineObject,
        ArrowObject,
        DotObject,
        TextObject,
        EquationObject,
        GraphObject,
        StickmanObject,
    ],
    Field(discriminator="type"),
]


class SceneAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    type: ActionType
    targetId: str
    duration: float = Field(default=1.0, ge=0.1, le=10.0)
    delay: float = Field(default=0.0, ge=0.0, le=5.0)
    direction: Direction | None = None
    distance: float | None = Field(default=None, ge=0.1, le=6.0)
    angleDeg: float | None = Field(default=None, ge=-720, le=720)
    factor: float | None = Field(default=None, ge=0.1, le=5.0)
    targetObjectId: str | None = None
    text: str | None = Field(default=None, max_length=120)
    color: str | None = None
    sideLabels: tuple[str, str, str] | None = None

    @field_validator("id", "targetId")
    @classmethod
    def validate_ids(cls, v: str) -> str:
        return _check_safe_id(v)

    @field_validator("targetObjectId")
    @classmethod
    def validate_optional_id(cls, v: str | None) -> str | None:
        return _check_safe_id(v) if v is not None else None

    @field_validator("color")
    @classmethod
    def validate_optional_color(cls, v: str | None) -> str | None:
        return _check_hex_color(v) if v is not None else None


class ParseWarning(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(max_length=64)
    message: str = Field(max_length=240)
    segment: str | None = Field(default=None, max_length=160)


class SceneSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str = Field(min_length=1, max_length=100)
    templateId: TemplateId = "custom"
    objects: list[SceneObject] = Field(max_length=MAX_OBJECTS_PER_SCENE)
    actions: list[SceneAction] = Field(max_length=MAX_ACTIONS_PER_SCENE)
    caption: str | None = Field(default=None, max_length=160)
    holdDuration: float = Field(default=1.0, ge=0.2, le=5.0)

    @field_validator("id")
    @classmethod
    def validate_id(cls, v: str) -> str:
        return _check_safe_id(v)


class SceneIR(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal["1.0"] = "1.0"
    category: Category
    prompt: str = Field(min_length=1, max_length=1200)
    title: str = Field(min_length=1, max_length=120)
    backgroundColor: str = "#0F172A"
    settings: RenderSettings
    scenes: list[SceneSpec] = Field(min_length=1, max_length=MAX_SCENES)
    summary: str = Field(max_length=280)
    warnings: list[ParseWarning] = Field(default_factory=list)

    @field_validator("backgroundColor")
    @classmethod
    def validate_bg(cls, v: str) -> str:
        return _check_hex_color(v)

    @model_validator(mode="after")
    def validate_integrity_and_limits(self) -> "SceneIR":
        total_duration = 0.0
        for scene in self.scenes:
            obj_ids: set[str] = set()
            for obj in scene.objects:
                if obj.id in obj_ids:
                    raise ValueError(f"Duplicate object id {obj.id!r} in scene {scene.id!r}")
                obj_ids.add(obj.id)

            act_ids: set[str] = set()
            for act in scene.actions:
                if act.id in act_ids:
                    raise ValueError(f"Duplicate action id {act.id!r} in scene {scene.id!r}")
                act_ids.add(act.id)
                if act.type != "wait" and act.targetId not in obj_ids:
                    raise ValueError(
                        f"Action {act.id!r} references missing object {act.targetId!r}"
                    )
                if act.targetObjectId and act.targetObjectId not in obj_ids:
                    raise ValueError(
                        f"Action {act.id!r} references missing targetObjectId {act.targetObjectId!r}"
                    )
                total_duration += act.duration + act.delay

            total_duration += scene.holdDuration

        if total_duration > MAX_TOTAL_DURATION_SEC:
            raise ValueError(
                f"Total duration {total_duration:.1f}s exceeds limit {MAX_TOTAL_DURATION_SEC}s"
            )
        return self
