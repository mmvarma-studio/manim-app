"""Executes the EXACT validated Manim Python files in isolated subprocesses.

Saves per-scene Python modules, full_project.py, and inspection.json inside
`generated/{job_id}/`, uses content-hash segment caching keyed directly on the
Python source + resolution + FPS + theme, stitches segments via FFmpeg, and
verifies final MP4 playability using ffprobe.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.encoder import encode_mp4, probe_video
from app.runner import WORK_BASE_DIR, RenderCancelled, RenderError, _terminate_process_tree
from engine.ir.dsl_v2 import SceneDslV2
from engine.renderer.segment_stitcher import stitch_mp4_segments
from engine.toolchain.toolchain import find_latex_binary, probe_toolchain
from engine.validator.auto_repair import downgrade_latex_calls_in_source

RENDERER_ROOT = Path(__file__).resolve().parents[2]
RUNTIME_KIT_VERSION = "rk_v2"


def _segment_hash(source: str, width: int, height: int, fps: int, theme: str) -> str:
    h = hashlib.sha256()
    h.update(f"{RUNTIME_KIT_VERSION}|{width}x{height}@{fps}|{theme}|".encode("utf-8"))
    h.update(source.encode("utf-8"))
    return h.hexdigest()[:16]


def _build_env() -> dict[str, str]:
    env = {
        **os.environ,
        "PYTHONUNBUFFERED": "1",
        "NO_COLOR": "1",
        "RICH_FORCE_TERMINAL": "0",
    }
    existing_pp = env.get("PYTHONPATH", "")
    root_str = str(RENDERER_ROOT)
    env["PYTHONPATH"] = f"{root_str}{os.pathsep}{existing_pp}" if existing_pp else root_str
    # Ensure MiKTeX bin directory is reachable by Manim MathTex subprocesses
    latex_bin = find_latex_binary("latex")
    if latex_bin:
        tex_dir = str(Path(latex_bin).parent)
        if tex_dir not in env.get("PATH", ""):
            env["PATH"] = tex_dir + os.pathsep + env.get("PATH", "")
    return env


def verify_mp4_playable(mp4_path: Path) -> dict[str, Any]:
    """Run ffprobe + non-zero stream checks so fake/corrupt MP4s can never pass."""
    if not mp4_path.is_file() or mp4_path.stat().st_size < 1024:
        raise RenderError(f"Output video missing or too small: {mp4_path}")
    info = probe_video(mp4_path)
    if float(info.get("duration_sec", 0.0)) <= 0.2:
        raise RenderError(f"Output video has invalid duration: {info.get('duration_sec')}s")
    if int(info.get("width", 0)) < 160 or int(info.get("height", 0)) < 120:
        raise RenderError(f"Output video has invalid resolution: {info.get('width')}x{info.get('height')}")
    return info


def save_inspection_artifacts(
    job_dir: Path,
    dsl: SceneDslV2,
    bundle: list[dict[str, str]],
    combined_code: str,
) -> Path:
    """Persist exact generated .py files + complete inspection JSON for UI tabs."""
    job_dir.mkdir(parents=True, exist_ok=True)
    scenes_dir = job_dir / "scenes"
    scenes_dir.mkdir(parents=True, exist_ok=True)
    for item in bundle:
        (scenes_dir / item["filename"]).write_text(item["source"], encoding="utf-8")
    (job_dir / "full_project.py").write_text(combined_code, encoding="utf-8")

    tc = probe_toolchain(run_latex_test=False)
    payload = {
        "title": dsl.title,
        "prompt": dsl.prompt,
        "theme": dsl.theme,
        "domains": dsl.domains,
        "conceptId": dsl.conceptId,
        "selectedTools": dsl.selectedTools,
        "sceneSpec": dsl.model_dump(mode="json"),
        "completenessReport": dsl.completeness.model_dump(mode="json"),
        "validationReport": dsl.codeValidation.model_dump(mode="json"),
        "scientificValidation": dsl.validation.model_dump(mode="json"),
        "generatedCode": combined_code,
        "sceneFiles": [
            {"sceneId": b["sceneId"], "className": b["className"], "filename": b["filename"], "source": b["source"]}
            for b in bundle
        ],
        "toolchainStatus": tc,
    }
    inspect_path = job_dir / "inspection.json"
    inspect_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return inspect_path


def _run_manim_file(
    py_path: Path,
    class_name: str,
    out_mp4: Path,
    *,
    width: int,
    height: int,
    fps: int,
    bg_hex: str,
    timeout_sec: int,
    cancel_event: threading.Event | None,
) -> tuple[bool, str]:
    work_dir = (WORK_BASE_DIR / f"code_{out_mp4.stem}").resolve()
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    media_dir = work_dir / "media"
    log_path = work_dir / "render.log"

    try:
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
            str(py_path),
            class_name,
        ]
        with log_path.open("w", encoding="utf-8", errors="replace") as lf:
            popen_kwargs: dict[str, object] = {
                "cwd": str(work_dir),
                "stdout": lf,
                "stderr": subprocess.STDOUT,
                "env": _build_env(),
            }
            if os.name != "nt":
                popen_kwargs["start_new_session"] = True
            proc = subprocess.Popen(cmd, **popen_kwargs)  # type: ignore[arg-type]
            start = time.monotonic()
            while proc.poll() is None:
                if cancel_event and cancel_event.is_set():
                    _terminate_process_tree(proc)
                    raise RenderCancelled("Render cancelled by user.")
                if time.monotonic() - start > timeout_sec:
                    _terminate_process_tree(proc)
                    return False, f"Timed out after {timeout_sec}s."
                time.sleep(0.25)

        log_tail = log_path.read_text(encoding="utf-8", errors="replace")[-1400:] if log_path.exists() else ""
        if proc.returncode != 0:
            return False, log_tail or f"Manim exited with code {proc.returncode}."

        candidates = list(media_dir.rglob("raw_scene.mp4")) or list(media_dir.rglob("*.mp4"))
        if not candidates:
            return False, "Manim exited 0 but produced no MP4 file."
        raw_mp4 = max(candidates, key=lambda p: p.stat().st_size)
        encode_mp4(raw_mp4, out_mp4, width=width, height=height, fps=fps, background_hex=bg_hex)
        return True, ""
    finally:
        if work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)


def execute_validated_bundle(
    job_id: str,
    dsl: SceneDslV2,
    bundle: list[dict[str, str]],
    combined_code: str,
    output_mp4: Path,
    *,
    cache_dir: Path,
    job_dir: Path,
    width: int = 854,
    height: int = 480,
    fps: int = 15,
    timeout_sec: int = 150,
    cancel_event: threading.Event | None = None,
    on_scene_progress: Callable[[int, int, str, str, Path | None, float | None], None] | None = None,
) -> dict[str, Any]:
    """Render every validated scene Python file, copy per-scene segments, stitch & ffprobe verify."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    job_dir.mkdir(parents=True, exist_ok=True)
    save_inspection_artifacts(job_dir, dsl, bundle, combined_code)
    bg_hex = "#0F172A" if dsl.theme == "dark_3b1b" else "#F8FAFC"

    segment_paths: list[Path] = []
    total = len(bundle)
    runtime_repairs: list[dict[str, Any]] = []

    for idx, item in enumerate(bundle):
        if cancel_event and cancel_event.is_set():
            raise RenderCancelled(f"Cancelled before scene {item['sceneId']}.")

        sid = item["sceneId"]
        cls = item["className"]
        src = item["source"]
        seg_hash = _segment_hash(src, width, height, fps, dsl.theme)
        cached_seg = cache_dir / f"{sid}_{seg_hash}.mp4"
        job_seg = job_dir / f"{sid}.mp4"

        if on_scene_progress:
            on_scene_progress(idx, total, sid, "rendering", None, None)

        if cached_seg.is_file() and cached_seg.stat().st_size > 1024:
            shutil.copy2(cached_seg, job_seg)
        else:
            py_file = job_dir / "scenes" / item["filename"]
            py_file.write_text(src, encoding="utf-8")
            ok, err = _run_manim_file(
                py_file,
                cls,
                cached_seg,
                width=width,
                height=height,
                fps=fps,
                bg_hex=bg_hex,
                timeout_sec=timeout_sec,
                cancel_event=cancel_event,
            )
            # Runtime self-repair ONLY for LaTeX/MiKTeX compile failure -> Unicode fallback
            if not ok and any(tok in err.lower() for tok in ("latex", "dvisvgm", "tex", "miktex", "access is denied", "mathtex")):
                patched, repair_entry = downgrade_latex_calls_in_source(src, sid, 1)
                if repair_entry is not None:
                    item["source"] = patched
                    py_file.write_text(patched, encoding="utf-8")
                    dsl.codeValidation.repairs.append(repair_entry)
                    dsl.codeValidation.repairAttempts += 1
                    runtime_repairs.append(repair_entry.model_dump(mode="json"))
                    ok, err = _run_manim_file(
                        py_file,
                        cls,
                        cached_seg,
                        width=width,
                        height=height,
                        fps=fps,
                        bg_hex=bg_hex,
                        timeout_sec=timeout_sec,
                        cancel_event=cancel_event,
                    )
            if not ok:
                raise RenderError(f"Scene '{sid}' failed to render: {err[-600:]}")
            shutil.copy2(cached_seg, job_seg)

        seg_info = verify_mp4_playable(job_seg)
        segment_paths.append(job_seg)
        if on_scene_progress:
            on_scene_progress(idx, total, sid, "completed", job_seg, float(seg_info["duration_sec"]))

    if runtime_repairs:
        save_inspection_artifacts(job_dir, dsl, bundle, combined_code)

    stitch_mp4_segments(segment_paths, output_mp4, timeout_sec=180)
    final_info = verify_mp4_playable(output_mp4)
    return {
        "videoPath": str(output_mp4),
        "segments": [str(p) for p in segment_paths],
        "finalInfo": final_info,
        "runtimeRepairs": runtime_repairs,
    }
