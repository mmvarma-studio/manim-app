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
    animate_curved_connector,
    animate_drive,
    animate_fall_and_bounce,
    animate_fill_level,
    animate_flow_tokens,
    animate_grow,
    animate_idle_float,
    animate_launch_rocket,
    animate_orbit,
    animate_pulse_glow,
    animate_rain_and_evaporate,
    animate_rotate_gear,
    animate_share_distribute,
    animate_sparkle_burst,
    animate_swing_pendulum,
    animate_tick_clock,
    animate_tip_scale,
    make_soft_card,
    make_tinted_icon_card,
)
from engine.analyzer.script_parser import (
    MAX_SCENE_DURATION_SEC,
    MIN_SCENE_DURATION_SEC,
    WORDS_PER_SECOND,
    ParsedScene,
    chunk_caption_beats,
    estimate_scene_duration,
)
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


def play_timed_caption_beats(
    scene: Any,
    beats: list[str],
    target_duration_sec: float,
    elapsed_sec: float = 0.0,
    *,
    previous_pill: Any = None,
    skip_first: bool = False,
) -> Any:
    """Cycle bottom micro-caption pill through every beat, scaled to reading speed."""
    clean_beats = [summarize_micro_caption(b) for b in beats if b and b.strip()]
    if skip_first and clean_beats:
        clean_beats = clean_beats[1:]
    if not clean_beats:
        rem = max(0.8, min(MAX_SCENE_DURATION_SEC, target_duration_sec) - elapsed_sec)
        scene.wait(rem)
        return previous_pill

    clamped_target = max(MIN_SCENE_DURATION_SEC, min(MAX_SCENE_DURATION_SEC, target_duration_sec))
    total_budget = max(1.6 * len(clean_beats), clamped_target - elapsed_sec)
    total_budget = min(total_budget, max(1.5, MAX_SCENE_DURATION_SEC - min(elapsed_sec, MAX_SCENE_DURATION_SEC - 1.5)))

    raw_weights = [max(1.2, len(b.split()) / WORDS_PER_SECOND) for b in clean_beats]
    weight_sum = sum(raw_weights) or 1.0
    pill = previous_pill
    for beat, w in zip(clean_beats, raw_weights):
        slot = max(1.1, total_budget * (w / weight_sum))
        trans_rt = 0.30
        pill = show_caption(scene, beat, previous=pill, run_time=trans_rt)
        wait_time = max(0.65, slot - trans_rt)
        scene.wait(wait_time)
    return pill


def _extract_short_labels(ps: ParsedScene, limit: int | None = None) -> list[str]:
    items: list[str] = []
    if ps.bullets:
        src = ps.bullets if limit is None else ps.bullets[:limit]
        items = [_short_words(b, max_words=3, max_chars=20) for b in src]
    else:
        for line in ps.raw_text.splitlines():
            s = line.strip()
            if s and not s.startswith("#") and s not in ps.equations and s != ps.caption:
                items.append(_short_words(s, max_words=3, max_chars=20))
            if limit is not None and len(items) >= limit:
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


