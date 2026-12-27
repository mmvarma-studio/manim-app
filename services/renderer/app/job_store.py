"""File-backed JSON job store + bounded subprocess worker pool."""

from __future__ import annotations

import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from .encoder import probe_video
from .runner import RenderCancelled, render_scene_to_mp4
from .scene_ir import SAFE_ID_RE, SceneIR
from .storage import LocalVideoStorage

RENDERER_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STORE_PATH = RENDERER_ROOT / "storage" / "jobs.json"

JobStatus = Literal[
    "queued",
    "parsing",
    "planning",
    "rendering",
    "encoding",
    "completed",
    "failed",
    "cancelled",
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class JobRecord:
    jobId: str
    status: JobStatus
    progress: int
    title: str
    prompt: str
    category: str
    preset: str
    width: int
    height: int
    fps: int
    createdAt: str
    updatedAt: str
    startedAt: str | None = None
    completedAt: str | None = None
    durationSec: float | None = None
    sizeBytes: int | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class JobStore:
    """Thread-safe persistent job store with bounded Manim render workers."""

    def __init__(
        self,
        storage: LocalVideoStorage,
        store_path: Path = DEFAULT_STORE_PATH,
        max_concurrent_renders: int | None = None,
    ) -> None:
        self.storage = storage
        self.store_path = store_path.resolve()
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self.max_workers = max_concurrent_renders or max(
            1, int(os.environ.get("MAX_CONCURRENT_RENDERS", "2"))
        )
        self._lock = threading.Lock()
        self._jobs: dict[str, JobRecord] = {}
        self._cancel_events: dict[str, threading.Event] = {}
        self._executor = ThreadPoolExecutor(
            max_workers=self.max_workers,
            thread_name_prefix="manim-render",
        )
        self._load()

    def _load(self) -> None:
        if not self.store_path.exists():
            return
        try:
            raw = json.loads(self.store_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for job_id, payload in raw.items():
                    if isinstance(payload, dict) and SAFE_ID_RE.match(job_id):
                        rec = JobRecord(**payload)
                        # Jobs interrupted by a previous restart are marked failed cleanly
                        if rec.status in {"queued", "parsing", "planning", "rendering", "encoding"}:
                            rec.status = "failed"
                            rec.error = "Renderer restarted while job was in progress."
                            rec.updatedAt = _utc_now()
                        self._jobs[job_id] = rec
        except Exception:
            self._jobs = {}

    def _persist_locked(self) -> None:
        tmp = self.store_path.with_suffix(".tmp")
        data = {jid: rec.to_dict() for jid, rec in self._jobs.items()}
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.store_path)

    def stats(self) -> dict[str, int]:
        with self._lock:
            active = sum(
                1 for j in self._jobs.values() if j.status in {"rendering", "encoding"}
            )
            queued = sum(1 for j in self._jobs.values() if j.status == "queued")
            return {
                "activeRenders": active,
                "queuedRenders": queued,
                "maxConcurrentRenders": self.max_workers,
                "totalJobs": len(self._jobs),
            }

    def get(self, job_id: str) -> JobRecord | None:
        with self._lock:
            rec = self._jobs.get(job_id)
            return JobRecord(**rec.to_dict()) if rec else None  # type: ignore[arg-type]

    def submit(self, job_id: str, scene_ir: SceneIR) -> JobRecord:
        if not SAFE_ID_RE.match(job_id):
            raise ValueError(f"Invalid job ID: {job_id!r}")

        now = _utc_now()
        rec = JobRecord(
            jobId=job_id,
            status="queued",
            progress=5,
            title=scene_ir.title,
            prompt=scene_ir.prompt,
            category=scene_ir.category,
            preset=scene_ir.settings.preset,
            width=scene_ir.settings.width,
            height=scene_ir.settings.height,
            fps=scene_ir.settings.fps,
            createdAt=now,
            updatedAt=now,
        )
        cancel_event = threading.Event()
        with self._lock:
            self._jobs[job_id] = rec
            self._cancel_events[job_id] = cancel_event
            self._persist_locked()

        self._executor.submit(self._run_job, job_id, scene_ir, cancel_event)
        return JobRecord(**rec.to_dict())  # type: ignore[arg-type]

    def _update(self, job_id: str, **fields: object) -> None:
        with self._lock:
            rec = self._jobs.get(job_id)
            if not rec:
                return
            for key, val in fields.items():
                setattr(rec, key, val)
            rec.updatedAt = _utc_now()
            self._persist_locked()

    def _run_job(self, job_id: str, scene_ir: SceneIR, cancel_event: threading.Event) -> None:
        if cancel_event.is_set():
            self._update(job_id, status="cancelled", progress=0, error="Cancelled before start.")
            return

        self._update(job_id, status="rendering", progress=15, startedAt=_utc_now())
        out_mp4 = self.storage.target_path(job_id)

        def on_stage(stage: str, pct: int) -> None:
            if stage in {"rendering", "encoding", "completed"}:
                self._update(job_id, status=stage, progress=pct)

        try:
            timeout_sec = int(os.environ.get("RENDER_TIMEOUT_SEC", "120"))
            render_scene_to_mp4(
                job_id,
                scene_ir,
                out_mp4,
                timeout_sec=timeout_sec,
                cancel_event=cancel_event,
                on_stage=on_stage,
            )
            info = probe_video(out_mp4)
            self._update(
                job_id,
                status="completed",
                progress=100,
                completedAt=_utc_now(),
                durationSec=info["duration_sec"],
                sizeBytes=info["size_bytes"],
                width=info["width"],
                height=info["height"],
                fps=int(round(info["fps"])),
                error=None,
            )
        except RenderCancelled:
            self.storage.delete(job_id)
            self._update(job_id, status="cancelled", error="Job cancelled by user.")
        except Exception as exc:
            self.storage.delete(job_id)
            self._update(job_id, status="failed", error=str(exc)[:500])
        finally:
            with self._lock:
                self._cancel_events.pop(job_id, None)

    def cancel(self, job_id: str) -> JobRecord | None:
        with self._lock:
            rec = self._jobs.get(job_id)
            if not rec:
                return None
            ev = self._cancel_events.get(job_id)
            if ev:
                ev.set()
            if rec.status == "queued":
                rec.status = "cancelled"
                rec.error = "Job cancelled by user."
                rec.updatedAt = _utc_now()
                self._persist_locked()
            return JobRecord(**rec.to_dict())  # type: ignore[arg-type]

    def delete(self, job_id: str) -> bool:
        self.cancel(job_id)
        self.storage.delete(job_id)
        with self._lock:
            existed = self._jobs.pop(job_id, None) is not None
            if existed:
                self._persist_locked()
            return existed
