"""10-stage background job manager supporting single-scene and 25-scene scripts."""

from __future__ import annotations

import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import get_config
from app.core.logging import get_logger
from app.core.security import SAFE_ID_RE, resolve_safe_child
from app.encoder import probe_video
from app.runner import RenderCancelled, render_scene_to_mp4
from app.schemas.api import (
    RESOLUTION_MAP,
    GenerateRequest,
    LifecycleStatus,
)
from engine.analyzer.pipeline import analyze_prompt
from engine.analyzer.script_parser import parse_script
from engine.generator.concept_scenes import render_concept_to_mp4
from engine.generator.universal_runner import render_universal_plan_to_mp4
from engine.renderer.segment_stitcher import (
    render_script_scene_segment,
    stitch_mp4_segments,
)
from engine.subjects.recognition import SubjectRecognitionEngine
from engine.subjects.validator import ScientificCorrectnessValidator

logger = get_logger("manim.worker")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class SceneState:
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
    sceneData: dict[str, object] = field(default_factory=dict)


@dataclass
class ManagedJob:
    jobId: str
    projectId: str | None
    videoId: str | None
    prompt: str
    title: str
    status: LifecycleStatus
    progress: int
    resolution: str
    width: int
    height: int
    fps: int
    createdAt: str
    updatedAt: str
    completedAt: str | None = None
    durationSec: float | None = None
    sizeBytes: int | None = None
    error: str | None = None
    logs: list[str] = field(default_factory=list)
    scenes: list[SceneState] = field(default_factory=list)

    def to_job_dict(self) -> dict[str, object]:
        return {
            "jobId": self.jobId,
            "projectId": self.projectId,
            "videoId": self.videoId,
            "prompt": self.prompt,
            "title": self.title,
            "status": self.status,
            "progress": self.progress,
            "resolution": self.resolution,
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "durationSec": self.durationSec,
            "sizeBytes": self.sizeBytes,
            "error": self.error,
            "logs": self.logs[-50:],
            "sceneCount": len(self.scenes),
            "createdAt": self.createdAt,
            "updatedAt": self.updatedAt,
            "completedAt": self.completedAt,
        }


