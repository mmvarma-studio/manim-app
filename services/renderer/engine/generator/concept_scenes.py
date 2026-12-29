"""Dynamic trusted Manim concept scene renderer (zero AI, zero arbitrary Python exec).

Unified bright illustrated 2D style using drawn environment backdrops, upgraded
ObjectRegistry builders, slim headers, and 1-line micro-captions.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np

from app.encoder import encode_mp4
from app.runner import WORK_BASE_DIR, RenderCancelled, RenderError, _terminate_process_tree
from engine.actions.choreography import (
    add_object_tag,
    animate_appear_with_shadow,
    animate_combine,
    animate_count_and_group,
    animate_drive,
    animate_fall_and_bounce,
    animate_idle_float,
    animate_rain_and_evaporate,
    animate_sparkle_burst,
    make_soft_card,
)
from engine.analyzer.pipeline import AnalysisResult
from engine.analyzer.script_parser import ParsedScene
from engine.generator.storyboard_fallback import (
    C_BLUE,
    C_GREEN,
    C_ORANGE,
    C_SKY,
    INK,
    play_storyboard_fallback,
    scene_header,
    show_caption,
)
from engine.object_registry.registry import default_registry
from engine.objects.library import (
    make_apple,
    make_ball,
    make_banana,
    make_car,
    make_cloud,
    make_house,
    make_human,
    make_orange,
    make_sun,
)
from engine.visual_mapping.environment_renderer import draw_environment

STATIC_CONCEPT_RUNNER = '''"""Trusted static Manim concept scene wrapper. Never executes user code."""
from pathlib import Path
import json
import sys

RENDERER_ROOT = Path(__file__).resolve().parents[2]
if str(RENDERER_ROOT) not in sys.path:
    sys.path.insert(0, str(RENDERER_ROOT))

from manim import Scene
from engine.analyzer.pipeline import AnalysisResult
from engine.generator.concept_scenes import play_concept_scene


class ConceptScene(Scene):
    def construct(self) -> None:
        data = json.loads(Path(__file__).with_name("analysis.json").read_text(encoding="utf-8"))
        result = AnalysisResult(**data)
        play_concept_scene(self, result)
'''


def _build_countable_object(name: str, scale: float = 0.9) -> Any:
    if default_registry.find_exact(name):
        return default_registry.build(name, scale=scale)
    if default_registry.find_exact("apple"):
        return default_registry.build("apple", scale=scale)
    return make_apple(scale=scale)


def _play_addition(scene: Any, res: AnalysisResult) -> None:
    from manim import FadeIn, Text, VGroup, Write

    draw_environment(scene, "clean_math")
    scene_header(scene, "ADDITION", "Adding Groups", accent=C_BLUE)

    a, b = (res.quantities + [2, 2])[:2]
    total = a + b
    obj_name = res.primary_object if res.primary_object in {"apple", "banana", "orange", "ball"} else "apple"

    group_a = VGroup(*[_build_countable_object(obj_name, 0.95) for _ in range(a)]).arrange(np.array([1, 0, 0]), buff=0.30).move_to(np.array([-2.5, 0.45, 0]))
    group_b = VGroup(*[_build_countable_object(obj_name, 0.95) for _ in range(b)]).arrange(np.array([1, 0, 0]), buff=0.30).move_to(np.array([2.5, 0.45, 0]))
    plus_sign = Text("+", font_size=48, color=C_ORANGE, weight="BOLD").move_to(np.array([0, 0.45, 0]))
    scene.play(FadeIn(group_a, lag_ratio=0.12), FadeIn(plus_sign), FadeIn(group_b, lag_ratio=0.12), run_time=0.9)
    scene.play(plus_sign.animate.set_opacity(0), run_time=0.3)

    animate_combine(scene, group_a, group_b, center=(0.0, 0.55))
    animate_count_and_group(scene, list(group_a) + list(group_b), color=C_BLUE)

    eq = Text(f"{a} + {b} = {total}", font_size=48, color=C_GREEN, weight="BOLD")
    eq_card = make_soft_card(eq.width + 0.9, eq.height + 0.42, accent=C_GREEN, fill="#F0FDF4").move_to(np.array([0, -1.45, 0]))
    eq.move_to(eq_card[-1].get_center())
    scene.play(FadeIn(eq_card, scale=0.85), Write(eq), run_time=0.72)
    animate_sparkle_burst(scene, (0.0, -1.45), color=C_GREEN, radius=1.1, run_time=0.45)
    animate_idle_float(scene, list(group_a) + list(group_b), amplitude=0.06, run_time=0.75)
    show_caption(scene, f"{total} {obj_name}{'s' if total != 1 else ''} altogether")
    scene.wait(0.8)


def _play_subtraction(scene: Any, res: AnalysisResult) -> None:
    from manim import FadeIn, FadeOut, Indicate, Text, VGroup, Write

    draw_environment(scene, "clean_math")
    scene_header(scene, "SUBTRACTION", "Taking Away", accent="#EF4444")

    total, remove = (res.quantities + [5, 2])[:2]
    left = max(0, total - remove)
    obj_name = res.primary_object if res.primary_object in {"apple", "banana", "orange", "ball"} else "apple"

    items = VGroup(*[_build_countable_object(obj_name, 0.95) for _ in range(total)]).arrange(np.array([1, 0, 0]), buff=0.34).move_to(np.array([0, 0.55, 0]))
    scene.play(FadeIn(items, lag_ratio=0.1), run_time=0.8)

    to_remove = VGroup(*items[total - remove :])
    for mob in to_remove:
        scene.play(Indicate(mob, color="#EF4444"), run_time=0.22)
    scene.play(FadeOut(to_remove, shift=np.array([0, 1.1, 0])), run_time=0.7)

    remaining = VGroup(*items[:left])
    if left > 0:
        scene.play(remaining.animate.arrange(np.array([1, 0, 0]), buff=0.38).move_to(np.array([0, 0.55, 0])), run_time=0.65)
        animate_count_and_group(scene, list(remaining), color=C_BLUE)

    eq = Text(f"{total} - {remove} = {left}", font_size=52, color=C_BLUE, weight="BOLD").move_to(np.array([0, -1.45, 0]))
    scene.play(Write(eq), run_time=0.75)
    show_caption(scene, f"{left} left after removing {remove}")
    scene.wait(1.0)


def _play_multiplication(scene: Any, res: AnalysisResult) -> None:
    from manim import Create, FadeIn, RoundedRectangle, Text, VGroup, Write

    draw_environment(scene, "clean_math")
    scene_header(scene, "MULTIPLICATION", "Equal Groups", accent=C_GREEN)

    groups, per_group = (res.quantities + [3, 2])[:2]
    total = groups * per_group
    obj_name = res.primary_object if res.primary_object in {"apple", "banana", "orange", "ball"} else "apple"

    containers = VGroup()
    for g in range(groups):
        items = VGroup(*[_build_countable_object(obj_name, 0.62) for _ in range(per_group)]).arrange(np.array([1, 0, 0]), buff=0.18)
        frame = RoundedRectangle(width=max(1.8, items.width + 0.5), height=1.45, corner_radius=0.2, color=C_SKY, stroke_width=3).set_fill("#FFFFFF", opacity=0.95)
        items.move_to(frame.get_center())
        containers.add(VGroup(frame, items))

    containers.arrange(np.array([1, 0, 0]), buff=0.42).move_to(np.array([0, 0.45, 0]))
    if containers.width > 12.0:
        containers.scale_to_fit_width(12.0)

    for grp in containers:
        scene.play(Create(grp[0]), FadeIn(grp[1], lag_ratio=0.1), run_time=0.55)

    eq = Text(f"{groups} × {per_group} = {total}", font_size=52, color=C_GREEN, weight="BOLD").move_to(np.array([0, -1.45, 0]))
    scene.play(Write(eq), run_time=0.8)
    show_caption(scene, f"{groups} groups of {per_group} make {total}")
    scene.wait(1.0)


def _play_car_motion(scene: Any, res: AnalysisResult) -> None:
    rig = draw_environment(scene, "road")
    scene_header(scene, "MOTION", "Rolling Wheels", accent=C_BLUE)

    car = default_registry.build("car", scale=1.10)
    tree = default_registry.build("tree", scale=0.92)
    sun = default_registry.build("sun", scale=0.72)
    scene.play(FadeIn(sun.move_to(np.array([-5.1, 2.0, 0])), scale=0.7), FadeIn(tree.move_to(np.array([4.6, rig.ground_y + tree.height / 2.0 + 0.05, 0])), shift=np.array([0, 0.2, 0])), run_time=0.55)
    animate_appear_with_shadow(scene, car, (-4.1, rig.ground_y + 0.88), run_time=0.55)
    animate_drive(scene, car, dx=7.6, run_time=2.8)
    show_caption(scene, "Wheels spin as the car moves forward")
    scene.wait(0.8)


def _play_ball_bounce(scene: Any, res: AnalysisResult) -> None:
    rig = draw_environment(scene, "garden")
    scene_header(scene, "GRAVITY", "Bouncing Ball", accent=C_GREEN)

    ball = default_registry.build("ball", scale=1.15)
    tree = default_registry.build("tree", scale=0.95)
    flower = default_registry.build("flower", scale=0.78)
    scene.play(
        FadeIn(tree.move_to(np.array([4.4, rig.ground_y + tree.height / 2.0, 0]))),
        FadeIn(flower.move_to(np.array([2.6, rig.ground_y + flower.height / 2.0, 0]))),
        run_time=0.45,
    )
    animate_appear_with_shadow(scene, ball, (-2.2, 1.8), with_shadow=False, run_time=0.5)
    animate_fall_and_bounce(scene, ball, floor_y=rig.ground_y, bounces=3, run_time_scale=0.95)
    animate_sparkle_burst(scene, (ball.get_center()[0], rig.ground_y + 0.3), color=C_GREEN, radius=0.75, run_time=0.38)
    show_caption(scene, "Gravity pulls down; bounces lose energy")
    scene.wait(0.8)


def _play_human_walk(scene: Any, res: AnalysisResult) -> None:
    from manim import UpdateFromAlphaFunc

    rig = draw_environment(scene, "road")
    scene_header(scene, "MOTION", "Walking Cycle", accent=C_BLUE)

    human = make_human(scale=1.02)
    grp = human["group"]
    animate_appear_with_shadow(scene, grp, (-3.8, rig.ground_y + 1.25), run_time=0.55)

    start_pos = grp.get_center().copy()
    distance = 7.4

    def walk_update(mob: Any, alpha: float) -> None:
        bob = 0.08 * abs(math.sin(alpha * 4 * math.pi))
        mob.move_to(start_pos + np.array([distance * alpha, bob, 0.0]))
        phase = math.sin(alpha * 4 * math.pi)
        hip = human["torso"].get_bottom()
        shoulder = human["torso"].get_top() + np.array([0, -0.1, 0])
        human["left_leg"].put_start_and_end_on(hip, hip + np.array([-0.42 * phase, -0.92, 0]))
        human["right_leg"].put_start_and_end_on(hip, hip + np.array([0.42 * phase, -0.92, 0]))
        human["left_arm"].put_start_and_end_on(shoulder, shoulder + np.array([0.36 * phase, -0.62, 0]))
        human["right_arm"].put_start_and_end_on(shoulder, shoulder + np.array([-0.36 * phase, -0.62, 0]))

    scene.play(UpdateFromAlphaFunc(grp, walk_update), run_time=2.8)
    show_caption(scene, "Alternating legs & arms drive motion")
    scene.wait(0.9)


def _play_circle_to_square(scene: Any, res: AnalysisResult) -> None:
    from manim import Create, FadeIn, Indicate, Square, Circle, Transform

    draw_environment(scene, "clean_math")
    scene_header(scene, "GEOMETRY", "Shape Transform", accent=C_BLUE)

    circle = Circle(radius=1.6, color=res.color or C_BLUE, stroke_width=6).set_fill(res.color or C_BLUE, opacity=0.28)
    square = Square(side_length=2.9, color=C_GREEN, stroke_width=6).set_fill(C_GREEN, opacity=0.28)
    lbl = add_object_tag(circle, "Circle", C_BLUE)
    lbl_s = add_object_tag(square, "Square", C_GREEN)
    scene.play(Create(circle), FadeIn(lbl), run_time=0.8)
    scene.play(Transform(circle, square), Transform(lbl, lbl_s), run_time=1.6)
    scene.play(Indicate(circle, color=C_ORANGE), run_time=0.6)
    show_caption(scene, "Circle morphs smoothly into a square")
    scene.wait(0.8)


def _play_water_cycle(scene: Any, res: AnalysisResult) -> None:
    from manim import FadeIn

    rig = draw_environment(scene, "nature")
    scene_header(scene, "WATER CYCLE", "Earth's Water Cycle", accent=C_SKY)

    sun = default_registry.build("sun", scale=0.88).move_to(np.array([-4.6, 1.78, 0]))
    cloud = default_registry.build("cloud", scale=1.18).move_to(np.array([1.7, 1.78, 0]))
    mountain = default_registry.build("mountain", scale=1.08).move_to(np.array([4.3, rig.ground_y + 0.82, 0]))
    tree = default_registry.build("tree", scale=0.88).move_to(np.array([-4.1, rig.ground_y + 0.72, 0]))
    drop = default_registry.build("water_drop", scale=0.68).move_to(np.array([-1.2, 0.35, 0]))
    scene.play(FadeIn(mountain), FadeIn(tree), FadeIn(sun, scale=0.75), FadeIn(cloud, shift=np.array([0.25, 0, 0])), FadeIn(drop, scale=0.6), run_time=0.85)
    scene.play(
        FadeIn(add_object_tag(sun, "Sun Heat", C_ORANGE, buff=0.10)),
        FadeIn(add_object_tag(cloud, "Condensation", C_SKY, buff=0.10)),
        run_time=0.45,
    )
    animate_rain_and_evaporate(scene, cloud, water_y=rig.ground_y - 0.15)
    animate_idle_float(scene, [sun, cloud, drop], amplitude=0.07, run_time=0.85)
    show_caption(scene, "Evaporate → Condense → Rain → Repeat")
    scene.wait(0.8)


def _play_basic_shape(scene: Any, res: AnalysisResult) -> None:
    from manim import Circle, Create, FadeIn, Indicate, Square, Triangle

    draw_environment(scene, "clean_math")
    scene_header(scene, "GEOMETRY", res.title, accent=res.color or C_BLUE)

    if res.primary_object == "square":
        shape = Square(side_length=2.5, color=res.color, stroke_width=6).set_fill(res.color, opacity=0.28)
    elif res.primary_object == "triangle":
        shape = Triangle(color=res.color, stroke_width=6).set_fill(res.color, opacity=0.28).scale(1.65)
    else:
        shape = Circle(radius=1.5, color=res.color, stroke_width=6).set_fill(res.color, opacity=0.28)
    scene.play(Create(shape), FadeIn(add_object_tag(shape, res.primary_object.title(), res.color or C_BLUE)), run_time=0.95)
    scene.play(Indicate(shape, color=C_ORANGE), run_time=0.65)
    scene.wait(0.8)


def _play_topic_explainer(scene: Any, res: AnalysisResult) -> None:
    """Delegate generic prompts straight into the visual-first object/metaphor engine."""
    from engine.analyzer.script_parser import chunk_caption_beats, estimate_scene_duration

    full_text = "\n".join(res.beats) if res.beats else res.title
    ps = ParsedScene(
        scene_index=0,
        scene_id="scene_1",
        title=res.title,
        kind="generic_visual",
        raw_text=full_text,
        bullets=list(res.beats),
        caption=full_text,
        caption_beats=chunk_caption_beats(full_text),
        estimated_duration_sec=estimate_scene_duration(full_text),
    )
    play_storyboard_fallback(scene, ps)


def play_concept_scene(scene: Any, res: AnalysisResult) -> None:
    """Entry point invoked inside isolated Manim subprocess."""
    handlers = {
        "addition": _play_addition,
        "subtraction": _play_subtraction,
        "multiplication": _play_multiplication,
        "car_motion": _play_car_motion,
        "ball_bounce": _play_ball_bounce,
        "human_walk": _play_human_walk,
        "transform_circle_square": _play_circle_to_square,
        "water_cycle": _play_water_cycle,
        "basic_shape": _play_basic_shape,
        "topic_explainer": _play_topic_explainer,
    }
    handler = handlers.get(res.concept, _play_topic_explainer)
    handler(scene, res)


def render_concept_to_mp4(
    job_id: str,
    analysis: AnalysisResult,
    output_mp4: Path,
    *,
    width: int = 854,
    height: int = 480,
    fps: int = 15,
    timeout_sec: int = 120,
    cancel_event: threading.Event | None = None,
    on_stage: Callable[[str, int], None] | None = None,
) -> Path:
    """Render any analyzed concept in an isolated Manim subprocess + FFmpeg MP4."""
    work_dir = (WORK_BASE_DIR / f"concept_{job_id}").resolve()
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    media_dir = work_dir / "media"

    try:
        if on_stage:
            on_stage("rendering", 40)

        (work_dir / "analysis.json").write_text(
            json.dumps(analysis.__dict__, indent=2) + "\n", encoding="utf-8"
        )
        scene_path = work_dir / "concept_scene.py"
        scene_path.write_text(STATIC_CONCEPT_RUNNER, encoding="utf-8")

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
            "ConceptScene",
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
            tail = log_path.read_text(encoding="utf-8", errors="replace")[-1200:] if log_path.exists() else ""
            raise RenderError(f"Manim failed (exit {proc.returncode}): {tail}")

        candidates = list(media_dir.rglob("raw_scene.mp4")) or list(media_dir.rglob("*.mp4"))
        if not candidates:
            raise RenderError("Manim finished without producing an MP4 file.")

        raw_mp4 = max(candidates, key=lambda p: p.stat().st_size)

        if on_stage:
            on_stage("encoding", 85)

        encode_mp4(raw_mp4, output_mp4, width=width, height=height, fps=fps, background_hex="#F8FAFC")
        return output_mp4
    finally:
        if work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)
