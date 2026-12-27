"""Visual-first light-theme header, micro-caption bar & object-driven storyboard engine.

Strictly Zero-AI: replaces text-heavy bullet walls with large illustrated Manim objects,
drawn environment backdrops, real action choreography, and clean visual metaphors.
"""

from __future__ import annotations

import math
import re
from typing import Any

import numpy as np

from engine.actions.choreography import (
    add_object_tag,
    animate_appear_with_shadow,
    animate_combine,
    animate_count_and_group,
    animate_drive,
    animate_fall_and_bounce,
    animate_fill_level,
    animate_flow_tokens,
    animate_grow,
    animate_launch_rocket,
    animate_orbit,
    animate_pulse_glow,
    animate_rain_and_evaporate,
    animate_rotate_gear,
    animate_share_distribute,
    animate_swing_pendulum,
    animate_tick_clock,
    animate_tip_scale,
)
from engine.analyzer.script_parser import ParsedScene
from engine.object_registry.registry import default_registry
from engine.scene_planner.layout import LayoutEngine
from engine.visual_mapping.engine import AutomaticVisualObjectEngine
from engine.visual_mapping.environment_renderer import draw_environment

# Unified bright educational light theme palette (shared with specialist scenes)
LIGHT_BG = "#F8FAFC"
LIGHT_GRID = "#E2E8F0"
LIGHT_CARD = "#FFFFFF"
LIGHT_BORDER = "#CBD5E1"
INK = "#0F172A"
MUTED = "#475569"

C_BLUE = "#2563EB"
C_ORANGE = "#EA580C"
C_GREEN = "#16A34A"
C_PURPLE = "#7C3AED"
C_SKY = "#0284C7"
C_AMBER = "#D97706"

MICRO_CAPTION_MAX = 60
_FILLER_PREFIX_RE = re.compile(
    r"^(?:in this scene[,:]?\s*|let'?s (?:learn|understand|explore|see|look at)\s+|explain\s+|create a .*?:\s*)",
    re.IGNORECASE,
)


def _short_words(text: str, max_words: int = 5, max_chars: int = 40) -> str:
    clean = re.sub(r"^[#\-•*\d.)\s]+", "", " ".join(text.split())).strip()
    words = clean.split()
    if len(words) > max_words:
        clean = " ".join(words[:max_words])
    if len(clean) > max_chars:
        clean = clean[: max_chars - 1].rstrip() + "…"
    return clean or "Visual Explainer"


def summarize_micro_caption(text: str, max_chars: int = MICRO_CAPTION_MAX) -> str:
    """Distill any caption/line into a crisp single-line micro-caption (<= max_chars)."""
    clean = " ".join(text.replace("\n", " ").split())
    clean = re.sub(r"^[#\-•*\s]+", "", clean)
    clean = _FILLER_PREFIX_RE.sub("", clean).strip()
    first_clause = re.split(r"(?<=[.!?])\s+", clean)[0] if clean else ""
    candidate = first_clause or clean
    if len(candidate) > max_chars:
        cut = candidate[: max_chars - 1].rsplit(" ", 1)[0].rstrip(",;:")
        candidate = (cut or candidate[: max_chars - 1]).rstrip() + "…"
    return candidate


def add_light_canvas(scene: Any) -> None:
    """Apply the unified bright educational background and subtle math grid."""
    draw_environment(scene, "clean_math")


def scene_header(
    scene: Any,
    badge_text: str,
    title_text: str,
    accent: str = C_BLUE,
    *,
    dark_bg: bool = False,
) -> Any:
    """Render a slim, uncluttered top header reserving ~75% of the frame for visuals."""
    from manim import Create, FadeIn, Line, RoundedRectangle, Text, VGroup, Write

    short_title = title_text.strip()
    if len(short_title) > 52:
        short_title = _short_words(short_title, max_words=6, max_chars=48)

    badge_lbl = Text(badge_text.upper()[:18], font_size=12, color="#FFFFFF", weight="BOLD")
    badge_bg = RoundedRectangle(
        width=max(1.05, badge_lbl.width + 0.30),
        height=badge_lbl.height + 0.12,
        corner_radius=0.12,
        color=accent,
        stroke_width=0,
    ).set_fill(accent, opacity=1.0)
    badge = VGroup(badge_bg, badge_lbl).to_edge(np.array([0, 1, 0]), buff=0.14)

    fg = "#F8FAFC" if dark_bg else INK
    title = Text(short_title, font_size=24, color=fg, weight="BOLD")
    if title.width > 11.8:
        title.scale_to_fit_width(11.8)
    title.next_to(badge, np.array([0, -1, 0]), buff=0.07)

    underline = Line(
        np.array([-2.2, 0, 0]),
        np.array([2.2, 0, 0]),
        color=accent,
        stroke_width=2.6,
    )
    underline.next_to(title, np.array([0, -1, 0]), buff=0.05)

    grp = VGroup(badge, title, underline)
    scene.play(FadeIn(badge), Write(title), Create(underline), run_time=0.5)
    return grp


