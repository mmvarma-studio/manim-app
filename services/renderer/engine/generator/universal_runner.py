"""Safe isolated subprocess runner for bright 2D UniversalPlan animations."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

from app.encoder import encode_mp4
from app.runner import WORK_BASE_DIR, RenderCancelled, RenderError, _terminate_process_tree
from engine.subjects.models import UniversalPlan

STATIC_UNIVERSAL_RUNNER = '''"""Trusted static wrapper for rendering one validated UniversalPlan."""
from pathlib import Path
import json
import sys

RENDERER_ROOT = Path(__file__).resolve().parents[2]
if str(RENDERER_ROOT) not in sys.path:
    sys.path.insert(0, str(RENDERER_ROOT))

from manim import Scene
from engine.subjects.models import ScientificFactCheck, UniversalPlan
from engine.generator.multi_subject_scenes import play_universal_plan


class UniversalScene(Scene):
    def construct(self) -> None:
        raw = json.loads(Path(__file__).with_name("plan.json").read_text(encoding="utf-8"))
        checks = [ScientificFactCheck(**c) for c in raw.pop("checks", [])]
        plan = UniversalPlan(**raw, checks=checks)
        ok = play_universal_plan(self, plan)
        if not ok:
            raise RuntimeError(f"No universal handler for scene_kind={plan.scene_kind}")
'''


def render_universal_plan_to_mp4(
    job_id: str,
    plan: UniversalPlan,
    output_mp4: Path,
    *,
    width: int = 854,
    height: int = 480,
    fps: int = 15,
    timeout_sec: int = 180,
    cancel_event: threading.Event | None = None,
    on_stage: Callable[[str, int], None] | None = None,
) -> Path:
    """Render a validated UniversalPlan into a web-ready light-theme H.264 MP4."""
    work_dir = (WORK_BASE_DIR / f"uni_{job_id}").resolve()
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    media_dir = work_dir / "media"

    try:
        (work_dir / "plan.json").write_text(
            json.dumps(plan.to_dict(), indent=2) + "\n", encoding="utf-8"
        )
        script_path = work_dir / "universal_scene.py"
        script_path.write_text(STATIC_UNIVERSAL_RUNNER, encoding="utf-8")

        if on_stage:
            on_stage("rendering", 42)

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
            "raw_universal.mp4",
            str(script_path),
            "UniversalScene",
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
                    raise RenderCancelled(f"Job {job_id} cancelled.")
                if time.monotonic() - start > timeout_sec:
                    _terminate_process_tree(proc)
                    raise RenderError(f"Universal render timed out after {timeout_sec}s.")
                time.sleep(0.25)

        if proc.returncode != 0:
            tail = log_path.read_text(encoding="utf-8", errors="replace")[-1200:] if log_path.exists() else ""
            raise RenderError(f"Manim universal render failed (exit {proc.returncode}): {tail}")

        candidates = list(media_dir.rglob("raw_universal.mp4")) or list(media_dir.rglob("*.mp4"))
        if not candidates:
            raise RenderError("Manim produced no MP4 for universal scene.")

        if on_stage:
            on_stage("encoding", 85)

        raw_mp4 = max(candidates, key=lambda p: p.stat().st_size)
        encode_mp4(raw_mp4, output_mp4, width=width, height=height, fps=fps, background_hex="#F8FAFC")
        return output_mp4
    finally:
        if work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)
