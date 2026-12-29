"""Phase 2 REST API router implementing the Master Specification /api/* endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse

from app.core.security import ensure_safe_id, verify_service_api_key
from app.schemas.api import GenerateRequest, RegenerateSceneRequest
from app.workers.job_manager import job_manager
from engine.objects.library import ASSET_CATALOG
from engine.toolchain.toolchain import probe_toolchain

router = APIRouter(prefix="/api", tags=["manim-api"])


@router.get("/assets")
def list_assets() -> dict[str, object]:
    return {"assets": ASSET_CATALOG}


@router.get("/toolchain/status")
def get_toolchain_status(refresh: bool = False) -> dict[str, object]:
    return probe_toolchain(force_refresh=refresh, run_latex_test=True)


@router.post(
    "/generate",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(verify_service_api_key)],
)
def generate_video(payload: GenerateRequest) -> dict[str, object]:
    if payload.jobId:
        ensure_safe_id(payload.jobId, "jobId")
    if payload.projectId:
        ensure_safe_id(payload.projectId, "projectId")
    return job_manager.enqueue(payload)


@router.get(
    "/jobs/{job_id}",
    dependencies=[Depends(verify_service_api_key)],
)
def get_job_status(job_id: str) -> dict[str, object]:
    ensure_safe_id(job_id, "job_id")
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


@router.get(
    "/jobs/{job_id}/scenes",
    dependencies=[Depends(verify_service_api_key)],
)
def get_job_scenes(job_id: str) -> dict[str, object]:
    ensure_safe_id(job_id, "job_id")
    scenes = job_manager.get_scenes(job_id)
    if scenes is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return {"jobId": job_id, "scenes": scenes}


@router.get(
    "/jobs/{job_id}/inspect",
    dependencies=[Depends(verify_service_api_key)],
)
def get_job_inspection(job_id: str) -> dict[str, object]:
    ensure_safe_id(job_id, "job_id")
    data = job_manager.get_inspection(job_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return data


@router.get(
    "/jobs/{job_id}/scenes/{scene_id}/video",
    dependencies=[Depends(verify_service_api_key)],
)
def get_scene_video(job_id: str, scene_id: str) -> FileResponse:
    ensure_safe_id(job_id, "job_id")
    ensure_safe_id(scene_id, "scene_id")
    path = job_manager.scene_video_file(job_id, scene_id)
    if not path:
        raise HTTPException(status_code=404, detail="Scene video not ready yet.")
    return FileResponse(path=path, media_type="video/mp4", filename=f"{job_id}_{scene_id}.mp4")


@router.post(
    "/jobs/{job_id}/cancel",
    dependencies=[Depends(verify_service_api_key)],
)
def cancel_job(job_id: str) -> dict[str, object]:
    ensure_safe_id(job_id, "job_id")
    job = job_manager.cancel(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


@router.delete(
    "/jobs/{job_id}/artifacts",
    dependencies=[Depends(verify_service_api_key)],
)
def cleanup_job_artifacts(job_id: str) -> dict[str, object]:
    ensure_safe_id(job_id, "job_id")
    cleaned = job_manager.cleanup_job(job_id)
    return {"ok": True, "jobId": job_id, "cleaned": cleaned}


@router.post(
    "/scenes/{scene_id}/regenerate",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(verify_service_api_key)],
)
def regenerate_scene(
    scene_id: str, _payload: RegenerateSceneRequest | None = None
) -> dict[str, object]:
    ensure_safe_id(scene_id, "scene_id")
    job = job_manager.regenerate_scene(scene_id)
    if not job:
        raise HTTPException(status_code=404, detail="Scene not found.")
    return job


@router.get(
    "/videos/{video_id}",
    dependencies=[Depends(verify_service_api_key)],
)
def get_video(video_id: str) -> FileResponse:
    ensure_safe_id(video_id, "video_id")
    path = job_manager.video_file_for(video_id)
    if not path:
        raise HTTPException(status_code=404, detail="Video not found or not yet completed.")
    return FileResponse(path=path, media_type="video/mp4", filename=f"{video_id}.mp4")