_STEP_ICON_KEYWORDS: list[tuple[tuple[str, ...], str]] = [
    (("sun", "light", "solar", "heat", "warm", "energy", "glow"), "sun"),
    (("water", "rain", "drop", "liquid", "ocean", "evaporat", "hydrate"), "water_drop"),
    (("cloud", "weather", "condens", "sky", "steam"), "cloud"),
    (("tree", "plant", "grow", "forest", "nature", "bio", "photosynth"), "tree"),
    (("leaf", "green", "chlorophyll", "oxygen"), "leaf"),
    (("flower", "bloom", "petal", "garden"), "flower"),
    (("apple", "fruit", "food", "eat", "nutrition"), "apple"),
    (("time", "clock", "hour", "minute", "second", "schedule", "step", "when"), "clock"),
    (("money", "cost", "price", "coin", "buy", "sell", "profit", "budget"), "coin"),
    (("book", "read", "study", "learn", "lesson", "define", "theory", "note", "rule"), "book"),
    (("school", "class", "education", "exam", "quiz"), "school"),
    (("idea", "bulb", "tip", "key", "insight", "concept", "answer", "think", "why"), "bulb"),
    (("battery", "power", "volt", "charge", "electric", "circuit", "current"), "battery"),
    (("speed", "fast", "car", "drive", "motion", "move", "velocity"), "car"),
    (("rocket", "launch", "space", "thrust", "goal", "result", "boost"), "rocket"),
    (("planet", "earth", "world", "global", "orbit", "gravity"), "earth"),
    (("atom", "chem", "mol", "particle", "element", "reaction"), "atom"),
    (("temp", "boil", "freeze", "degree", "thermo"), "thermometer"),
    (("gear", "process", "system", "engine", "work", "method", "build", "machine"), "gear"),
    (("phone", "call", "mobile", "message", "app"), "phone"),
    (("computer", "laptop", "code", "data", "software", "input", "output", "screen"), "laptop"),
    (("student", "boy", "girl", "child", "kid", "user", "person", "people"), "student"),
    (("teacher", "guide", "explain", "mentor"), "teacher"),
    (("house", "home", "build", "area", "room"), "house"),
    (("measure", "length", "ruler", "width", "height", "size", "cm", "meter"), "ruler"),
    (("compare", "balance", "equal", "weight", "mass", "versus"), "balance_scale"),
    (("beaker", "lab", "acid", "base", "mix", "test"), "beaker"),
    (("prism", "color", "rainbow", "optic", "wave", "spectrum"), "prism"),
    (("magnet", "pole", "attract", "force"), "magnet"),
    (("dice", "prob", "chance", "random", "game"), "die"),
    (("box", "pack", "group", "store", "container"), "box"),
]

_FALLBACK_ICON_CYCLE = ("bulb", "book", "gear", "rocket", "prism", "leaf")

_COMPANION_OBJECTS: dict[str, list[str]] = {
    "water_cycle": ["sun", "cloud", "water_drop", "mountain", "tree"],
    "solar_system": ["sun", "earth", "moon", "planet"],
    "photosynthesis": ["sun", "tree", "leaf", "water_drop"],
    "electricity": ["battery", "bulb", "gear"],
    "computer_processing": ["keyboard", "cpu", "monitor"],
    "communication": ["phone", "laptop", "monitor"],
    "weather": ["sun", "cloud", "water_drop", "umbrella"],
    "temperature": ["thermometer", "sun", "beaker"],
    "chemistry_lab": ["beaker", "thermometer", "atom"],
    "gravity": ["apple", "ball", "earth"],
    "classroom": ["teacher", "student", "book", "desk"],
    "probability": ["die", "coin", "ball"],
    "time": ["clock", "sun", "book"],
    "measurement": ["ruler", "balance_scale", "box"],
    "finance": ["coin", "basket", "book"],
    "nature_life": ["tree", "flower", "leaf", "bird"],
    "magnetism": ["magnet", "gear", "bulb"],
    "optics": ["prism", "sun", "bulb"],
    "mechanics": ["gear", "pendulum", "ball"],
    "addition": ["apple", "orange", "basket"],
    "subtraction": ["ball", "apple", "box"],
    "multiplication": ["basket", "apple", "coin"],
    "division": ["chocolate", "child", "apple"],
    "fractions": ["pizza", "cake", "apple"],
}


def _pick_contextual_icon_id(label: str, idx: int) -> str:
    low = label.lower()
    for words, oid in _STEP_ICON_KEYWORDS:
        if any(w in low for w in words):
            return oid
    return _FALLBACK_ICON_CYCLE[idx % len(_FALLBACK_ICON_CYCLE)]


def _tint_for_accent(accent: str) -> str:
    tints = {
        C_BLUE: "#EFF6FF",
        C_GREEN: "#F0FDF4",
        C_ORANGE: "#FFF7ED",
        C_PURPLE: "#F5F3FF",
        C_SKY: "#F0F9FF",
        C_AMBER: "#FFFBEB",
    }
    return tints.get(accent, "#F8FAFC")


