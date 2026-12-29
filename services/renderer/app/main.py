"""FastAPI rendering service for deterministic no-AI Text-to-Manim video creation."""

from __future__ import annotations

import hmac
import os
import shutil
import uuid

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from .api.ecosystem_routes import router as ecosystem_router
from .api.routes import router as api_router
from .core.fingerprint import CODE_FINGERPRINT
from .factory import is_latex_available
from .job_store import JobStore
from .scene_ir import SAFE_ID_RE, SceneIR
from .storage import LocalVideoStorage

app = FastAPI(
    title="ManimStudio Renderer Service",
    version="0.2.0",
    description="Deterministic, strictly no-AI Manim CE + FFmpeg rendering service.",
)
app.include_router(api_router)
app.include_router(ecosystem_router)

allowed_origins = [
    o.strip()
    for o in os.environ.get(
        "RENDERER_CORS_ORIGINS", "http://localhost:3001,http://127.0.0.1:3001"
    ).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

storage = LocalVideoStorage()
job_store = JobStore(storage=storage)


def verify_api_key(x_renderer_api_key: str | None = Header(default=None)) -> None:
    expected = os.environ.get("RENDERER_API_KEY", "").strip()
    if not expected:
        return
    if not x_renderer_api_key or not hmac.compare_digest(x_renderer_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Renderer-Api-Key header.",
        )


def _ensure_safe_job_id(job_id: str) -> str:
    if not SAFE_ID_RE.match(job_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid jobId format.",
        )
    return job_id


class SubmitRenderJobRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jobId: str | None = Field(default=None, max_length=64)
    sceneIR: SceneIR


@app.get("/health")
def health() -> dict[str, object]:
    stats = job_store.stats()
    return {
        "status": "ok",
        "service": "manim-renderer",
        "codeFingerprint": CODE_FINGERPRINT,
        "latexAvailable": is_latex_available(),
        "ffmpegAvailable": bool(shutil.which("ffmpeg")),
        "ffprobeAvailable": bool(shutil.which("ffprobe")),
        **stats,
    }


@app.post(
    "/render/jobs",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(verify_api_key)],
)
def submit_render_job(payload: SubmitRenderJobRequest) -> dict[str, object]:
    job_id = payload.jobId or f"job_{uuid.uuid4().hex[:16]}"
    _ensure_safe_job_id(job_id)

    try:
        record = job_store.submit(job_id, payload.sceneIR)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return record.to_dict()


@app.get(
    "/render/jobs/{job_id}",
    dependencies=[Depends(verify_api_key)],
)
def get_render_job(job_id: str) -> dict[str, object]:
    _ensure_safe_job_id(job_id)
    record = job_store.get(job_id)
    if not record:
        raise HTTPException(status_code=404, detail="Render job not found.")
    return record.to_dict()


@app.post(
    "/render/jobs/{job_id}/cancel",
    dependencies=[Depends(verify_api_key)],
)
def cancel_render_job(job_id: str) -> dict[str, object]:
    _ensure_safe_job_id(job_id)
    record = job_store.cancel(job_id)
    if not record:
        raise HTTPException(status_code=404, detail="Render job not found.")
    return record.to_dict()


@app.get(
    "/render/jobs/{job_id}/video",
    dependencies=[Depends(verify_api_key)],
)
def get_render_video(job_id: str) -> FileResponse:
    _ensure_safe_job_id(job_id)
    record = job_store.get(job_id)
    if not record:
        raise HTTPException(status_code=404, detail="Render job not found.")
    if record.status != "completed":
        raise HTTPException(
            status_code=409,
            detail=f"Video not ready (current status: {record.status}).",
        )
    path = storage.get_path(job_id)
    if not path:
        raise HTTPException(status_code=404, detail="Rendered video file missing.")
    return FileResponse(
        path=path,
        media_type="video/mp4",
        filename=f"{job_id}.mp4",
    )


@app.delete(
    "/render/jobs/{job_id}",
    dependencies=[Depends(verify_api_key)],
)
def delete_render_job(job_id: str) -> dict[str, bool]:
    _ensure_safe_job_id(job_id)
    deleted = job_store.delete(job_id)
    return {"deleted": deleted}
