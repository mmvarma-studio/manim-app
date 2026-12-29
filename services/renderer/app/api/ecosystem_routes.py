"""REST API v2 router exposing every Universal Animation Ecosystem backend engine."""

from __future__ import annotations

import json
import shutil
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from app.core.security import ensure_safe_id, verify_service_api_key
from engine.audio import BUNDLED_AUDIO_SPECS, ensure_bundled_audio
from engine.ir.dsl_v2 import ExportProfile, SceneDslV2
from engine.nlp.knowledge_loader import get_knowledge_base
from engine.planner.universal_planner import plan_prompt_to_dsl_v2
from engine.plugins import list_installed_plugins, validate_plugin_manifest
from engine.renderer.composer import probe_media
from engine.renderer.dsl_v2_renderer import render_dsl_v2_to_video
from engine.renderer.manim_code_gen import generate_manim_code_for_dsl
from engine.security import execute_approved_python_local, inspect_python_source, is_custom_python_allowed
from engine.telemetry import check_runtime_dependencies, classify_error, collect_system_metrics
from engine.tts import list_offline_voices, synthesize_narration_wav
from engine.validator.suite import validate_dsl_v2

router = APIRouter(prefix="/api/v2", tags=["ecosystem-v2"])

BASE_DIR = Path(__file__).resolve().parents[2]
GEN_V2_DIR = BASE_DIR / "generated" / "v2"
CACHE_V2_DIR = BASE_DIR / "generated" / "scene_cache"
AUDIO_DIR = BASE_DIR / "assets" / "audio"
PLUGINS_DIR = BASE_DIR / "storage" / "plugins"

_LOCK = threading.Lock()
_V2_JOBS: dict[str, dict[str, Any]] = {}


class PlanRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    prompt: str = Field(min_length=1, max_length=4000)
    language: str | None = None
    styleOverride: str | None = None
    environmentOverride: str | None = None
    engineOverride: str | None = None
    manualObjectOverrides: dict[str, str] | None = None
    exportProfile: dict[str, Any] | None = None


class RenderDslRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    jobId: str | None = None
    dsl: SceneDslV2
    synthesizeTts: bool = False
    ttsVoiceId: str | None = None


class TtsSynthRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    text: str = Field(min_length=1, max_length=1500)
    language: str = "en"
    voiceId: str | None = None
    rate: int = 0


class PluginValidateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    manifest: dict[str, Any]
    pythonSource: str | None = None


class PythonInspectRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    source: str = Field(min_length=1, max_length=60000)


class PythonExecuteRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    source: str = Field(min_length=1, max_length=60000)
    approvedSha256: str = Field(min_length=32, max_length=128)
    timeoutSec: int = Field(default=30, ge=1, le=120)


@router.get("/knowledge")
def get_knowledge_summary() -> dict[str, Any]:
    kb = get_knowledge_base()
    return {
        "manifest": kb.manifest,
        "counts": {
            "concepts": len(kb.concepts),
            "objects": len(kb.objects),
            "environments": len(kb.environments),
            "actions": len(kb.actions),
            "templates": len(kb.templates),
            "synonymsEn": len(kb.synonyms_en),
            "synonymsTe": len(kb.synonyms_te),
        },
        "policy": "strict_no_ai",
    }


@router.get("/objects")
def list_objects() -> dict[str, Any]:
    return {"objects": get_knowledge_base().objects}


@router.get("/environments")
def list_environments() -> dict[str, Any]:
    return {"environments": get_knowledge_base().environments}


@router.get("/audio/bundled")
def list_bundled_audio() -> dict[str, Any]:
    ensure_bundled_audio(AUDIO_DIR)
    return {
        "assets": [
            {"id": aid, "kind": kind, "description": desc, "url": f"/api/v2/audio/bundled/{aid}"}
            for aid, (kind, desc) in BUNDLED_AUDIO_SPECS.items()
        ]
    }


@router.get("/audio/bundled/{asset_id}")
def get_bundled_audio(asset_id: str) -> FileResponse:
    ensure_safe_id(asset_id, "asset_id")
    files = ensure_bundled_audio(AUDIO_DIR)
    path = files.get(asset_id)
    if not path or not path.is_file():
        raise HTTPException(status_code=404, detail="Audio asset not found.")
    return FileResponse(path=path, media_type="audio/wav", filename=f"{asset_id}.wav")


