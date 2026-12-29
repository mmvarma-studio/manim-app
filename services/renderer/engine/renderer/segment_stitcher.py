"""Isolated per-scene Manim segment renderer and FFmpeg concat stitcher."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import asdict
from pathlib import Path

from app.encoder import EncodingError, encode_mp4
from app.runner import WORK_BASE_DIR, RenderCancelled, RenderError, _terminate_process_tree
from engine.analyzer.script_parser import ParsedScene

STATIC_SEGMENT_RUNNER = '''"""Trusted static wrapper for rendering one ParsedScene segment."""
from pathlib import Path
import json
import sys

RENDERER_ROOT = Path(__file__).resolve().parents[2]
if str(RENDERER_ROOT) not in sys.path:
    sys.path.insert(0, str(RENDERER_ROOT))

from manim import Scene
from engine.analyzer.script_parser import DataPoint, ParsedMatrix, ParsedScene
from engine.generator.matrix_scenes import play_parsed_scene


class SegmentScene(Scene):
    def construct(self) -> None:
        raw = json.loads(Path(__file__).with_name("scene.json").read_text(encoding="utf-8"))
        matrices = [ParsedMatrix(**m) for m in raw.pop("matrices", [])]
        data_points = [DataPoint(**d) for d in raw.pop("data_points", [])]
        ps = ParsedScene(**raw, matrices=matrices, data_points=data_points)
        play_parsed_scene(self, ps)
'''


def render_script_scene_segment(
    job_id: str,
    scene: ParsedScene,
    output_mp4: Path,
    *,
    width: int = 854,
    height: int = 480,
    fps: int = 15,
    timeout_sec: int = 120,
    cancel_event: threading.Event | None = None,
) -> Path:
    """Render a single ParsedScene into its own cached web-ready MP4 segment."""
    work_dir = (WORK_BASE_DIR / f"{job_id}_{scene.scene_id}").resolve()
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    media_dir = work_dir / "media"

    try:
        (work_dir / "scene.json").write_text(
            json.dumps(asdict(scene), indent=2) + "\n", encoding="utf-8"
        )
        script_path = work_dir / "segment_scene.py"
        script_path.write_text(STATIC_SEGMENT_RUNNER, encoding="utf-8")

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
            "raw_segment.mp4",
            str(script_path),
            "SegmentScene",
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
                    raise RenderCancelled(f"Job {job_id} cancelled on {scene.scene_id}.")
                if time.monotonic() - start > timeout_sec:
                    _terminate_process_tree(proc)
                    raise RenderError(f"Scene {scene.scene_id} timed out after {timeout_sec}s.")
                time.sleep(0.25)

        if proc.returncode != 0:
            tail = log_path.read_text(encoding="utf-8", errors="replace")[-1200:] if log_path.exists() else ""
            raise RenderError(f"Manim failed on {scene.scene_id} (exit {proc.returncode}): {tail}")

        candidates = list(media_dir.rglob("raw_segment.mp4")) or list(media_dir.rglob("*.mp4"))
        if not candidates:
            raise RenderError(f"Manim produced no MP4 for {scene.scene_id}.")

        raw_mp4 = max(candidates, key=lambda p: p.stat().st_size)
        pad_bg = (
            "#F8FAFC"
            if scene.kind.startswith(("obj_", "alg_", "generic_", "phys_", "chem_", "bio_", "cs_", "geo_"))
            else "#0F172A"
        )
        encode_mp4(raw_mp4, output_mp4, width=width, height=height, fps=fps, background_hex=pad_bg)
        return output_mp4
    finally:
        if work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)


def stitch_mp4_segments(segment_paths: list[Path], output_mp4: Path, timeout_sec: int = 180) -> Path:
    """Concatenate ordered H.264 MP4 segments seamlessly into ONE continuous MP4."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise EncodingError("ffmpeg is not installed or not on PATH.")
    if not segment_paths:
        raise EncodingError("No segments provided to stitch.")

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    concat_file = output_mp4.parent / f".concat_{output_mp4.stem}.txt"
    try:
        lines = []
        for p in segment_paths:
            escaped = p.resolve().as_posix().replace("'", "'\\''")
            lines.append(f"file '{escaped}'")
        concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        cmd = [
            ffmpeg,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-an",
            str(output_mp4),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, check=False)
        if proc.returncode != 0 or not output_mp4.exists() or output_mp4.stat().st_size == 0:
            raise EncodingError(f"FFmpeg stitch failed (exit {proc.returncode}): {proc.stderr[-800:]}")
        return output_mp4
    finally:
        concat_file.unlink(missing_ok=True)
