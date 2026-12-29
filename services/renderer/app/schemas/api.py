"""Phase 2 API schemas implementing the 10-stage job lifecycle."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.scene_ir import RenderPresetId, SceneIR

LifecycleStatus = Literal[
    "queued",
    "analyzing",
    "planning",
    "generating",
    "rendering",
    "encoding",
    "uploading",
    "completed",
    "failed",
    "cancelled",
]

RESOLUTION_MAP: dict[str, tuple[int, int]] = {
    "480p": (854, 480),
    "720p": (1280, 720),
    "1080p": (1920, 1080),
}


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, max_length=30000)
    projectId: str | None = Field(default=None, max_length=64)
    jobId: str | None = Field(default=None, max_length=64)
    style: Literal["default", "educational", "general", "minimal"] = "educational"
    theme: Literal["light", "dark_3b1b"] = "light"
    includeAudio: bool = False
    resolution: Literal["480p", "720p", "1080p"] = "480p"
    fps: int = Field(default=15, ge=15, le=30)
    quality: Literal["draft", "standard", "high"] = "draft"
    sceneIR: SceneIR | None = None


class SceneSummaryResponse(BaseModel):
    id: str
    jobId: str
    sceneIndex: int
    sceneType: str
    title: str
    status: LifecycleStatus
    progress: int
    durationSec: float | None = None
    videoPath: str | None = None
    videoUrl: str | None = None
    sceneData: dict[str, object] = Field(default_factory=dict)


class RegenerateSceneRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sceneData: dict[str, object] | None = None


class JobResponse(BaseModel):
    jobId: str
    projectId: str | None = None
    videoId: str | None = None
    prompt: str
    title: str
    status: LifecycleStatus
    progress: int
    resolution: str
    width: int
    height: int
    fps: int
    durationSec: float | None = None
    sizeBytes: int | None = None
    error: str | None = None
    logs: list[str] = Field(default_factory=list)
    sceneCount: int = 1
    createdAt: str
    updatedAt: str
    completedAt: str | None = None


def preset_for_resolution(resolution: str, fps: int) -> RenderPresetId:
    if resolution == "1080p":
        return "1080p30"
    if resolution == "720p":
        return "720p30"
    return "480p15"