@router.post("/plan", dependencies=[Depends(verify_service_api_key)])
def plan_prompt(req: PlanRequest) -> dict[str, Any]:
    dsl = plan_prompt_to_dsl_v2(
        req.prompt,
        language=req.language,
        style_override=req.styleOverride,
        environment_override=req.environmentOverride,
        engine_override=req.engineOverride,
        manual_object_overrides=req.manualObjectOverrides,
        export_profile=req.exportProfile,
    )
    return {
        "dsl": dsl.model_dump(mode="json"),
        "manimCode": generate_manim_code_for_dsl(dsl),
        "validation": dsl.validation.model_dump(mode="json"),
        "completeness": dsl.completeness.model_dump(mode="json"),
        "selectedTools": dsl.selectedTools,
    }


@router.post("/validate", dependencies=[Depends(verify_service_api_key)])
def validate_dsl(dsl: SceneDslV2) -> dict[str, Any]:
    report = validate_dsl_v2(dsl)
    return {
        "validation": report.model_dump(mode="json"),
        "manimCode": generate_manim_code_for_dsl(dsl),
    }


def _run_v2_render(job_id: str, req: RenderDslRequest) -> None:
    job_dir = GEN_V2_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    ext = req.dsl.exportProfile.format
    out_video = job_dir / f"{job_id}.{ext}"

    def _update(**kw: Any) -> None:
        with _LOCK:
            _V2_JOBS[job_id].update(kw, updatedAt=datetime.now(timezone.utc).isoformat())

    try:
        _update(status="validating", progress=15)
        report = validate_dsl_v2(req.dsl)
        if not report.ok:
            raise ValueError("DSL validation failed: " + "; ".join(c.message for c in report.checks if not c.passed))

        narration_wavs: list[tuple[float, Path]] = []
        if req.synthesizeTts:
            _update(status="synthesizing_tts", progress=25)
            offset = 0.0
            for idx, sc in enumerate(req.dsl.scenes):
                if sc.narration.strip():
                    wav_p = job_dir / f"tts_{idx:02d}.wav"
                    synthesize_narration_wav(
                        sc.narration,
                        wav_p,
                        language=req.dsl.language,
                        voice_id=req.ttsVoiceId,
                        fallback_duration_sec=sc.durationSec,
                    )
                    narration_wavs.append((offset, wav_p))
                offset += sc.durationSec

        _update(status="rendering", progress=40)
        res = render_dsl_v2_to_video(
            req.dsl,
            out_video,
            cache_dir=CACHE_V2_DIR,
            work_dir=job_dir / "work",
            narration_wavs=narration_wavs,
        )
        _update(
            status="completed",
            progress=100,
            completedAt=datetime.now(timezone.utc).isoformat(),
            videoPath=res["videoPath"],
            srtPath=res["srtPath"],
            vttPath=res["vttPath"],
            thumbnailPath=res["thumbnailPath"],
            durationSec=res["durationSec"],
            sizeBytes=res["sizeBytes"],
            scenesRendered=res["scenesRendered"],
            sceneErrors=res["sceneErrors"],
            engineReports=res["engineReports"],
            videoUrl=f"/api/v2/jobs/{job_id}/video",
            thumbnailUrl=f"/api/v2/jobs/{job_id}/thumbnail",
            subtitlesUrl=f"/api/v2/jobs/{job_id}/subtitles",
        )
    except Exception as exc:
        classified = classify_error(exc)
        _update(
            status="failed",
            error=classified.message,
            errorCode=classified.code,
            recovery=classified.recovery,
            retryable=classified.retryable,
        )


@router.post("/render", status_code=status.HTTP_202_ACCEPTED, dependencies=[Depends(verify_service_api_key)])
def submit_v2_render(req: RenderDslRequest) -> dict[str, Any]:
    job_id = req.jobId or f"v2_{uuid.uuid4().hex[:14]}"
    ensure_safe_id(job_id, "jobId")
    now = datetime.now(timezone.utc).isoformat()
    record = {
        "jobId": job_id,
        "title": req.dsl.title,
        "status": "queued",
        "progress": 5,
        "createdAt": now,
        "updatedAt": now,
        "error": None,
        "format": req.dsl.exportProfile.format,
    }
    with _LOCK:
        _V2_JOBS[job_id] = record
    threading.Thread(target=_run_v2_render, args=(job_id, req), daemon=True).start()
    return record