def _play_visual_metaphor(scene: Any, ps: ParsedScene, *, dark_bg: bool = False) -> None:
    """Render an abstract scene with rich illustrated SVG icon cards & micro-animations — never bullet walls."""
    from manim import (
        Circle,
        Create,
        Dot,
        FadeIn,
        FadeOut,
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
        l_icon = default_registry.build(_pick_contextual_icon_id(left_lbl, 0), scale=0.62, with_overlays=False)
        r_icon = default_registry.build(_pick_contextual_icon_id(right_lbl, 1), scale=0.62, with_overlays=False)
        l_icon.next_to(scale_mob.left_pan, np.array([0, 1, 0]), buff=0.06)
        r_icon.next_to(scale_mob.right_pan, np.array([0, 1, 0]), buff=0.06)
        tag_l = add_object_tag(scale_mob.left_pan, left_lbl, C_SKY, dark_bg=dark_bg, buff=0.14)
        tag_r = add_object_tag(scale_mob.right_pan, right_lbl, C_ORANGE, dark_bg=dark_bg, buff=0.14)
        scene.play(FadeIn(l_icon, scale=0.7), FadeIn(r_icon, scale=0.7), FadeIn(tag_l), FadeIn(tag_r), run_time=0.5)
        animate_tip_scale(scene, scale_mob, angle_rad=0.18, run_time=0.85)
        animate_tip_scale(scene, scale_mob, angle_rad=-0.18, run_time=0.85)
        return

    if metaphor == "cycle_ring":
        n = max(3, min(4, len(labels)))
        ring = Circle(radius=1.62, color=C_BLUE, stroke_width=3.2).set_stroke(opacity=0.35).move_to(np.array([0, 0.16, 0]))
        center_icon = default_registry.build("gear", scale=0.82, with_overlays=False).move_to(np.array([0, 0.16, 0]))
        scene.play(Create(ring), FadeIn(center_icon, scale=0.7), run_time=0.55)
        animate_sparkle_burst(scene, (0.0, 0.16), color=C_AMBER, radius=0.95, run_time=0.45)
        cards: list[Any] = []
        for i in range(n):
            ang = math.pi / 2 - i * (2 * math.pi / n)
            pos = np.array([math.cos(ang) * 1.72, 0.16 + math.sin(ang) * 1.62, 0])
            col = accents[i % len(accents)]
            step_lbl = labels[i] if i < len(labels) else f"Step {i + 1}"
            icon_mob = default_registry.build(_pick_contextual_icon_id(step_lbl, i), scale=0.68, with_overlays=False)
            card = make_tinted_icon_card(
                icon_mob,
                label=step_lbl,
                accent=col,
                fill=_tint_for_accent(col),
                width=1.42,
                height=1.22,
                dark_bg=dark_bg,
            ).move_to(pos)
            scene.play(FadeIn(card, scale=0.72), run_time=0.36)
            cards.append(card)
        orbiter = Dot(radius=0.11, color=C_AMBER).move_to(ring.point_from_proportion(0))
        scene.add(orbiter)
        scene.play(UpdateFromAlphaFunc(orbiter, lambda m, a: m.move_to(ring.point_from_proportion(a % 1.0))), run_time=1.4)
        animate_idle_float(scene, cards, amplitude=0.055, run_time=0.75)
        return

    if metaphor == "bar_gauges":
        values = [float(x) for x in re.findall(r"\b\d+(?:\.\d+)?\b", ps.raw_text)[:4]]
        max_v = max(values) if values else 1.0
        base_y = -1.25
        axis = Line(np.array([-4.4, base_y, 0]), np.array([4.4, base_y, 0]), color=MUTED, stroke_width=3.5)
        scene.play(Create(axis), run_time=0.4)
        xs = LayoutEngine().place_row(len(values), center_y=base_y, x_span=6.8)
        icons_to_float: list[Any] = []
        for idx, (val, (x, _)) in enumerate(zip(values, xs)):
            h = max(0.45, 2.35 * (val / max_v))
            col = accents[idx % len(accents)]
            bar = RoundedRectangle(width=1.10, height=h, corner_radius=0.12, color=col, stroke_width=0).set_fill(col, opacity=0.92)
            bar.move_to(np.array([x, base_y + h / 2.0, 0]))
            num = Text(f"{val:g}", font_size=21, color=INK if not dark_bg else "#F8FAFC", weight="BOLD").next_to(bar, np.array([0, 1, 0]), buff=0.10)
            lbl_text = labels[idx] if idx < len(labels) else f"Item {idx + 1}"
            icon = default_registry.build(_pick_contextual_icon_id(lbl_text, idx), scale=0.48, with_overlays=False).next_to(num, np.array([0, 1, 0]), buff=0.08)
            scene.play(FadeIn(bar, shift=np.array([0, 0.35, 0])), FadeIn(num), FadeIn(icon, scale=0.65), run_time=0.44)
            icons_to_float.append(icon)
            if idx < len(labels):
                tag = add_object_tag(bar, labels[idx], col, dark_bg=dark_bg, buff=0.12)
                scene.play(FadeIn(tag), run_time=0.2)
        animate_idle_float(scene, icons_to_float, amplitude=0.06, run_time=0.7)
        return

    # Default: horizontal illustrated SVG icon-card pipeline with curved flow connectors (waves of 4)
    wave_size = 4
    waves = [labels[i : i + wave_size] for i in range(0, len(labels), wave_size)] or [labels[:1]]
    for w_idx, wave_labels in enumerate(waves):
        count = len(wave_labels)
        xs = LayoutEngine().place_row(count, center_y=0.22, x_span=9.4 if count >= 4 else 8.8, bbox=(1.95, 1.80))
        cards: list[Any] = []
        wave_mobs: list[Any] = []
        for idx in range(count):
            col = accents[(w_idx * wave_size + idx) % len(accents)]
            step_lbl = wave_labels[idx]
            icon_id = _pick_contextual_icon_id(step_lbl, w_idx * wave_size + idx)
            icon_mob = default_registry.build(icon_id, scale=0.92, with_overlays=False)
            card = make_tinted_icon_card(
                icon_mob,
                label=step_lbl,
                accent=col,
                fill=_tint_for_accent(col),
                width=2.12 if count <= 3 else 1.88,
                height=1.78,
                dark_bg=dark_bg,
            )
            animate_appear_with_shadow(scene, card, xs[idx], with_shadow=False, run_time=0.38)
            if idx == 0:
                animate_sparkle_burst(scene, xs[idx], color=col, radius=0.95, run_time=0.38)
            cards.append(card)
            wave_mobs.append(card)
            if idx > 0:
                arr = animate_curved_connector(
                    scene,
                    cards[idx - 1].get_right() + np.array([0.04, 0.25, 0]),
                    card.get_left() + np.array([-0.04, 0.25, 0]),
                    color=col,
                    angle=0.34 if idx % 2 == 1 else -0.34,
                    run_time=0.52,
                )
                wave_mobs.append(arr)
        animate_idle_float(scene, cards, amplitude=0.06, run_time=0.8)
        if w_idx < len(waves) - 1:
            scene.wait(0.65)
            scene.play(FadeOut(VGroup(*wave_mobs), shift=np.array([0, -0.35, 0])), run_time=0.35)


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

    # 4. General hero stage (enrich to 2–5 illustrated SVG objects with cards, connectors & micro-animations)
    if len(objs) == 1 and objs[0].quantity > 1:
        n = min(8, objs[0].quantity)
        left_n = max(1, n // 2)
        right_n = max(1, n - left_n)
        ga = VGroup(*[default_registry.build(objs[0].id, scale=0.86) for _ in range(left_n)]).arrange(np.array([1, 0, 0]), buff=0.24).move_to(np.array([-2.3, 0.25, 0]))
        gb = VGroup(*[default_registry.build(objs[0].id, scale=0.86) for _ in range(right_n)]).arrange(np.array([1, 0, 0]), buff=0.24).move_to(np.array([2.3, 0.25, 0]))
        scene.play(FadeIn(ga, lag_ratio=0.1), FadeIn(gb, lag_ratio=0.1), run_time=0.75)
        animate_combine(scene, ga, gb, center=(0.0, 0.25))
        animate_count_and_group(scene, list(ga) + list(gb), color=C_BLUE, dark_bg=dark_bg)
        animate_sparkle_burst(scene, (0.0, 0.25), color=C_AMBER, radius=1.25, run_time=0.42)
        return

    # Pad to at least 2–4 contextually rich real objects so explanations feel vivid & visual
    stage_ids = [o.id for o in objs]
    companions = _COMPANION_OBJECTS.get(concept, [])
    for cid in companions:
        if len(stage_ids) >= 4:
            break
        if cid not in stage_ids and default_registry.find_exact(cid):
            stage_ids.append(cid)

    use_cards = not rig.spec.has_ground and not dark_bg
    positions = LayoutEngine().place_row(len(stage_ids), center_y=0.16, x_span=9.4 if len(stage_ids) >= 4 else 8.8, bbox=(1.95, 1.80))
    built: list[tuple[str, Any]] = []
    float_targets: list[Any] = []
    for idx, (oid, pos) in enumerate(zip(stage_ids, positions)):
        col = accents[idx % len(accents)]
        scale = 1.25 if len(stage_ids) == 1 else (1.08 if len(stage_ids) == 2 else (0.94 if len(stage_ids) == 3 else 0.84))
        m = default_registry.build(oid, scale=scale)
        y_pos = pos[1]
        if rig.spec.has_ground and oid not in {"sun", "cloud", "bird", "airplane", "moon", "planet", "rocket"}:
            y_pos = rig.ground_y + m.height / 2.0 + 0.14
        elif oid in {"sun", "cloud", "bird", "airplane"}:
            y_pos = max(pos[1], 1.15)
        lbl_text = oid.replace("_", " ").title()
        if use_cards:
            card_obj = default_registry.build(oid, scale=scale, with_overlays=(oid not in {"balance_scale", "pendulum"}))
            if oid in {"balance_scale", "pendulum"}:
                from engine.object_registry.svg_loader import load_contextual_icon

                card_obj = load_contextual_icon(oid, height=1.15) or card_obj
            card = make_tinted_icon_card(
                card_obj,
                label=lbl_text,
                accent=col,
                fill=_tint_for_accent(col),
                width=2.18 if len(stage_ids) <= 3 else 1.88,
                height=1.95 if len(stage_ids) <= 3 else 1.72,
                dark_bg=dark_bg,
            )
            animate_appear_with_shadow(scene, card, (pos[0], y_pos), with_shadow=False, run_time=0.42)
            float_targets.append(card)
            m = card_obj
        else:
            animate_appear_with_shadow(scene, m, (pos[0], y_pos), with_shadow=not dark_bg and oid not in {"sun", "cloud", "bird", "airplane"}, run_time=0.42)
            tag = add_object_tag(m, lbl_text, col, dark_bg=dark_bg, buff=0.14)
            if oid == "cloud":
                tag.next_to(m, np.array([0, 1, 0]), buff=0.12)
            scene.play(FadeIn(tag), run_time=0.20)
            if oid not in {"car", "bus", "bicycle", "train", "rocket", "balance_scale", "pendulum"}:
                float_targets.append(m)
        if idx == 0:
            animate_sparkle_burst(scene, (pos[0], y_pos), color=col, radius=0.92, run_time=0.38)
        built.append((oid, m))

    # Connect related objects with sleek animated curved connectors or glowing data tokens
    if concept in {"computer_processing", "communication"} and len(built) >= 2:
        for i in range(len(built) - 1):
            animate_flow_tokens(scene, built[i][1].get_right(), built[i + 1][1].get_left(), count=3, color=C_BLUE, run_time=0.65)
    elif concept in {"water_cycle", "photosynthesis", "electricity", "chemistry_lab"} and len(built) >= 2:
        for i in range(len(built) - 1):
            animate_curved_connector(
                scene,
                built[i][1].get_right() + np.array([0.12, 0.25, 0]),
                built[i + 1][1].get_left() + np.array([-0.12, 0.25, 0]),
                color=accents[i % len(accents)],
                angle=0.34 if i % 2 == 0 else -0.34,
                run_time=0.50,
            )

    # Play one authentic signature animation per object type
    for oid, m in built:
        if oid == "clock":
            animate_tick_clock(scene, m, turns=0.75, run_time=1.2)
        elif oid == "balance_scale":
            animate_tip_scale(scene, m, angle_rad=0.22, run_time=0.8)
            animate_tip_scale(scene, m, angle_rad=-0.22, run_time=0.8)
        elif oid in {"thermometer", "beaker", "bottle"}:
            animate_fill_level(scene, m, factor=1.45, run_time=0.75)
        elif oid == "rocket":
            animate_launch_rocket(scene, m, dy=2.2, run_time=1.5)
        elif oid == "cloud":
            animate_rain_and_evaporate(scene, m, water_y=ground_y)
        elif oid == "gear":
            animate_rotate_gear(scene, m, turns=0.8, run_time=1.1)
        elif oid == "pendulum":
            animate_swing_pendulum(scene, m, angle_rad=0.42, run_time=1.3)
        elif oid in {"car", "bus", "bicycle", "train"}:
            animate_drive(scene, m, dx=1.6, run_time=1.05)
        elif oid in {"ball", "apple"} and concept == "gravity":
            animate_fall_and_bounce(scene, m, floor_y=ground_y, bounces=2, run_time_scale=0.85)
        elif oid in {"flower", "tree", "leaf"}:
            animate_grow(scene, m, target_scale=1.16, run_time=0.68)
        elif oid in {"sun", "bulb", "magnet", "prism", "cpu", "traffic_light"}:
            animate_pulse_glow(scene, m, color=C_AMBER, run_time=0.55)

    # Gentle idle float keeps the scene alive during reading time
    if float_targets:
        animate_idle_float(scene, float_targets[:4], amplitude=0.06, run_time=0.85)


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
    elapsed = 0.5

    beats = list(ps.caption_beats) if ps.caption_beats else chunk_caption_beats(ps.caption or ps.raw_text or "")
    target_dur = ps.estimated_duration_sec if ps.estimated_duration_sec > MIN_SCENE_DURATION_SEC else estimate_scene_duration(ps.caption or ps.raw_text or ps.title)

    pill = None
    first_cap = beats[0] if beats else _derive_fallback_caption(ps)
    if first_cap and first_cap.lower() != short_title.lower():
        pill = show_caption(scene, first_cap)
        elapsed += 0.35

    if plan and plan.supported and plan.selected_objects:
        _play_object_stage(scene, plan, rig)
        elapsed += 2.6
    else:
        _play_visual_metaphor(scene, ps, dark_bg=rig.is_dark)
        elapsed += max(2.2, 0.8 * len(_extract_short_labels(ps)))

    if ps.equations:
        eq_pill = _make_equation_pill(ps.equations[0], accent=C_BLUE)
        eq_pill.move_to(np.array([0, -2.55, 0]))
        scene.play(FadeIn(eq_pill, shift=np.array([0, 0.12, 0])), run_time=0.4)
        elapsed += 0.4

    if len(beats) >= 2:
        play_timed_caption_beats(
            scene,
            beats,
            target_duration_sec=target_dur,
            elapsed_sec=elapsed,
            previous_pill=pill,
            skip_first=pill is not None,
        )
    else:
        rem = max(1.3, min(MAX_SCENE_DURATION_SEC, target_dur) - elapsed)
        scene.wait(rem)