class JobManager:
    """Thread-safe 10-stage background job manager with per-scene live segment caching."""

    def __init__(self) -> None:
        cfg = get_config()
        self.generated_dir: Path = cfg.generated_dir.resolve()
        self.generated_dir.mkdir(parents=True, exist_ok=True)
        self.store_path: Path = cfg.jobs_store_path.resolve()
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._jobs: dict[str, ManagedJob] = {}
        self._videos: dict[str, str] = {}
        self._scene_index: dict[str, str] = {}
        self._cancel_events: dict[str, threading.Event] = {}
        self._executor = ThreadPoolExecutor(
            max_workers=cfg.max_concurrent_renders,
            thread_name_prefix="manim-api-worker",
        )
        self._load()

    def _load(self) -> None:
        if not self.store_path.exists():
            return
        try:
            raw = json.loads(self.store_path.read_text(encoding="utf-8"))
            for jid, data in (raw.get("jobs") or {}).items():
                if not SAFE_ID_RE.match(jid):
                    continue
                data.pop("sceneCount", None)
                scenes = [SceneState(**s) for s in data.pop("scenes", [])]
                job = ManagedJob(**data, scenes=scenes)
                if job.status in {
                    "queued",
                    "analyzing",
                    "planning",
                    "generating",
                    "rendering",
                    "encoding",
                    "uploading",
                }:
                    job.status = "failed"
                    job.error = "Service restarted during rendering."
                self._jobs[jid] = job
                if job.videoId:
                    self._videos[job.videoId] = jid
                for sc in scenes:
                    self._scene_index[sc.id] = jid
        except Exception as exc:
            logger.warning("Could not restore job store: %s", exc)

    def _persist_locked(self) -> None:
        payload = {
            "jobs": {
                jid: {
                    **job.to_job_dict(),
                    "scenes": [asdict(s) for s in job.scenes],
                }
                for jid, job in self._jobs.items()
            }
        }
        tmp = self.store_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.store_path)

    def _set_stage(
        self,
        job_id: str,
        status: LifecycleStatus,
        progress: int,
        message: str | None = None,
        **extra: object,
    ) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return
            job.status = status
            job.progress = progress
            job.updatedAt = _utc_now()
            if message:
                job.logs.append(f"[{status}] {message}")
            for k, v in extra.items():
                setattr(job, k, v)
            self._persist_locked()

    def video_file_for(self, video_id: str) -> Path | None:
        with self._lock:
            job_id = self._videos.get(video_id)
            if not job_id:
                job_id = video_id if video_id in self._jobs else None
        if not job_id:
            return None
        path = resolve_safe_child(self.generated_dir, f"{job_id}.mp4")
        return path if path.exists() and path.stat().st_size > 0 else None

    def scene_video_file(self, job_id: str, scene_id: str) -> Path | None:
        seg_dir = resolve_safe_child(self.generated_dir, job_id)
        path = resolve_safe_child(seg_dir, f"{scene_id}.mp4")
        return path if path.exists() and path.stat().st_size > 0 else None

    def get_job(self, job_id: str) -> dict[str, object] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.to_job_dict() if job else None

    def get_scenes(self, job_id: str) -> list[dict[str, object]] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            return [asdict(s) for s in job.scenes]

    def enqueue(self, req: GenerateRequest) -> dict[str, object]:
        job_id = req.jobId or f"job_{uuid.uuid4().hex[:16]}"
        video_id = f"vid_{job_id}"
        width, height = RESOLUTION_MAP.get(req.resolution, (854, 480))
        now = _utc_now()

        job = ManagedJob(
            jobId=job_id,
            projectId=req.projectId,
            videoId=video_id,
            prompt=req.prompt,
            title=req.prompt.splitlines()[0][:64].strip().rstrip(".# ") or "Manim Video",
            status="queued",
            progress=0,
            resolution=req.resolution,
            width=width,
            height=height,
            fps=req.fps,
            createdAt=now,
            updatedAt=now,
            logs=["[queued] Job accepted by Manim Studio service."],
        )
        ev = threading.Event()
        with self._lock:
            self._jobs[job_id] = job
            self._videos[video_id] = job_id
            self._cancel_events[job_id] = ev
            self._persist_locked()

        self._executor.submit(self._execute_job, job_id, req, ev)
        return job.to_job_dict()

    def _execute_job(
        self, job_id: str, req: GenerateRequest, cancel_event: threading.Event
    ) -> None:
        try:
            if cancel_event.is_set():
                raise RenderCancelled("Cancelled before start.")

            cfg = get_config()
            width, height = RESOLUTION_MAP.get(req.resolution, (854, 480))
            out_mp4 = resolve_safe_child(self.generated_dir, f"{job_id}.mp4")

            self._set_stage(job_id, "analyzing", 8, "Parsing prompt structure.")
            script = parse_script(req.prompt)

            if script.is_multi_scene:
                self._execute_multi_scene(job_id, script, req, width, height, out_mp4, cfg.render_timeout_sec, cancel_event)
                return

            # Single-scene prompt flow -> Universal Multi-Subject Pipeline
            uni_engine = SubjectRecognitionEngine()
            sci_validator = ScientificCorrectnessValidator()
            plan = uni_engine.recognize(req.prompt)
            if cancel_event.is_set():
                raise RenderCancelled("Cancelled during analysis.")

            validation = sci_validator.validate(plan)
            if not plan.supported or not validation.ok:
                reason = plan.unsupported_reason or "; ".join(validation.errors) or "Unsupported prompt."
                self._set_stage(job_id, "failed", 0, reason, error=reason[:500])
                return

            def on_stage(stage: str, pct: int) -> None:
                if stage == "encoding":
                    self._set_stage(job_id, "encoding", 85, "Encoding web-ready H.264 MP4.")
                elif stage == "rendering":
                    self._set_stage(job_id, "rendering", max(40, min(80, pct)), "Rendering Manim animation.")

            if plan.scene_kind != "legacy_concept":
                self._set_stage(
                    job_id,
                    "planning",
                    20,
                    f"Recognized subject='{plan.subject}' concept='{plan.concept}' ({plan.scene_kind}).",
                    title=plan.title,
                )
                sc_id = f"{job_id}_scene_1"
                st = SceneState(
                    id=sc_id,
                    jobId=job_id,
                    sceneIndex=0,
                    sceneType=plan.scene_kind,
                    title=plan.title,
                    status="generating",
                    progress=30,
                    sceneData=plan.to_dict(),
                )
                with self._lock:
                    job = self._jobs[job_id]
                    job.scenes = [st]
                    self._scene_index[sc_id] = job_id
                    job.status = "generating"
                    job.progress = 30
                    job.logs.append(f"[generating] Verified {len(plan.checks)} scientific checks; rendering {plan.subject} scene.")
                    self._persist_locked()

                render_universal_plan_to_mp4(
                    job_id,
                    plan,
                    out_mp4,
                    width=width,
                    height=height,
                    fps=req.fps,
                    timeout_sec=cfg.render_timeout_sec,
                    cancel_event=cancel_event,
                    on_stage=on_stage,
                )
                self._finalize_job(job_id, out_mp4)
                return

            # Legacy single-scene fallback (Pythagorean, shapes, bounce, walk, etc.)
            analysis = analyze_prompt(req.prompt)
            self._set_stage(
                job_id,
                "planning",
                20,
                f"Matched concept '{analysis.concept}' (object={analysis.primary_object}).",
                title=analysis.title,
            )

            sc_id = f"{job_id}_scene_1"
            st = SceneState(
                id=sc_id,
                jobId=job_id,
                sceneIndex=0,
                sceneType=analysis.concept,
                title=analysis.title,
                status="generating",
                progress=30,
                sceneData=analysis.__dict__,
            )
            with self._lock:
                job = self._jobs[job_id]
                job.scenes = [st]
                self._scene_index[sc_id] = job_id
                job.status = "generating"
                job.progress = 30
                job.logs.append(f"[generating] Preparing Manim scene for '{analysis.concept}'.")
                self._persist_locked()

            if req.sceneIR is not None and analysis.concept in {"pythagorean_theorem", "triangle_sides"}:
                render_scene_to_mp4(
                    job_id,
                    req.sceneIR,
                    out_mp4,
                    timeout_sec=cfg.render_timeout_sec,
                    cancel_event=cancel_event,
                    on_stage=on_stage,
                )
            else:
                render_concept_to_mp4(
                    job_id,
                    analysis,
                    out_mp4,
                    width=width,
                    height=height,
                    fps=req.fps,
                    timeout_sec=cfg.render_timeout_sec,
                    cancel_event=cancel_event,
                    on_stage=on_stage,
                )

            self._finalize_job(job_id, out_mp4)

        except RenderCancelled:
            self._set_stage(job_id, "cancelled", 0, "Job cancelled by user.", error="Cancelled.")
        except Exception as exc:
            logger.exception("Render failed for job %s", job_id)
            self._set_stage(job_id, "failed", 0, f"Error: {exc}", error=str(exc)[:500])
        finally:
            with self._lock:
                self._cancel_events.pop(job_id, None)

    def _execute_multi_scene(
        self,
        job_id: str,
        script,
        req: GenerateRequest,
        width: int,
        height: int,
        out_mp4: Path,
        per_scene_timeout: int,
        cancel_event: threading.Event,
    ) -> None:
        total = len(script.scenes)
        seg_dir = resolve_safe_child(self.generated_dir, job_id)
        seg_dir.mkdir(parents=True, exist_ok=True)

        self._set_stage(
            job_id,
            "planning",
            15,
            f"Detected {total} scenes in '{script.title}'.",
            title=script.title,
        )

        scene_states: list[SceneState] = []
        with self._lock:
            job = self._jobs[job_id]
            for ps in script.scenes:
                st = SceneState(
                    id=ps.scene_id,
                    jobId=job_id,
                    sceneIndex=ps.scene_index,
                    sceneType=ps.kind,
                    title=ps.title,
                    status="queued",
                    progress=0,
                    sceneData={"kind": ps.kind, "title": ps.title, "matrixCount": len(ps.matrices)},
                )
                scene_states.append(st)
                self._scene_index[f"{job_id}_{ps.scene_id}"] = job_id
            job.scenes = scene_states
            job.status = "generating"
            job.progress = 18
            self._persist_locked()

        segment_paths: list[Path] = []
        for idx, ps in enumerate(script.scenes):
            if cancel_event.is_set():
                raise RenderCancelled(f"Cancelled before {ps.scene_id}.")

            pct_start = 20 + int((idx / total) * 65)
            with self._lock:
                job = self._jobs[job_id]
                job.scenes[idx].status = "rendering"
                job.scenes[idx].progress = 20
                job.status = "rendering"
                job.progress = pct_start
                job.logs.append(f"[rendering] Scene {idx + 1}/{total}: {ps.title}")
                self._persist_locked()

            seg_path = resolve_safe_child(seg_dir, f"{ps.scene_id}.mp4")
            render_script_scene_segment(
                job_id,
                ps,
                seg_path,
                width=width,
                height=height,
                fps=req.fps,
                timeout_sec=per_scene_timeout,
                cancel_event=cancel_event,
            )
            seg_info = probe_video(seg_path)
            segment_paths.append(seg_path)

            pct_done = 20 + int(((idx + 1) / total) * 65)
            with self._lock:
                job = self._jobs[job_id]
                job.scenes[idx].status = "completed"
                job.scenes[idx].progress = 100
                job.scenes[idx].durationSec = seg_info["duration_sec"]
                job.scenes[idx].videoPath = seg_path.name
                job.scenes[idx].videoUrl = f"/api/videos/{job_id}?scene={ps.scene_id}"
                job.progress = pct_done
                job.updatedAt = _utc_now()
                self._persist_locked()

        self._set_stage(job_id, "encoding", 88, f"Stitching {len(segment_paths)} scenes into one MP4.")
        stitch_mp4_segments(segment_paths, out_mp4)
        self._finalize_job(job_id, out_mp4)

    def _finalize_job(self, job_id: str, out_mp4: Path) -> None:
        self._set_stage(job_id, "uploading", 95, "Finalizing video asset metadata.")
        info = probe_video(out_mp4)
        with self._lock:
            job = self._jobs[job_id]
            for sc in job.scenes:
                if sc.status != "completed":
                    sc.status = "completed"
                    sc.progress = 100
                    sc.durationSec = sc.durationSec or info["duration_sec"]
                    sc.videoPath = sc.videoPath or out_mp4.name
            job.status = "completed"
            job.progress = 100
            job.durationSec = info["duration_sec"]
            job.sizeBytes = info["size_bytes"]
            job.width = info["width"]
            job.height = info["height"]
            job.fps = int(round(info["fps"]))
            job.completedAt = _utc_now()
            job.updatedAt = _utc_now()
            job.logs.append(
                f"[completed] Final MP4: {info['width']}x{info['height']} @ {info['fps']}fps ({info['duration_sec']}s, {info['size_bytes']} B)."
            )
            self._persist_locked()

    def cancel(self, job_id: str) -> dict[str, object] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            ev = self._cancel_events.get(job_id)
            if ev:
                ev.set()
            if job.status in {"queued", "analyzing", "planning"}:
                job.status = "cancelled"
                job.error = "Cancelled by user."
                job.updatedAt = _utc_now()
                job.logs.append("[cancelled] Job cancelled before rendering.")
                self._persist_locked()
            return job.to_job_dict()

    def cleanup_job(self, job_id: str) -> bool:
        """Delete ephemeral MP4 and segment artifacts after durable upload to R2."""
        import shutil

        removed = False
        try:
            mp4_path = resolve_safe_child(self.generated_dir, f"{job_id}.mp4")
            if mp4_path.exists():
                mp4_path.unlink(missing_ok=True)
                removed = True
            seg_dir = resolve_safe_child(self.generated_dir, job_id)
            if seg_dir.exists() and seg_dir.is_dir():
                shutil.rmtree(seg_dir, ignore_errors=True)
                removed = True
        except Exception as exc:
            logger.warning("Failed to clean up artifacts for %s: %s", job_id, exc)
        with self._lock:
            job = self._jobs.pop(job_id, None)
            if job and job.videoId:
                self._videos.pop(job.videoId, None)
            self._cancel_events.pop(job_id, None)
            for sid, jid in list(self._scene_index.items()):
                if jid == job_id:
                    self._scene_index.pop(sid, None)
            self._persist_locked()
        return removed or job is not None

    def regenerate_scene(self, scene_id: str) -> dict[str, object] | None:
        with self._lock:
            job_id = self._scene_index.get(scene_id)
            if not job_id:
                return None
            job = self._jobs.get(job_id)
            if not job:
                return None
            req = GenerateRequest(
                prompt=job.prompt,
                projectId=job.projectId,
                jobId=job_id,
                resolution=job.resolution if job.resolution in {"480p", "720p", "1080p"} else "480p",  # type: ignore[arg-type]
                fps=max(15, min(30, job.fps)),
            )
        return self.enqueue(req)


job_manager = JobManager()
