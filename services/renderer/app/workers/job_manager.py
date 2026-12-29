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
from engine.analyzer.script_parser import parse_script
from engine.planner.universal_planner import plan_prompt_to_dsl_v2
from engine.renderer.code_runner import execute_validated_bundle, verify_mp4_playable
from engine.renderer.manim_code_gen import generate_manim_code_for_dsl, generate_scene_code_bundle
from engine.renderer.segment_stitcher import (
    render_script_scene_segment,
    stitch_mp4_segments,
)
from engine.toolchain.toolchain import probe_toolchain
from engine.validator.auto_repair import validate_and_repair_bundle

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

    def get_inspection(self, job_id: str) -> dict[str, object] | None:
        job_dir = resolve_safe_child(self.generated_dir, job_id)
        inspect_file = job_dir / "inspection.json"
        if inspect_file.is_file():
            try:
                return json.loads(inspect_file.read_text(encoding="utf-8"))
            except Exception as exc:
                logger.warning("Failed to read inspection.json for %s: %s", job_id, exc)
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            return {
                "title": job.title,
                "prompt": job.prompt,
                "sceneSpec": None,
                "completenessReport": None,
                "validationReport": None,
                "generatedCode": "",
                "sceneFiles": [],
                "selectedTools": [],
                "toolchainStatus": probe_toolchain(run_latex_test=False),
            }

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

            # Unified code-first pipeline for ALL natural-language prompts
            self._set_stage(job_id, "planning", 18, "Analyzing complete prompt, discourse order, and formulas.")
            dsl = plan_prompt_to_dsl_v2(
                req.prompt,
                theme=req.theme,
                export_profile={"width": width, "height": height, "fps": req.fps, "format": "mp4", "codec": "h264"},
            )
            if cancel_event.is_set():
                raise RenderCancelled("Cancelled during planning.")

            # Block honestly ONLY when zero visual meaning can be extracted
            if all(s.templateKind == "unsupported" for s in dsl.scenes) or (
                dsl.completeness.unsupportedParts and dsl.conceptId is None and not any(s.objects for s in dsl.scenes)
            ):
                reason = "; ".join(dsl.completeness.unsupportedParts or dsl.validation.warnings) or "Prompt could not be understood into visual animation scenes."
                self._set_stage(job_id, "failed", 0, reason, error=reason[:500])
                return

            self._set_stage(
                job_id,
                "generating",
                28,
                f"Planned {len(dsl.scenes)} scene(s) across {', '.join(dsl.domains or [dsl.subject])}. Completeness: {dsl.completeness.scorePct}%. Generating Manim Python code.",
                title=dsl.title,
            )
            bundle = generate_scene_code_bundle(dsl)
            bundle, code_report = validate_and_repair_bundle(bundle, dsl)
            dsl.codeValidation = code_report
            combined_code = generate_manim_code_for_dsl(dsl)

            job_dir = resolve_safe_child(self.generated_dir, job_id)
            job_dir.mkdir(parents=True, exist_ok=True)
            cache_dir = resolve_safe_child(self.generated_dir, "scene_cache")

            if not code_report.ok:
                err_msg = "Code validation failed: " + "; ".join(code_report.errors[:4])
                # Save inspection artifacts even on validation failure so users can debug honestly
                from engine.renderer.code_runner import save_inspection_artifacts

                save_inspection_artifacts(job_dir, dsl, bundle, combined_code)
                self._set_stage(job_id, "failed", 0, err_msg, error=err_msg[:500])
                return

            scene_states: list[SceneState] = []
            with self._lock:
                job = self._jobs[job_id]
                for idx, sc in enumerate(dsl.scenes):
                    st = SceneState(
                        id=sc.id,
                        jobId=job_id,
                        sceneIndex=idx,
                        sceneType=sc.templateKind,
                        title=sc.title,
                        status="queued",
                        progress=0,
                        sceneData={"domain": sc.domain, "purpose": sc.purpose, "tools": sc.requiredTools},
                    )
                    scene_states.append(st)
                    self._scene_index[f"{job_id}_{sc.id}"] = job_id
                job.scenes = scene_states
                job.status = "rendering"
                job.progress = 34
                job.logs.append(f"[generating] Validation PASSED ({len(code_report.checks)} checks, {code_report.repairAttempts} repair passes). Executing exact Python scene files.")
                self._persist_locked()

            def _on_prog(idx: int, total: int, sid: str, st_name: str, seg_path: Path | None, dur: float | None) -> None:
                with self._lock:
                    job = self._jobs.get(job_id)
                    if not job or idx >= len(job.scenes):
                        return
                    if st_name == "rendering":
                        job.scenes[idx].status = "rendering"
                        job.scenes[idx].progress = 30
                        job.progress = 35 + int((idx / max(1, total)) * 48)
                        job.logs.append(f"[rendering] Scene {idx + 1}/{total}: {job.scenes[idx].title}")
                    elif st_name == "completed":
                        job.scenes[idx].status = "completed"
                        job.scenes[idx].progress = 100
                        job.scenes[idx].durationSec = dur
                        job.scenes[idx].videoPath = seg_path.name if seg_path else None
                        job.scenes[idx].videoUrl = f"/api/videos/{job_id}?scene={sid}"
                        job.progress = 35 + int(((idx + 1) / max(1, total)) * 48)
                    job.updatedAt = _utc_now()
                    self._persist_locked()

            execute_validated_bundle(
                job_id,
                dsl,
                bundle,
                combined_code,
                out_mp4,
                cache_dir=cache_dir,
                job_dir=job_dir,
                width=width,
                height=height,
                fps=req.fps,
                timeout_sec=max(120, cfg.render_timeout_sec),
                cancel_event=cancel_event,
                on_scene_progress=_on_prog,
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
        self._set_stage(job_id, "uploading", 95, "Verifying final MP4 playability with ffprobe.")
        info = verify_mp4_playable(out_mp4)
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