def build_caption_pill(text: str, max_chars: int = MICRO_CAPTION_MAX) -> Any:
    """Create a slim single-line bottom micro-caption pill (<= 60 chars by default)."""
    from manim import RoundedRectangle, Text, VGroup

    micro = summarize_micro_caption(text, max_chars=max_chars)
    txt = Text(micro, font_size=15, color="#F8FAFC", weight="MEDIUM")
    if txt.width > 11.2:
        txt.scale_to_fit_width(11.2)
    box = RoundedRectangle(
        width=txt.width + 0.44,
        height=txt.height + 0.18,
        corner_radius=0.14,
        color="#1E293B",
        stroke_width=1.2,
    ).set_fill("#0F172A", opacity=0.88)
    txt.move_to(box.get_center())
    pill = VGroup(box, txt)
    pill.to_edge(np.array([0, -1, 0]), buff=0.14)
    return pill


def show_caption(scene: Any, text: str, previous: Any = None, run_time: float = 0.35) -> Any:
    """Display or smoothly replace the compact 1-line bottom micro-caption pill."""
    from manim import FadeIn, FadeOut

    if not text or not text.strip():
        if previous is not None:
            scene.play(FadeOut(previous), run_time=0.2)
        return None
    pill = build_caption_pill(text)
    if previous is not None:
        scene.play(FadeOut(previous), FadeIn(pill, shift=np.array([0, 0.08, 0])), run_time=run_time)
    else:
        scene.play(FadeIn(pill, shift=np.array([0, 0.10, 0])), run_time=run_time)
    return pill


def _derive_fallback_caption(ps: ParsedScene) -> str:
    if ps.caption:
        return summarize_micro_caption(ps.caption)
    for line in ps.raw_text.splitlines():
        s = line.strip()
        if s and not s.startswith(("-", "•", "*", "#")) and len(s) >= 10:
            return summarize_micro_caption(s)
    if ps.bullets:
        return summarize_micro_caption(ps.bullets[0])
    return ""


def _make_equation_pill(eq: str, accent: str = C_BLUE, font_size: int = 22) -> Any:
    from manim import RoundedRectangle, Text, VGroup

    txt = Text(eq, font_size=font_size, color=accent, weight="BOLD")
    if txt.width > 8.6:
        txt.scale_to_fit_width(8.6)
    box = RoundedRectangle(
        width=txt.width + 0.44,
        height=txt.height + 0.20,
        corner_radius=0.14,
        color=accent,
        stroke_width=2.4,
    ).set_fill(LIGHT_CARD, opacity=0.98)
    txt.move_to(box.get_center())
    return VGroup(box, txt)


def _extract_short_labels(ps: ParsedScene) -> list[str]:
    items: list[str] = []
    if ps.bullets:
        items = [_short_words(b, max_words=3, max_chars=20) for b in ps.bullets[:4]]
    else:
        for line in ps.raw_text.splitlines():
            s = line.strip()
            if s and not s.startswith("#") and s not in ps.equations and s != ps.caption:
                items.append(_short_words(s, max_words=3, max_chars=20))
            if len(items) >= 4:
                break
    return [it for it in items if it]


def select_visual_metaphor(ps: ParsedScene) -> str:
    """Choose a non-bullet visual metaphor for abstract scenes with zero physical objects."""
    low = f"{ps.title} {ps.raw_text}".lower()
    if any(k in low for k in (" vs ", "versus", "compare", "comparison", "difference")):
        return "balance_compare"
    if ps.kind == "generic_summary" or any(k in low for k in ("summary", "cycle", "takeaway", "review", "loop")):
        return "cycle_ring"
    nums = re.findall(r"\b\d+(?:\.\d+)?\b", ps.raw_text)
    if len(nums) >= 3 and ps.bullets:
        return "bar_gauges"
    return "icon_pipeline"


