"""Unified Scene DSL v2.0 renderer executing validated generated Manim Python code.

Shares the exact same `manim_code_gen` -> `validate_and_repair_bundle` -> `code_runner`
pipeline used by `/studio`, while preserving optional offline TTS / SFX / BGM / subtitle
muxing via FFmpeg `composer.compose_final_video` for `/workspace`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from engine.ir.dsl_v2 import SceneDslV2
from engine.renderer.code_runner import execute_validated_bundle
from engine.renderer.composer import compose_final_video
from engine.renderer.manim_code_gen import generate_manim_code_for_dsl, generate_scene_code_bundle
from engine.validator.auto_repair import validate_and_repair_bundle


def render_dsl_v2_to_video(
    dsl: SceneDslV2,
    out_video: Path,
    cache_dir: Path,
    work_dir: Path,
    *,
    narration_wavs: list[tuple[float, Path]] | None = None,
) -> dict[str, Any]:
    """Generate, validate/repair, render exact Python scene files, and compose final video."""
    prof = dsl.exportProfile
    cache_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    bundle = generate_scene_code_bundle(dsl)
    bundle, code_report = validate_and_repair_bundle(bundle, dsl)
    dsl.codeValidation = code_report
    if not code_report.ok:
        raise RuntimeError(
            "Generated Manim code failed validation: " + "; ".join(code_report.errors[:5])
        )

    combined_code = generate_manim_code_for_dsl(dsl)
    raw_stitched = work_dir / "raw_stitched.mp4"
    run_res = execute_validated_bundle(
        out_video.stem,
        dsl,
        bundle,
        combined_code,
        raw_stitched,
        cache_dir=cache_dir,
        job_dir=work_dir / "code_job",
        width=prof.width,
        height=prof.height,
        fps=prof.fps,
    )

    seg_paths = [Path(p) for p in run_res["segments"]]
    composed = compose_final_video(
        seg_paths,
        dsl,
        out_video,
        work_dir,
        profile=prof,
        narration_wavs=narration_wavs,
        bgm_asset_id="gentle_story" if dsl.style == "storytelling" else "ambient_study",
    )
    return {
        **composed,
        "scenesRendered": len(seg_paths),
        "sceneErrors": [],
        "engineReports": [
            {"sceneId": s["sceneId"], "engine": "manim_code_gen", "cached": False}
            for s in bundle
        ],
        "codeValidation": code_report.model_dump(mode="json"),
        "completeness": dsl.completeness.model_dump(mode="json"),
    }
