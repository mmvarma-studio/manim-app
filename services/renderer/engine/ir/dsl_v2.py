"""Canonical Pydantic v2 Scene DSL v2.0 mirroring @manim-app/scene-engine."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SCENE_DSL_V2_VERSION = "2.0"

LanguageCode = Literal["en", "te", "hi"]
VisualStyle = Literal[
    "math_viz",
    "physics_viz",
    "chemistry_viz",
    "biology_viz",
    "educational_cartoon",
    "stickman",
    "storytelling",
    "scientific_illustration",
    "minimalist_diagram",
    "professional_presentation",
]
EnvironmentId = Literal[
    "classroom",
    "laboratory",
    "road",
    "city",
    "mountains",
    "space",
    "forest",
    "home",
    "outdoor",
    "clean_math",
    "night_sky",
    "custom",
]
RenderEngineId = Literal["auto", "manim", "svg", "html_css_js"]
SceneRole = Literal[
    "introduction",
    "setup",
    "explanation",
    "demonstration",
    "step_by_step",
    "result",
    "summary",
]
TransitionType = Literal["cut", "fade", "dissolve", "slide_left", "zoom"]
EasingType = Literal["linear", "ease_in", "ease_out", "ease_in_out", "smooth", "spring", "bounce"]
ScientificFidelity = Literal["exact", "simplified", "illustrative"]
CharacterExpression = Literal["neutral", "happy", "curious", "surprised", "thinking", "sad", "speaking"]


class StickmanPose(BaseModel):
    model_config = ConfigDict(extra="allow")
    leftShoulderDeg: float = -35.0
    rightShoulderDeg: float = 35.0
    leftElbowDeg: float = -15.0
    rightElbowDeg: float = 15.0
    leftHipDeg: float = -18.0
    rightHipDeg: float = 18.0
    leftKneeDeg: float = 5.0
    rightKneeDeg: float = -5.0
    torsoTiltDeg: float = 0.0


class StickmanRig(BaseModel):
    model_config = ConfigDict(extra="allow")
    headRadius: float = 0.28
    torsoLength: float = 0.65
    armLength: float = 0.5
    legLength: float = 0.62
    strokeWidth: float = 4.0
    skinColor: str = "#FDE68A"
    shirtColor: str = "#2563EB"
    pantsColor: str = "#1E293B"
    expression: CharacterExpression = "happy"
    pose: StickmanPose = Field(default_factory=StickmanPose)


class PhysicsBody(BaseModel):
    model_config = ConfigDict(extra="allow")
    enabled: bool = False
    massKg: float = Field(default=1.0, gt=0)
    velocity: tuple[float, float] = (0.0, 0.0)
    acceleration: tuple[float, float] = (0.0, 0.0)
    frictionCoeff: float = Field(default=0.0, ge=0.0, le=2.0)
    restitution: float = Field(default=0.6, ge=0.0, le=1.0)
    gravityScale: float = Field(default=0.0, ge=-5.0, le=5.0)
    fidelity: ScientificFidelity = "simplified"


class TransformV2(BaseModel):
    model_config = ConfigDict(extra="allow")
    position: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotationDeg: float = 0.0
    scale: float = Field(default=1.0, ge=0.05, le=12.0)
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    zIndex: int = 10


class DslKeyframe(BaseModel):
    model_config = ConfigDict(extra="allow")
    timeSec: float = Field(ge=0.0)
    position: tuple[float, float, float] | None = None
    rotationDeg: float | None = None
    scale: float | None = None
    opacity: float | None = None
    easing: EasingType = "smooth"


class ObjectProvenance(BaseModel):
    model_config = ConfigDict(extra="allow")
    source: Literal["explicit", "synonym", "concept_default", "fallback", "manual"] = "explicit"
    score: float = 0.0
    reasons: list[str] = Field(default_factory=list)


class DslObjectV2(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    assetId: str
    category: str = "everyday"
    label: str = ""
    groupId: str | None = None
    continuityKey: str | None = None
    color: str = "#3B82F6"
    fillOpacity: float = Field(default=0.85, ge=0.0, le=1.0)
    strokeColor: str | None = None
    strokeWidth: float = Field(default=2.0, ge=0.0, le=20.0)
    text: str | None = None
    latex: str | None = None
    fontFamily: str | None = None
    fontSize: float | None = None
    rig: StickmanRig | None = None
    physics: PhysicsBody | None = None
    transform: TransformV2 = Field(default_factory=TransformV2)
    keyframes: list[DslKeyframe] = Field(default_factory=list)
    visibleFromSec: float = 0.0
    visibleUntilSec: float | None = None
    provenance: ObjectProvenance | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DslActionV2(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    type: str
    targetId: str | None = None
    targetIds: list[str] = Field(default_factory=list)
    targetObjectId: str | None = None
    startSec: float = 0.0
    durationSec: float = Field(default=1.0, ge=0.1, le=60.0)
    easing: EasingType = "smooth"
    params: dict[str, Any] = Field(default_factory=dict)


class CameraKeyframe(BaseModel):
    model_config = ConfigDict(extra="allow")
    timeSec: float = Field(ge=0.0)
    x: float = 0.0
    y: float = 0.0
    zoom: float = Field(default=1.0, ge=0.25, le=5.0)
    rotationDeg: float = 0.0
    depthParallax: float = 0.25
    followTargetId: str | None = None
    easing: EasingType = "smooth"


class CameraTrack(BaseModel):
    model_config = ConfigDict(extra="allow")
    mode: Literal["auto", "manual", "follow"] = "auto"
    keyframes: list[CameraKeyframe] = Field(default_factory=list)


class DialogueLine(BaseModel):
    model_config = ConfigDict(extra="allow")
    speakerId: str
    text: str
    startSec: float = Field(ge=0.0)
    durationSec: float = Field(ge=0.2)


class SubtitleCue(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    startSec: float = Field(ge=0.0)
    endSec: float = Field(ge=0.0)
    text: str
    language: LanguageCode = "en"
    speaker: str | None = None


class AudioCue(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    kind: Literal["narration", "dialogue", "sfx", "bgm", "imported"]
    assetId: str
    startSec: float = 0.0
    durationSec: float | None = None
    trimStartSec: float = 0.0
    trimEndSec: float | None = None
    volume: float = Field(default=1.0, ge=0.0, le=2.0)
    fadeInSec: float = 0.0
    fadeOutSec: float = 0.0
    loop: bool = False
    text: str | None = None


class TimelineMarker(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    timeSec: float = Field(ge=0.0)
    label: str
    color: str = "#F59E0B"


class ValidationCheck(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    passed: bool
    fidelity: ScientificFidelity = "exact"
    message: str


class ValidationReport(BaseModel):
    model_config = ConfigDict(extra="allow")
    ok: bool = True
    fidelity: ScientificFidelity = "exact"
    checks: list[ValidationCheck] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    approximations: list[str] = Field(default_factory=list)
    unsupportedParts: list[str] = Field(default_factory=list)


class RelationshipEdge(BaseModel):
    model_config = ConfigDict(extra="allow")
    source: str
    relation: str
    target: str
    description: str


class CompletenessReport(BaseModel):
    model_config = ConfigDict(extra="allow")
    scorePct: int = Field(default=100, ge=0, le=100)
    passed: bool = True
    coveredObjects: list[str] = Field(default_factory=list)
    missingObjects: list[str] = Field(default_factory=list)
    coveredActions: list[str] = Field(default_factory=list)
    missingActions: list[str] = Field(default_factory=list)
    coveredConcepts: list[str] = Field(default_factory=list)
    missingConcepts: list[str] = Field(default_factory=list)
    coveredRelationships: list[str] = Field(default_factory=list)
    missingRelationships: list[str] = Field(default_factory=list)
    coveredFormulas: list[str] = Field(default_factory=list)
    missingFormulas: list[str] = Field(default_factory=list)
    sequencePreserved: bool = True
    sequenceIssues: list[str] = Field(default_factory=list)
    illustrativeItems: list[str] = Field(default_factory=list)
    unsupportedParts: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class CodeCheckResult(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    name: str
    passed: bool
    message: str
    severity: Literal["info", "warning", "error"] = "error"


class RepairEntry(BaseModel):
    model_config = ConfigDict(extra="allow")
    attempt: int
    sceneId: str
    issue: str
    action: str
    resolved: bool = True


class CodeValidationReport(BaseModel):
    model_config = ConfigDict(extra="allow")
    ok: bool = True
    checks: list[CodeCheckResult] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    repairAttempts: int = 0
    repairs: list[RepairEntry] = Field(default_factory=list)


class SceneV2(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    role: SceneRole = "demonstration"
    title: str
    purpose: str = ""
    description: str = ""
    engine: RenderEngineId = "auto"
    templateKind: str = "generic_visual"
    domain: str = "general_science"
    environment: EnvironmentId = "clean_math"
    customBackgroundAssetId: str | None = None
    durationSec: float = Field(default=3.5, ge=0.5, le=120.0)
    transitionOut: TransitionType = "fade"
    transitionDurationSec: float = Field(default=0.45, ge=0.0, le=2.5)
    objects: list[DslObjectV2] = Field(default_factory=list)
    actions: list[DslActionV2] = Field(default_factory=list)
    labels: list[str] = Field(default_factory=list)
    equations: list[dict[str, str]] = Field(default_factory=list)
    relationships: list[RelationshipEdge] = Field(default_factory=list)
    camera: CameraTrack = Field(default_factory=CameraTrack)
    narration: str = ""
    endingCondition: str = ""
    requiredTools: list[str] = Field(default_factory=list)
    sourceClauseIds: list[int] = Field(default_factory=list)
    illustrativeNotes: list[str] = Field(default_factory=list)
    dialogue: list[DialogueLine] = Field(default_factory=list)
    subtitles: list[SubtitleCue] = Field(default_factory=list)
    audioCues: list[AudioCue] = Field(default_factory=list)
    markers: list[TimelineMarker] = Field(default_factory=list)
    mathData: dict[str, Any] = Field(default_factory=dict)
    chartData: dict[str, Any] | None = None


class ExportProfile(BaseModel):
    model_config = ConfigDict(extra="allow")
    format: Literal["mp4", "webm", "gif"] = "mp4"
    codec: Literal["h264", "vp9", "gif"] = "h264"
    width: int = Field(default=1920, ge=320, le=3840)
    height: int = Field(default=1080, ge=240, le=2160)
    fps: int = Field(default=30, ge=10, le=60)
    aspect: Literal["landscape", "portrait", "square", "custom"] = "landscape"
    bitrateKbps: int = Field(default=6000, ge=500, le=30000)
    quality: Literal["draft", "medium", "high", "ultra"] = "high"
    includeAudio: bool = True
    burnSubtitles: bool = False


class SceneDslV2(BaseModel):
    model_config = ConfigDict(extra="allow")
    dslVersion: Literal["2.0"] = "2.0"
    projectId: str | None = None
    title: str
    prompt: str = ""
    language: LanguageCode = "en"
    subject: str = "general_science"
    conceptId: str | None = None
    style: VisualStyle = "educational_cartoon"
    theme: Literal["light", "dark_3b1b"] = "light"
    domains: list[str] = Field(default_factory=list)
    selectedTools: list[str] = Field(default_factory=list)
    defaultEnvironment: EnvironmentId = "clean_math"
    exportProfile: ExportProfile = Field(default_factory=ExportProfile)
    scenes: list[SceneV2] = Field(min_length=1, max_length=40)
    relationships: list[RelationshipEdge] = Field(default_factory=list)
    validation: ValidationReport = Field(default_factory=ValidationReport)
    completeness: CompletenessReport = Field(default_factory=CompletenessReport)
    codeValidation: CodeValidationReport = Field(default_factory=CodeValidationReport)
    knowledgeVersion: str = "1.0.0"
    policy: Literal["strict_no_ai"] = "strict_no_ai"