def _play_visual_metaphor(scene: Any, ps: ParsedScene, *, dark_bg: bool = False) -> None:
    """Render an abstract scene using shapes, connectors, gauges, or a balance scale — never bullet walls."""
    from manim import (
        Arrow,
        Circle,
        Create,
        Dot,
        FadeIn,
        Line,
        RoundedRectangle,
        Text,
        UpdateFromAlphaFunc,
        VGroup,
    )

    accents = [C_BLUE, C_GREEN, C_ORANGE, C_PURPLE]
    labels = _extract_short_labels(ps) or [_short_words(ps.title, max_words=3, max_chars=18)]
    metaphor = select_visual_metaphor(ps)

    if metaphor == "balance_compare":
        scale_mob = default_registry.build("balance_scale", scale=1.35)
        animate_appear_with_shadow(scene, scale_mob, (0.0, -0.15), with_shadow=not dark_bg)
        left_lbl = labels[0] if len(labels) >= 1 else "Side A"
        right_lbl = labels[1] if len(labels) >= 2 else "Side B"
        tag_l = add_object_tag(scale_mob.left_pan, left_lbl, C_SKY, dark_bg=dark_bg, buff=0.14)
        tag_r = add_object_tag(scale_mob.right_pan, right_lbl, C_ORANGE, dark_bg=dark_bg, buff=0.14)
        scene.play(FadeIn(tag_l), FadeIn(tag_r), run_time=0.45)
        animate_tip_scale(scene, scale_mob, angle_rad=0.18, run_time=0.95)
        animate_tip_scale(scene, scale_mob, angle_rad=-0.18, run_time=0.95)
        return

    if metaphor == "cycle_ring":
        n = max(3, min(4, len(labels)))
        ring = Circle(radius=1.55, color=C_BLUE, stroke_width=3.5).set_stroke(opacity=0.45).move_to(np.array([0, 0.18, 0]))
        scene.play(Create(ring), run_time=0.55)
        nodes = []
        for i in range(n):
            ang = math.pi / 2 - i * (2 * math.pi / n)
            pos = np.array([math.cos(ang) * 1.55, 0.18 + math.sin(ang) * 1.55, 0])
            col = accents[i % len(accents)]
            badge = Circle(radius=0.48, color=col, stroke_width=4).set_fill("#FFFFFF", opacity=1.0).move_to(pos)
            num = Text(str(i + 1), font_size=24, color=col, weight="BOLD").move_to(pos)
            node = VGroup(badge, num)
            scene.play(FadeIn(node, scale=0.7), run_time=0.32)
            if i < len(labels):
                tag_dir = np.array([1, 0, 0]) if math.cos(ang) > 0.3 else (np.array([-1, 0, 0]) if math.cos(ang) < -0.3 else (np.array([0, 1, 0]) if math.sin(ang) > 0 else np.array([0, -1, 0])))
                tag = add_object_tag(node, labels[i], col, dark_bg=dark_bg, buff=0.12)
                tag.next_to(node, tag_dir, buff=0.14)
                scene.play(FadeIn(tag), run_time=0.22)
            nodes.append(node)
        orbiter = Dot(radius=0.12, color=C_AMBER).move_to(ring.point_from_proportion(0))
        scene.add(orbiter)
        scene.play(UpdateFromAlphaFunc(orbiter, lambda m, a: m.move_to(ring.point_from_proportion(a % 1.0))), run_time=1.8)
        return

    if metaphor == "bar_gauges":
        values = [float(x) for x in re.findall(r"\b\d+(?:\.\d+)?\b", ps.raw_text)[:4]]
        max_v = max(values) if values else 1.0
        base_y = -1.25
        axis = Line(np.array([-4.4, base_y, 0]), np.array([4.4, base_y, 0]), color=MUTED, stroke_width=3.5)
        scene.play(Create(axis), run_time=0.4)
        xs = LayoutEngine().place_row(len(values), center_y=base_y, x_span=6.8)
        for idx, (val, (x, _)) in enumerate(zip(values, xs)):
            h = max(0.35, 2.55 * (val / max_v))
            col = accents[idx % len(accents)]
            bar = RoundedRectangle(width=1.05, height=h, corner_radius=0.10, color=col, stroke_width=0).set_fill(col, opacity=0.92)
            bar.move_to(np.array([x, base_y + h / 2.0, 0]))
            num = Text(f"{val:g}", font_size=22, color=INK if not dark_bg else "#F8FAFC", weight="BOLD").next_to(bar, np.array([0, 1, 0]), buff=0.12)
            scene.play(FadeIn(bar, shift=np.array([0, 0.35, 0])), FadeIn(num), run_time=0.42)
            if idx < len(labels):
                tag = add_object_tag(bar, labels[idx], col, dark_bg=dark_bg, buff=0.12)
                scene.play(FadeIn(tag), run_time=0.2)
        return

    # Default: horizontal icon-node pipeline connected by animated flow arrows
    count = min(4, len(labels))
    xs = LayoutEngine().place_row(count, center_y=0.18, x_span=9.2)
    nodes: list[Any] = []
    for idx in range(count):
        col = accents[idx % len(accents)]
        outer = Circle(radius=0.68, color=col, stroke_width=4.5).set_fill("#FFFFFF", opacity=1.0).move_to(np.array([xs[idx][0], xs[idx][1], 0]))
        num = Text(str(idx + 1), font_size=30, color=col, weight="BOLD").move_to(outer.get_center())
        node = VGroup(outer, num)
        animate_appear_with_shadow(scene, node, xs[idx], with_shadow=not dark_bg, run_time=0.38)
        tag = add_object_tag(node, labels[idx], col, dark_bg=dark_bg, buff=0.18)
        scene.play(FadeIn(tag), run_time=0.24)
        nodes.append(node)
        if idx > 0:
            animate_flow_tokens(scene, nodes[idx - 1].get_right(), node.get_left(), count=2, color=col, run_time=0.55)
            scene.add(
                Arrow(nodes[idx - 1].get_right(), node.get_left(), buff=0.14, color=col, stroke_width=2.5, max_tip_length_to_length_ratio=0.18)
            )


