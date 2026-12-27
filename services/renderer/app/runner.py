"""Isolated subprocess runner for Manim rendering + FFmpeg encoding."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable

from .compiler import compile_scene_workspace
from .encoder import encode_mp4
from .scene_ir import SAFE_ID_RE, SceneIR

RENDERER_ROOT = Path(__file__).resolve().parents[1]
WORK_BASE_DIR = RENDERER_ROOT / "work"


class RenderError(RuntimeError):
    """Raised when rendering fails or times out."""


class RenderCancelled(RuntimeError):
    """Raised when a render job is cancelled."""


def _terminate_process_tree(proc: subprocess.Popen[str]) -> None:
    if proc.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                capture_output=True,
                check=False,
            )
        else:
            os.killpg(os.getpgid(proc.pid), 9)
    except Exception:
        proc.kill()


def render_scene_to_mp4(
    job_id: str,
    scene_ir: SceneIR,
    output_mp4: Path,
    *,
    timeout_sec: int = 120,
    cancel_event: threading.Event | None = None,
    on_stage: Callable[[str, int], None] | None = None,
    keep_work_dir: bool = False,
) -> Path:
    """Compile validated SceneIR, render in an isolated Manim subprocess, and encode MP4."""
    if not SAFE_ID_RE.match(job_id):
        raise RenderError(f"Invalid job id: {job_id!r}")

    work_dir = (WORK_BASE_DIR / job_id).resolve()
    if not work_dir.is_relative_to(WORK_BASE_DIR.resolve()):
        raise RenderError("Unsafe workspace path detected.")

    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    media_dir = work_dir / "media"

    try:
        if on_stage:
            on_stage("rendering", 15)

        scene_path, _ir_path = compile_scene_workspace(scene_ir, work_dir)
        width = scene_ir.settings.width
        height = scene_ir.settings.height
        fps = scene_ir.settings.fps

        cmd = [
            sys.executable,
            "-m",
            "manim",
            "render",
            "--disable_caching",
            "--format=mp4",
            "--resolution",
            f"{width},{height}",
            "--fps",
            str(fps),
            "--media_dir",
            str(media_dir),
            "-o",
            "raw_scene.mp4",
            str(scene_path),
            "GeneratedScene",
        ]

        log_path = work_dir / "render.log"
        with log_path.open("w", encoding="utf-8", errors="replace") as log_file:
            popen_kwargs: dict[str, object] = {
                "cwd": str(work_dir),
                "stdout": log_file,
                "stderr": subprocess.STDOUT,
                "env": {
                    **os.environ,
                    "PYTHONUNBUFFERED": "1",
                    "NO_COLOR": "1",
                    "RICH_FORCE_TERMINAL": "0",
                },
            }
            if os.name != "nt":
                popen_kwargs["start_new_session"] = True

            proc = subprocess.Popen(cmd, **popen_kwargs)  # type: ignore[arg-type]
            start = time.monotonic()

            while proc.poll() is None:
                if cancel_event and cancel_event.is_set():
                    _terminate_process_tree(proc)
                    raise RenderCancelled(f"Job {job_id} was cancelled.")
                if time.monotonic() - start > timeout_sec:
                    _terminate_process_tree(proc)
                    raise RenderError(f"Render timed out after {timeout_sec}s.")
                time.sleep(0.25)

        if proc.returncode != 0:
            tail = ""
            if log_path.exists():
                tail = log_path.read_text(encoding="utf-8", errors="replace")[-1200:]
            raise RenderError(f"Manim failed (exit {proc.returncode}): {tail}")

        candidates = list(media_dir.rglob("raw_scene.mp4"))
        if not candidates:
            candidates = list(media_dir.rglob("*.mp4"))
        if not candidates:
            raise RenderError("Manim finished without producing an MP4 file.")

        raw_mp4 = max(candidates, key=lambda p: p.stat().st_size)

        if on_stage:
            on_stage("encoding", 80)

        encode_mp4(
            raw_mp4,
            output_mp4,
            width=width,
            height=height,
            fps=fps,
            background_hex=scene_ir.backgroundColor,
        )

        if on_stage:
            on_stage("completed", 100)

        return output_mp4
    finally:
        if not keep_work_dir and work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)