@router.get("/jobs/{job_id}", dependencies=[Depends(verify_service_api_key)])
def get_v2_job(job_id: str) -> dict[str, Any]:
    ensure_safe_id(job_id, "job_id")
    with _LOCK:
        rec = _V2_JOBS.get(job_id)
    if not rec:
        raise HTTPException(status_code=404, detail="V2 render job not found.")
    return rec


@router.get("/jobs/{job_id}/video")
def get_v2_job_video(job_id: str) -> FileResponse:
    ensure_safe_id(job_id, "job_id")
    with _LOCK:
        rec = _V2_JOBS.get(job_id)
    if not rec or not rec.get("videoPath"):
        raise HTTPException(status_code=404, detail="Video not ready.")
    vp = Path(rec["videoPath"])
    mime = "video/webm" if vp.suffix == ".webm" else ("image/gif" if vp.suffix == ".gif" else "video/mp4")
    return FileResponse(path=vp, media_type=mime, filename=vp.name)


@router.get("/jobs/{job_id}/thumbnail")
def get_v2_job_thumbnail(job_id: str) -> FileResponse:
    ensure_safe_id(job_id, "job_id")
    with _LOCK:
        rec = _V2_JOBS.get(job_id)
    if not rec or not rec.get("thumbnailPath"):
        raise HTTPException(status_code=404, detail="Thumbnail not ready.")
    return FileResponse(path=Path(rec["thumbnailPath"]), media_type="image/png", filename=f"{job_id}_thumb.png")


@router.get("/jobs/{job_id}/subtitles")
def get_v2_job_subtitles(job_id: str) -> FileResponse:
    ensure_safe_id(job_id, "job_id")
    with _LOCK:
        rec = _V2_JOBS.get(job_id)
    if not rec or not rec.get("vttPath"):
        raise HTTPException(status_code=404, detail="Subtitles not ready.")
    return FileResponse(path=Path(rec["vttPath"]), media_type="text/vtt", filename=f"{job_id}.vtt")


@router.get("/tts/voices")
def get_tts_voices() -> dict[str, Any]:
    voices = [v.__dict__ for v in list_offline_voices()]
    return {"voices": voices, "policy": "offline_non_ai_only"}


@router.post("/tts/synthesize", dependencies=[Depends(verify_service_api_key)])
def synth_tts(req: TtsSynthRequest) -> dict[str, Any]:
    out_id = f"tts_{uuid.uuid4().hex[:12]}"
    out_path = GEN_V2_DIR / "tts" / f"{out_id}.wav"
    res = synthesize_narration_wav(req.text, out_path, language=req.language, voice_id=req.voiceId, rate=req.rate)
    return {**res, "audioId": out_id, "url": f"/api/v2/tts/file/{out_id}"}


@router.get("/tts/file/{audio_id}")
def get_tts_file(audio_id: str) -> FileResponse:
    ensure_safe_id(audio_id, "audio_id")
    p = GEN_V2_DIR / "tts" / f"{audio_id}.wav"
    if not p.is_file():
        raise HTTPException(status_code=404, detail="TTS audio not found.")
    return FileResponse(path=p, media_type="audio/wav", filename=f"{audio_id}.wav")


@router.get("/plugins")
def list_plugins() -> dict[str, Any]:
    return {"plugins": list_installed_plugins(PLUGINS_DIR), "customPythonAllowed": is_custom_python_allowed()}


@router.post("/plugins/validate", dependencies=[Depends(verify_service_api_key)])
def validate_plugin(req: PluginValidateRequest) -> dict[str, Any]:
    res = validate_plugin_manifest(req.manifest, python_source=req.pythonSource)
    return res.__dict__


@router.post("/python/inspect", dependencies=[Depends(verify_service_api_key)])
def inspect_python(req: PythonInspectRequest) -> dict[str, Any]:
    return {**inspect_python_source(req.source).__dict__, "customPythonAllowed": is_custom_python_allowed()}


@router.post("/python/execute", dependencies=[Depends(verify_service_api_key)])
def execute_python(req: PythonExecuteRequest) -> dict[str, Any]:
    return execute_approved_python_local(req.source, approved_sha256=req.approvedSha256, timeout_sec=req.timeoutSec)


@router.get("/system/metrics")
def get_metrics() -> dict[str, Any]:
    return collect_system_metrics(GEN_V2_DIR if GEN_V2_DIR.exists() else BASE_DIR)


@router.get("/system/dependencies")
def get_dependencies() -> dict[str, Any]:
    return check_runtime_dependencies()