def _play_object_stage(scene: Any, plan: Any, rig: Any) -> None:
    """Place illustrated objects large on stage and play concept-matched choreography."""
    from manim import FadeIn, VGroup

    objs = plan.selected_objects[:4]
    concept = plan.concept
    dark_bg = rig.is_dark
    ground_y = rig.ground_y
    accents = [C_BLUE, C_ORANGE, C_GREEN, C_PURPLE]

    # 1. Special choreography: Division / Sharing (items distributed to recipients)
    if concept == "division" and len(objs) >= 2:
        item_ir = next((o for o in objs if o.id in {"chocolate", "apple", "banana", "orange", "coin", "ball"}), objs[0])
        rec_ir = next((o for o in objs if o.id != item_ir.id), objs[1])
        n_rec = max(2, min(4, rec_ir.quantity if rec_ir.quantity > 1 else 3))
        n_items = max(n_rec, min(12, item_ir.quantity if item_ir.quantity > 1 else n_rec * 2))

        rec_xs = LayoutEngine().place_row(n_rec, center_y=-0.52, x_span=8.4)
        recipients = []
        for idx, (rx, ry) in enumerate(rec_xs):
            m = default_registry.build(rec_ir.id, scale=0.92)
            animate_appear_with_shadow(scene, m, (rx, ry), with_shadow=not dark_bg, run_time=0.35)
            recipients.append(m)

        items = [default_registry.build(item_ir.id, scale=0.60) for _ in range(n_items)]
        grid_pts = LayoutEngine().place_grid(n_items, center=(0.0, 1.55), max_cols=6, cell_w=0.82, cell_h=0.60)
        for it, pt in zip(items, grid_pts):
            it.move_to(np.array([pt[0], pt[1], 0.0]))
        scene.play(FadeIn(VGroup(*items), lag_ratio=0.06), run_time=0.65)
        animate_share_distribute(scene, items, recipients, run_time=1.45)
        per = n_items // n_rec
        for idx, rec in enumerate(recipients):
            tag = add_object_tag(rec, f"{per} each", C_GREEN, dark_bg=dark_bg, buff=0.10)
            scene.play(FadeIn(tag), run_time=0.2)
        return

    # 2. Special choreography: Solar System / Orbit
    if concept == "solar_system" and any(o.id in {"sun", "earth", "planet", "moon", "rocket"} for o in objs):
        ids = {o.id for o in objs}
        if "rocket" in ids:
            if "earth" in ids:
                earth = default_registry.build("earth", scale=1.55)
                animate_appear_with_shadow(scene, earth, (-2.8, -0.35), with_shadow=False)
                scene.play(FadeIn(add_object_tag(earth, "Earth", C_SKY, dark_bg=dark_bg)))
            rocket = default_registry.build("rocket", scale=1.08)
            animate_appear_with_shadow(scene, rocket, (1.2, -1.2), with_shadow=False)
            scene.play(FadeIn(add_object_tag(rocket, "Rocket", C_ORANGE, dark_bg=dark_bg)))
            animate_launch_rocket(scene, rocket, dy=2.7, run_time=1.9)
            return
        sun = default_registry.build("sun", scale=1.15)
        animate_appear_with_shadow(scene, sun, (0.0, 0.05), with_shadow=False)
        orbiter_id = "earth" if "earth" in ids else "planet"
        orbiter = default_registry.build(orbiter_id, scale=0.95).move_to(np.array([2.6, 0.05, 0]))
        scene.play(FadeIn(orbiter), run_time=0.45)
        animate_orbit(scene, orbiter, (0.0, 0.05), rx=2.7, ry=1.35, run_time=2.3)
        return

    # 3. Special choreography: Vehicle motion on road (both lanes cleanly on asphalt, tags ride along)
    vehicles = [o for o in objs if o.id in {"car", "bus", "bicycle", "train", "airplane", "boat"}]
    if vehicles and concept in {"speed", "motion", "travel", "safety", "line_graph"}:
        lane_ys = [-1.45] if len(vehicles) == 1 else [-2.22, -0.78]
        mobs = []
        for idx, (v_ir, ly) in enumerate(zip(vehicles[:2], lane_ys)):
            m = default_registry.build(v_ir.id, scale=0.88 if v_ir.id != "bus" else 0.72)
            y_pos = ly if v_ir.id != "airplane" else 1.45
            start_x = -3.8 if idx == 0 else -4.1
            animate_appear_with_shadow(scene, m, (start_x, y_pos), with_shadow=v_ir.id != "airplane", run_time=0.42)
            tag = add_object_tag(m, v_ir.id.title(), accents[idx % len(accents)], dark_bg=dark_bg, buff=0.06)
            if v_ir.id != "airplane":
                tag.next_to(m, np.array([0, 1, 0]), buff=0.08)
            m.tag = tag
            scene.play(FadeIn(tag), run_time=0.2)
            mobs.append((v_ir.id, m))
        for idx, (vid, m) in enumerate(mobs):
            dx = 6.9 if idx == 0 else 4.9
            animate_drive(scene, m, dx=dx, run_time=1.8 if idx == 0 else 1.45)
        return

    # 4. General hero stage (1–4 real illustrated objects with tailored per-object actions)
    if len(objs) == 1 and objs[0].quantity > 1:
        n = min(8, objs[0].quantity)
        left_n = max(1, n // 2)
        right_n = max(1, n - left_n)
        ga = VGroup(*[default_registry.build(objs[0].id, scale=0.82) for _ in range(left_n)]).arrange(np.array([1, 0, 0]), buff=0.24).move_to(np.array([-2.3, 0.25, 0]))
        gb = VGroup(*[default_registry.build(objs[0].id, scale=0.82) for _ in range(right_n)]).arrange(np.array([1, 0, 0]), buff=0.24).move_to(np.array([2.3, 0.25, 0]))
        scene.play(FadeIn(ga, lag_ratio=0.1), FadeIn(gb, lag_ratio=0.1), run_time=0.75)
        animate_combine(scene, ga, gb, center=(0.0, 0.25))
        animate_count_and_group(scene, list(ga) + list(gb), color=C_BLUE, dark_bg=dark_bg)
        return

    positions = LayoutEngine().place_row(len(objs), center_y=0.08, x_span=9.4)
    built: list[tuple[str, Any]] = []
    for idx, (ir, pos) in enumerate(zip(objs, positions)):
        scale = 1.25 if len(objs) == 1 else (1.05 if len(objs) == 2 else 0.92)
        m = default_registry.build(ir.id, scale=scale)
        y_pos = pos[1]
        if rig.spec.has_ground and ir.id not in {"sun", "cloud", "bird", "airplane", "moon", "planet", "rocket"}:
            y_pos = rig.ground_y + m.height / 2.0 + 0.14
        elif ir.id in {"sun", "cloud", "bird", "airplane"}:
            y_pos = max(pos[1], 1.15)
        animate_appear_with_shadow(scene, m, (pos[0], y_pos), with_shadow=not dark_bg and ir.id not in {"sun", "cloud", "bird", "airplane"}, run_time=0.45)
        tag = add_object_tag(m, ir.id.replace("_", " ").title(), accents[idx % len(accents)], dark_bg=dark_bg, buff=0.14)
        scene.play(FadeIn(tag), run_time=0.22)
        built.append((ir.id, m))

    # Connect devices/steps visually if 2+ computer/communication objects
    if concept in {"computer_processing", "communication"} and len(built) >= 2:
        for i in range(len(built) - 1):
            animate_flow_tokens(scene, built[i][1].get_right(), built[i + 1][1].get_left(), count=3, color=C_BLUE, run_time=0.75)

    # Play one authentic signature animation per object type
    for oid, m in built:
        if oid == "clock":
            animate_tick_clock(scene, m, turns=0.75, run_time=1.3)
        elif oid == "balance_scale":
            animate_tip_scale(scene, m, angle_rad=0.22, run_time=0.85)
            animate_tip_scale(scene, m, angle_rad=-0.22, run_time=0.85)
        elif oid in {"thermometer", "beaker", "bottle"}:
            animate_fill_level(scene, m, factor=1.45, run_time=0.8)
        elif oid == "rocket":
            animate_launch_rocket(scene, m, dy=2.2, run_time=1.6)
        elif oid == "cloud":
            animate_rain_and_evaporate(scene, m, water_y=ground_y)
        elif oid == "gear":
            animate_rotate_gear(scene, m, turns=0.8, run_time=1.2)
        elif oid == "pendulum":
            animate_swing_pendulum(scene, m, angle_rad=0.42, run_time=1.4)
        elif oid in {"car", "bus", "bicycle", "train"}:
            animate_drive(scene, m, dx=1.6, run_time=1.1)
        elif oid in {"ball", "apple"} and concept == "gravity":
            animate_fall_and_bounce(scene, m, floor_y=ground_y, bounces=2, run_time_scale=0.85)
        elif oid in {"flower", "tree", "leaf"}:
            animate_grow(scene, m, target_scale=1.18, run_time=0.7)
        elif oid in {"sun", "bulb", "magnet", "prism", "cpu", "traffic_light"}:
            animate_pulse_glow(scene, m, color=C_AMBER, run_time=0.6)


def play_storyboard_fallback(scene: Any, ps: ParsedScene) -> None:
    """Render any unrecognized ParsedScene as a visual-first illustrated scene — never bullet walls."""
    from manim import FadeIn

    is_summary = ps.kind == "generic_summary"
    plan = None if is_summary else AutomaticVisualObjectEngine().plan(ps.raw_text or ps.title)
    env_id = plan.environment if (plan and plan.supported) else "clean_math"
    rig = draw_environment(scene, env_id)

    badge = "TAKEAWAY" if is_summary else f"SCENE {ps.scene_index + 1}"
    short_title = _short_words(ps.title, max_words=5, max_chars=38)
    scene_header(scene, badge, short_title, accent=rig.spec.accent_color, dark_bg=rig.is_dark)

    cap_text = _derive_fallback_caption(ps)
    if cap_text and cap_text.lower() != short_title.lower():
        show_caption(scene, cap_text)

    if plan and plan.supported and plan.selected_objects:
        _play_object_stage(scene, plan, rig)
    else:
        _play_visual_metaphor(scene, ps, dark_bg=rig.is_dark)

    if ps.equations:
        eq_pill = _make_equation_pill(ps.equations[0], accent=C_BLUE)
        eq_pill.move_to(np.array([0, -2.55, 0]))
        scene.play(FadeIn(eq_pill, shift=np.array([0, 0.12, 0])), run_time=0.4)

    scene.wait(1.3)
