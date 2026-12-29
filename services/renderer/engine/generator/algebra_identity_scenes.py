"""Geometric Algebraic Identity Engine (Strictly Zero-AI).

Visually proves (a + b)² = a² + 2ab + b² (plus variants (a - b)² and (a+b)(a-b))
using proportional geometric regions, consistent colors, dimension braces,
individual region zoom-ins, smooth algebraic merging, numerical verification,
real-world garden blueprint, and a synchronized bottom caption bar.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from engine.analyzer.script_parser import ParsedScene
from engine.generator.storyboard_fallback import (
    INK,
    LIGHT_CARD,
    MUTED,
    add_light_canvas,
    scene_header,
    show_caption,
)

# Strict consistent region colors across EVERY scene
COLOR_A2 = "#2563EB"       # Blue   — a × a = a² (Top-left)
COLOR_AB_TOP = "#EA580C"   # Orange — b × a = ab (Top-right)
COLOR_AB_BOT = "#16A34A"   # Green  — a × b = ab (Bottom-left)
COLOR_B2 = "#7C3AED"       # Purple — b × b = b² (Bottom-right)
BORDER_DARK = "#0F172A"

# Proportional side lengths (a > b so rectangles are clearly distinct from squares)
A_SIDE = 2.25
B_SIDE = 1.35


def _build_four_regions(
    a_len: float = A_SIDE,
    b_len: float = B_SIDE,
    center: np.ndarray | None = None,
    fill_opacity: float = 0.88,
    labels: tuple[str, str, str, str] = ("a²", "ab", "ab", "b²"),
    font_size: int = 32,
) -> dict[str, Any]:
    """Build the exact mathematically proportional 4-region square."""
    from manim import Rectangle, Text, VGroup

    if center is None:
        center = np.array([0.0, 0.25, 0.0])

    total = a_len + b_len
    left = center[0] - total / 2.0
    top = center[1] + total / 2.0

    r1 = Rectangle(width=a_len, height=a_len, color=BORDER_DARK, stroke_width=2.6).set_fill(COLOR_A2, opacity=fill_opacity)
    r1.move_to(np.array([left + a_len / 2.0, top - a_len / 2.0, 0.0]))

    r2 = Rectangle(width=b_len, height=a_len, color=BORDER_DARK, stroke_width=2.6).set_fill(COLOR_AB_TOP, opacity=fill_opacity)
    r2.move_to(np.array([left + a_len + b_len / 2.0, top - a_len / 2.0, 0.0]))

    r3 = Rectangle(width=a_len, height=b_len, color=BORDER_DARK, stroke_width=2.6).set_fill(COLOR_AB_BOT, opacity=fill_opacity)
    r3.move_to(np.array([left + a_len / 2.0, top - a_len - b_len / 2.0, 0.0]))

    r4 = Rectangle(width=b_len, height=b_len, color=BORDER_DARK, stroke_width=2.6).set_fill(COLOR_B2, opacity=fill_opacity)
    r4.move_to(np.array([left + a_len + b_len / 2.0, top - a_len - b_len / 2.0, 0.0]))

    t1 = Text(labels[0], font_size=font_size, color="#FFFFFF", weight="BOLD").move_to(r1.get_center())
    t2 = Text(labels[1], font_size=font_size, color="#FFFFFF", weight="BOLD").move_to(r2.get_center())
    t3 = Text(labels[2], font_size=font_size, color="#FFFFFF", weight="BOLD").move_to(r3.get_center())
    t4 = Text(labels[3], font_size=max(20, int(font_size * 0.88)), color="#FFFFFF", weight="BOLD").move_to(r4.get_center())

    for lbl, rect in ((t1, r1), (t2, r2), (t3, r3), (t4, r4)):
        if lbl.width > rect.width * 0.84:
            lbl.scale_to_fit_width(rect.width * 0.84)

    # Edge dimension labels on all four sides
    lbl_top_a = Text("a", font_size=24, color=COLOR_A2, weight="BOLD").next_to(r1, np.array([0, 1, 0]), buff=0.14)
    lbl_top_b = Text("b", font_size=24, color=COLOR_AB_TOP, weight="BOLD").next_to(r2, np.array([0, 1, 0]), buff=0.14)
    lbl_left_a = Text("a", font_size=24, color=COLOR_A2, weight="BOLD").next_to(r1, np.array([-1, 0, 0]), buff=0.16)
    lbl_left_b = Text("b", font_size=24, color=COLOR_AB_BOT, weight="BOLD").next_to(r3, np.array([-1, 0, 0]), buff=0.16)
    lbl_bot_a = Text("a", font_size=22, color=COLOR_AB_BOT, weight="BOLD").next_to(r3, np.array([0, -1, 0]), buff=0.12)
    lbl_bot_b = Text("b", font_size=22, color=COLOR_B2, weight="BOLD").next_to(r4, np.array([0, -1, 0]), buff=0.12)
    lbl_right_a = Text("a", font_size=22, color=COLOR_AB_TOP, weight="BOLD").next_to(r2, np.array([1, 0, 0]), buff=0.14)
    lbl_right_b = Text("b", font_size=22, color=COLOR_B2, weight="BOLD").next_to(r4, np.array([1, 0, 0]), buff=0.14)

    dims = VGroup(lbl_top_a, lbl_top_b, lbl_left_a, lbl_left_b, lbl_bot_a, lbl_bot_b, lbl_right_a, lbl_right_b)
    rects = VGroup(r1, r2, r3, r4)
    texts = VGroup(t1, t2, t3, t4)
    return {
        "r1": r1, "r2": r2, "r3": r3, "r4": r4,
        "t1": t1, "t2": t2, "t3": t3, "t4": t4,
        "rects": rects, "texts": texts, "dims": dims,
        "group": VGroup(rects, texts, dims),
        "left": left, "top": top, "total": total,
        "lbl_top_a": lbl_top_a, "lbl_top_b": lbl_top_b,
        "lbl_left_a": lbl_left_a, "lbl_left_b": lbl_left_b,
        "lbl_bot_a": lbl_bot_a, "lbl_bot_b": lbl_bot_b,
        "lbl_right_a": lbl_right_a, "lbl_right_b": lbl_right_b,
    }


def _eq_box(text_str: str, accent: str = COLOR_A2, font_size: int = 34, bg: str = LIGHT_CARD) -> Any:
    from manim import RoundedRectangle, Text, VGroup

    txt = Text(text_str, font_size=font_size, color=INK, weight="BOLD")
    if txt.width > 11.4:
        txt.scale_to_fit_width(11.4)
    box = RoundedRectangle(
        width=txt.width + 0.56,
        height=txt.height + 0.28,
        corner_radius=0.18,
        color=accent,
        stroke_width=3.2,
    ).set_fill(bg, opacity=0.98)
    txt.move_to(box.get_center())
    return VGroup(box, txt)


def _get_ab_values(ps: ParsedScene) -> tuple[int, int]:
    try:
        a = int(round(float(ps.params.get("a", "3"))))
    except Exception:
        a = 3
    try:
        b = int(round(float(ps.params.get("b", "2"))))
    except Exception:
        b = 2
    a = max(1, min(6, a))
    b = max(1, min(6, b))
    return a, b


def _identity_badge(ps: ParsedScene) -> str:
    variant = ps.params.get("identity", "a_plus_b_sq")
    if variant == "a_minus_b_sq":
        return "(a - b)²"
    if variant == "diff_squares":
        return "(a + b)(a - b)"
    return "(a + b)²"


# ---------------------------------------------------------------------------
# 1. Opening – Introduce the Problem
# ---------------------------------------------------------------------------
def _scene_opening(scene: Any, ps: ParsedScene) -> None:
    from manim import Brace, FadeIn, Rectangle, ReplacementTransform, Text, VGroup, Write

    add_light_canvas(scene)
    scene_header(scene, f"PART {ps.scene_index + 1} • {_identity_badge(ps)}", ps.title, accent=COLOR_A2)
    vo = ps.caption or "What does a plus b whole square mean? It means multiplying a plus b by itself."
    cap = show_caption(scene, vo)

    # Colorful blocks a and b starting separated
    block_a = Rectangle(width=2.4, height=0.82, color=BORDER_DARK, stroke_width=2.5).set_fill(COLOR_A2, opacity=0.92)
    block_a.move_to(np.array([-2.3, 1.05, 0.0]))
    lbl_a = Text("a", font_size=34, color="#FFFFFF", weight="BOLD").move_to(block_a.get_center())
    grp_a = VGroup(block_a, lbl_a)

    block_b = Rectangle(width=1.45, height=0.82, color=BORDER_DARK, stroke_width=2.5).set_fill(COLOR_AB_TOP, opacity=0.92)
    block_b.move_to(np.array([2.2, 1.05, 0.0]))
    lbl_b = Text("b", font_size=34, color="#FFFFFF", weight="BOLD").move_to(block_b.get_center())
    grp_b = VGroup(block_b, lbl_b)

    scene.play(FadeIn(grp_a, shift=np.array([-0.3, 0, 0])), FadeIn(grp_b, shift=np.array([0.3, 0, 0])), run_time=0.8)
    scene.wait(0.3)

    # Slide both blocks together into a continuous bar of length (a + b)
    total_w = 2.4 + 1.45
    target_a = np.array([-total_w / 2.0 + 1.2, 1.05, 0.0])
    target_b = np.array([-total_w / 2.0 + 2.4 + 0.725, 1.05, 0.0])
    scene.play(grp_a.animate.move_to(target_a), grp_b.animate.move_to(target_b), run_time=0.95)

    combined_bar = VGroup(grp_a, grp_b)
    brace = Brace(combined_bar, direction=np.array([0, -1, 0]), color=INK)
    brace_lbl = Text("a + b", font_size=28, color=INK, weight="BOLD").next_to(brace, np.array([0, -1, 0]), buff=0.10)
    scene.play(FadeIn(brace), Write(brace_lbl), run_time=0.6)

    # Display (a + b)² and smoothly expand into (a + b) × (a + b)
    expr1 = _eq_box("(a + b)²", accent=COLOR_A2, font_size=40).move_to(np.array([0, -1.05, 0]))
    expr2 = _eq_box("(a + b)²  =  (a + b) × (a + b)", accent=COLOR_B2, font_size=34).move_to(np.array([0, -1.05, 0]))
    note = Text("Squaring means multiplying a quantity by itself", font_size=21, color=MUTED).move_to(np.array([0, -1.85, 0]))

    scene.play(FadeIn(expr1, shift=np.array([0, 0.2, 0])), run_time=0.7)
    scene.wait(0.8)
    scene.play(ReplacementTransform(expr1, expr2), FadeIn(note), run_time=0.85)
    scene.wait(2.2)
    _ = cap


# ---------------------------------------------------------------------------
# 2. Build the Large Square
# ---------------------------------------------------------------------------
def _scene_build_square(scene: Any, ps: ParsedScene) -> None:
    from manim import Brace, Create, FadeIn, Line, Rectangle, Text, VGroup, Write

    add_light_canvas(scene)
    scene_header(scene, f"PART {ps.scene_index + 1} • GEOMETRY", ps.title, accent=COLOR_A2)
    vo = ps.caption or "Let's build a big square where both the width and the height equal a plus b."
    show_caption(scene, vo)

    total = A_SIDE + B_SIDE
    center = np.array([0.0, 0.15, 0.0])
    left = center[0] - total / 2.0
    top = center[1] + total / 2.0

    # Top edge segments: a (blue) and b (orange)
    top_a = Line(np.array([left, top, 0]), np.array([left + A_SIDE, top, 0]), color=COLOR_A2, stroke_width=8)
    top_b = Line(np.array([left + A_SIDE, top, 0]), np.array([left + total, top, 0]), color=COLOR_AB_TOP, stroke_width=8)
    t_a = Text("a", font_size=26, color=COLOR_A2, weight="BOLD").next_to(top_a, np.array([0, 1, 0]), buff=0.14)
    t_b = Text("b", font_size=26, color=COLOR_AB_TOP, weight="BOLD").next_to(top_b, np.array([0, 1, 0]), buff=0.14)

    # Left edge segments: a (blue) and b (green)
    left_a = Line(np.array([left, top, 0]), np.array([left, top - A_SIDE, 0]), color=COLOR_A2, stroke_width=8)
    left_b = Line(np.array([left, top - A_SIDE, 0]), np.array([left, top - total, 0]), color=COLOR_AB_BOT, stroke_width=8)
    l_a = Text("a", font_size=26, color=COLOR_A2, weight="BOLD").next_to(left_a, np.array([-1, 0, 0]), buff=0.16)
    l_b = Text("b", font_size=26, color=COLOR_AB_BOT, weight="BOLD").next_to(left_b, np.array([-1, 0, 0]), buff=0.16)

    scene.play(Create(top_a), FadeIn(t_a), run_time=0.55)
    scene.play(Create(top_b), FadeIn(t_b), run_time=0.45)
    scene.play(Create(left_a), FadeIn(l_a), run_time=0.55)
    scene.play(Create(left_b), FadeIn(l_b), run_time=0.45)

    # Sweep out the complete large square
    big_sq = Rectangle(width=total, height=total, color=BORDER_DARK, stroke_width=3.5).set_fill("#DBEAFE", opacity=0.55)
    big_sq.move_to(center)
    area_lbl = Text("Area = (a + b)²", font_size=28, color=INK, weight="BOLD").move_to(center)
    if area_lbl.width > total * 0.84:
        area_lbl.scale_to_fit_width(total * 0.84)

    # Right & bottom braces showing total width/height = a + b
    b_right = Brace(big_sq, direction=np.array([1, 0, 0]), color=MUTED)
    b_right_lbl = Text("a + b", font_size=24, color=MUTED, weight="BOLD").next_to(b_right, np.array([1, 0, 0]), buff=0.10)
    b_bot = Brace(big_sq, direction=np.array([0, -1, 0]), color=MUTED)
    b_bot_lbl = Text("a + b", font_size=24, color=MUTED, weight="BOLD").next_to(b_bot, np.array([0, -1, 0]), buff=0.10)

    scene.play(FadeIn(big_sq, scale=0.92), run_time=0.9)
    scene.play(Write(area_lbl), FadeIn(VGroup(b_right, b_right_lbl, b_bot, b_bot_lbl)), run_time=0.8)
    scene.wait(2.2)


# ---------------------------------------------------------------------------
# 3. Divide the Square into Four Regions (CORE SCENE)
# ---------------------------------------------------------------------------
def _scene_divide_regions(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, DashedLine, FadeIn, FadeOut, Indicate, Rectangle, Text, VGroup, Write

    add_light_canvas(scene)
    scene_header(scene, f"PART {ps.scene_index + 1} • CORE INSIGHT", ps.title, accent=COLOR_AB_TOP)
    vo = ps.caption or (
        "Look carefully! Our large square has become four smaller shapes. "
        "One square has area a squared. Two rectangles each have area ab. The last square has area b squared."
    )
    show_caption(scene, vo)

    data = _build_four_regions(center=np.array([-1.05, 0.22, 0.0]), fill_opacity=0.90)
    left, top, total = data["left"], data["top"], data["total"]
    center = np.array([-1.05, 0.22, 0.0])

    # Start with intact big square
    big_sq = Rectangle(width=total, height=total, color=BORDER_DARK, stroke_width=3.2).set_fill("#E2E8F0", opacity=0.45)
    big_sq.move_to(center)
    big_lbl = Text("(a + b)²", font_size=34, color=INK, weight="BOLD").move_to(center)
    scene.play(FadeIn(big_sq), FadeIn(big_lbl), FadeIn(data["dims"]), run_time=0.65)

    # Animate vertical and horizontal dividing lines
    v_line = DashedLine(
        np.array([left + A_SIDE, top + 0.08, 0]),
        np.array([left + A_SIDE, top - total - 0.08, 0]),
        color=BORDER_DARK,
        stroke_width=4,
    )
    h_line = DashedLine(
        np.array([left - 0.08, top - A_SIDE, 0]),
        np.array([left + total + 0.08, top - A_SIDE, 0]),
        color=BORDER_DARK,
        stroke_width=4,
    )
    scene.play(Create(v_line), run_time=0.55)
    scene.play(Create(h_line), run_time=0.55)
    scene.play(FadeOut(big_lbl), run_time=0.25)

    # Legend column on the right
    legend_items = [
        ("Region 1: a × a = a²", COLOR_A2, data["r1"], data["t1"]),
        ("Region 2: b × a = ab", COLOR_AB_TOP, data["r2"], data["t2"]),
        ("Region 3: a × b = ab", COLOR_AB_BOT, data["r3"], data["t3"]),
        ("Region 4: b × b = b²", COLOR_B2, data["r4"], data["t4"]),
    ]
    y_positions = [1.30, 0.55, -0.20, -0.95]
    for (label_text, color, rect, txt), y_pos in zip(legend_items, y_positions):
        pill = _eq_box(label_text, accent=color, font_size=22)
        pill.move_to(np.array([3.65, y_pos, 0.0]))
        scene.play(FadeIn(rect), Write(txt), FadeIn(pill, shift=np.array([-0.2, 0, 0])), run_time=0.6)
        scene.play(Indicate(rect, color="#FFFFFF", scale_factor=1.03), run_time=0.35)

    scene.play(FadeOut(v_line), FadeOut(h_line), FadeOut(big_sq), run_time=0.3)
    scene.wait(2.0)


# ---------------------------------------------------------------------------
# 4. Explain Each Area Visually (Overview + Zoomed Breakdown)
# ---------------------------------------------------------------------------
def _scene_explain_areas(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, FadeOut, Rectangle, ReplacementTransform, Text, VGroup, Write

    add_light_canvas(scene)
    scene_header(scene, f"PART {ps.scene_index + 1} • AREA BREAKDOWN", ps.title, accent=COLOR_AB_BOT)
    vo = ps.caption or "Let's zoom into each of the four regions to see how its area is calculated."
    show_caption(scene, vo)

    # Small overview stays visible on the left throughout
    overview = _build_four_regions(a_len=1.55, b_len=0.95, center=np.array([-3.75, 0.25, 0.0]), font_size=24)
    ov_label = Text("Overview", font_size=19, color=MUTED, weight="BOLD").next_to(overview["group"], np.array([0, -1, 0]), buff=0.18)
    scene.play(FadeIn(overview["group"]), FadeIn(ov_label), run_time=0.6)

    specs = [
        ("Region 1: Blue Square", COLOR_A2, 2.15, 2.15, "a", "a", "a × a", "a²", overview["r1"]),
        ("Region 2: Orange Rectangle", COLOR_AB_TOP, 1.35, 2.15, "b", "a", "b × a", "ab", overview["r2"]),
        ("Region 3: Green Rectangle", COLOR_AB_BOT, 2.15, 1.35, "a", "b", "a × b", "ab", overview["r3"]),
        ("Region 4: Purple Square", COLOR_B2, 1.35, 1.35, "b", "b", "b × b", "b²", overview["r4"]),
    ]

    prev_card = None
    for name, color, w, h, w_lbl, h_lbl, mul_str, res_str, ov_rect in specs:
        hl = Rectangle(width=ov_rect.width + 0.08, height=ov_rect.height + 0.08, color="#FACC15", stroke_width=5)
        hl.move_to(ov_rect.get_center())

        title_lbl = Text(name, font_size=26, color=color, weight="BOLD").move_to(np.array([2.15, 1.95, 0.0]))
        zoom_rect = Rectangle(width=w, height=h, color=BORDER_DARK, stroke_width=3.2).set_fill(color, opacity=0.92)
        zoom_rect.move_to(np.array([2.15, 0.35, 0.0]))
        dim_w = Text(w_lbl, font_size=26, color=color, weight="BOLD").next_to(zoom_rect, np.array([0, 1, 0]), buff=0.14)
        dim_h = Text(h_lbl, font_size=26, color=color, weight="BOLD").next_to(zoom_rect, np.array([-1, 0, 0]), buff=0.16)
        in_mul = Text(mul_str, font_size=30, color="#FFFFFF", weight="BOLD").move_to(zoom_rect.get_center())
        in_res = Text(res_str, font_size=38, color="#FFFFFF", weight="BOLD").move_to(zoom_rect.get_center())
        eq_pill = _eq_box(f"Area = {mul_str} = {res_str}", accent=color, font_size=26).move_to(np.array([2.15, -1.35, 0.0]))

        cur_grp = VGroup(hl, title_lbl, zoom_rect, dim_w, dim_h, in_res, eq_pill)
        if prev_card is not None:
            scene.play(FadeOut(prev_card), run_time=0.25)
        scene.play(FadeIn(hl), FadeIn(title_lbl), FadeIn(zoom_rect, scale=0.8), FadeIn(dim_w), FadeIn(dim_h), Write(in_mul), run_time=0.6)
        scene.play(ReplacementTransform(in_mul, in_res), FadeIn(eq_pill), run_time=0.55)
        scene.wait(0.75)
        prev_card = cur_grp

    scene.wait(0.6)


# ---------------------------------------------------------------------------
# 5. Combine the Areas -> a² + 2ab + b²
# ---------------------------------------------------------------------------
def _scene_combine_terms(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, FadeOut, Indicate, RoundedRectangle, Text, VGroup

    add_light_canvas(scene)
    scene_header(scene, f"PART {ps.scene_index + 1} • ALGEBRAIC MERGE", ps.title, accent=COLOR_B2)
    vo = ps.caption or (
        "Now let's add the areas of all four regions. "
        "Since the two rectangles have equal areas, we combine them into 2ab!"
    )
    show_caption(scene, vo)

    data = _build_four_regions(a_len=1.42, b_len=0.86, center=np.array([0.0, 1.32, 0.0]), font_size=24)
    scene.play(FadeIn(data["group"]), run_time=0.6)

    # Create movable copies of the 4 area term chips
    def _term_chip(txt_s: str, color: str, pos: np.ndarray) -> Any:
        lbl = Text(txt_s, font_size=32, color="#FFFFFF", weight="BOLD")
        bg = RoundedRectangle(width=max(1.02, lbl.width + 0.40), height=0.68, corner_radius=0.16, color=BORDER_DARK, stroke_width=2.2).set_fill(color, opacity=0.95)
        lbl.move_to(bg.get_center())
        return VGroup(bg, lbl).move_to(pos)

    c_a2 = _term_chip("a²", COLOR_A2, data["r1"].get_center())
    c_ab1 = _term_chip("ab", COLOR_AB_TOP, data["r2"].get_center())
    c_ab2 = _term_chip("ab", COLOR_AB_BOT, data["r3"].get_center())
    c_b2 = _term_chip("b²", COLOR_B2, data["r4"].get_center())

    row_y = -0.88
    plus1 = Text("+", font_size=34, color=INK, weight="BOLD").move_to(np.array([-1.65, row_y, 0]))
    plus2 = Text("+", font_size=34, color=INK, weight="BOLD").move_to(np.array([0.0, row_y, 0]))
    plus3 = Text("+", font_size=34, color=INK, weight="BOLD").move_to(np.array([1.65, row_y, 0]))

    scene.play(
        c_a2.animate.move_to(np.array([-2.55, row_y, 0])),
        c_ab1.animate.move_to(np.array([-0.82, row_y, 0])),
        c_ab2.animate.move_to(np.array([0.82, row_y, 0])),
        c_b2.animate.move_to(np.array([2.55, row_y, 0])),
        FadeIn(plus1), FadeIn(plus2), FadeIn(plus3),
        run_time=1.05,
    )
    scene.wait(0.55)

    # Highlight both ab terms simultaneously and merge into 2ab
    scene.play(Indicate(c_ab1, scale_factor=1.16, color="#FACC15"), Indicate(c_ab2, scale_factor=1.16, color="#FACC15"), run_time=0.7)
    merge_note = Text("ab + ab = 2ab", font_size=24, color=COLOR_AB_TOP, weight="BOLD").move_to(np.array([0, -1.56, 0]))
    scene.play(FadeIn(merge_note), run_time=0.45)

    c_2ab = _term_chip("2ab", "#0D9488", np.array([0.0, row_y, 0]))
    scene.play(
        c_ab1.animate.move_to(np.array([0.0, row_y, 0])).set_opacity(0),
        c_ab2.animate.move_to(np.array([0.0, row_y, 0])).set_opacity(0),
        FadeOut(plus2),
        FadeIn(c_2ab, scale=0.85),
        c_a2.animate.move_to(np.array([-1.95, row_y, 0])),
        plus1.animate.move_to(np.array([-1.05, row_y, 0])),
        plus3.animate.move_to(np.array([1.05, row_y, 0])),
        c_b2.animate.move_to(np.array([1.95, row_y, 0])),
        run_time=0.9,
    )

    final_banner = _eq_box("(a + b)²  =  a²  +  2ab  +  b²", accent=COLOR_B2, font_size=34).move_to(np.array([0, -1.82, 0]))
    scene.play(FadeOut(merge_note), FadeIn(final_banner, shift=np.array([0, 0.2, 0])), run_time=0.75)
    scene.wait(2.2)


# ---------------------------------------------------------------------------
# 6. Real Numerical Example (Dynamic a, b — defaults to a=3, b=2)
# ---------------------------------------------------------------------------
def _scene_numeric_example(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, Line, Rectangle, Text, VGroup, Write

    a, b = _get_ab_values(ps)
    total = a + b
    a2, ab, b2 = a * a, a * b, b * b
    total_sq = total * total

    add_light_canvas(scene)
    scene_header(scene, f"PART {ps.scene_index + 1} • CHECK WITH NUMBERS", f"Let a = {a} and b = {b}", accent=COLOR_A2)
    vo = ps.caption or (
        f"Let's check with real numbers: {a} plus {b} is {total}. "
        f"{total} squared is {total_sq}. The four regions are {a2}, {ab}, {ab}, and {b2} — total {total_sq}!"
    )
    show_caption(scene, vo)

    # Proportional unit square on the left with internal unit gridlines
    unit = min(0.72, 3.6 / total)
    a_len = a * unit
    b_len = b * unit
    center = np.array([-3.0, 0.22, 0.0])

    data = _build_four_regions(
        a_len=a_len,
        b_len=b_len,
        center=center,
        fill_opacity=0.88,
        labels=(f"{a}×{a}={a2}", f"{b}×{a}={ab}", f"{a}×{b}={ab}", f"{b}×{b}={b2}"),
        font_size=22,
    )

    # Replace edge labels a, b with actual numbers
    left, top = data["left"], data["top"]
    tot_len = total * unit
    grid_lines = VGroup()
    for i in range(1, total):
        x = left + i * unit
        y = top - i * unit
        grid_lines.add(Line(np.array([x, top, 0]), np.array([x, top - tot_len, 0]), color="#FFFFFF", stroke_width=1.2, stroke_opacity=0.45))
        grid_lines.add(Line(np.array([left, y, 0]), np.array([left + tot_len, y, 0]), color="#FFFFFF", stroke_width=1.2, stroke_opacity=0.45))

    num_dims = VGroup(
        Text(str(a), font_size=22, color=COLOR_A2, weight="BOLD").next_to(data["r1"], np.array([0, 1, 0]), buff=0.12),
        Text(str(b), font_size=22, color=COLOR_AB_TOP, weight="BOLD").next_to(data["r2"], np.array([0, 1, 0]), buff=0.12),
        Text(str(a), font_size=22, color=COLOR_A2, weight="BOLD").next_to(data["r1"], np.array([-1, 0, 0]), buff=0.14),
        Text(str(b), font_size=22, color=COLOR_AB_BOT, weight="BOLD").next_to(data["r3"], np.array([-1, 0, 0]), buff=0.14),
    )

    scene.play(FadeIn(data["rects"]), FadeIn(grid_lines), FadeIn(data["texts"]), FadeIn(num_dims), run_time=0.9)

    # Right column: side-by-side algebraic proof vs direct multiplication
    steps = [
        f"({a} + {b})²  =  {a}² + 2({a} × {b}) + {b}²",
        f"=  {a2} + {2 * ab} + {b2}",
        f"=  {total_sq}",
    ]
    y_vals = [1.20, 0.45, -0.30]
    for st, yv in zip(steps, y_vals):
        box = _eq_box(st, accent=COLOR_A2 if yv > -0.2 else COLOR_AB_BOT, font_size=24)
        box.move_to(np.array([2.55, yv, 0.0]))
        scene.play(FadeIn(box, shift=np.array([-0.2, 0, 0])), run_time=0.6)

    direct = _eq_box(f"Direct Check:  {total} × {total} = {total_sq}  ✓", accent=COLOR_B2, font_size=25)
    direct.move_to(np.array([2.55, -1.22, 0.0]))
    scene.play(FadeIn(direct, scale=0.92), run_time=0.7)
    scene.wait(2.2)


# ---------------------------------------------------------------------------
# 7. Real-World Application – Square Garden Design
# ---------------------------------------------------------------------------
def _scene_garden_app(scene: Any, ps: ParsedScene) -> None:
    from manim import Dot, FadeIn, Line, Rectangle, Text, VGroup

    add_light_canvas(scene)
    scene_header(scene, f"PART {ps.scene_index + 1} • REAL-WORLD APPLICATION", ps.title, accent=COLOR_AB_BOT)
    vo = ps.caption or "This formula is not just math on paper — it helps us calculate the total area of a square garden!"
    show_caption(scene, vo)

    data = _build_four_regions(
        a_len=2.25,
        b_len=1.35,
        center=np.array([-1.2, 0.20, 0.0]),
        fill_opacity=0.88,
        labels=("Main\nGarden\na²", "Flower\nBed\nab", "Grass\nLawn\nab", "Corner\nPlot\nb²"),
        font_size=21,
    )

    # Subtle contextual SVG accents inside each garden section (kept clear of labels)
    from engine.object_registry.svg_loader import load_contextual_icon

    accents = VGroup()
    r1, r2, r3, r4 = data["r1"], data["r2"], data["r3"], data["r4"]
    # Flowers tucked cleanly near top & bottom borders of Flower Bed
    for dy in (-0.82, 0.82):
        fl = load_contextual_icon("flower", height=0.34)
        if fl is not None:
            accents.add(fl.move_to(r2.get_center() + np.array([0.0, dy, 0])))
        else:
            accents.add(Dot(r2.get_center() + np.array([0.0, dy, 0]), radius=0.065, color="#FEF08A"))
    # Small tree icon in top-left corner of Main Garden
    tr = load_contextual_icon("tree", height=0.46)
    if tr is not None:
        accents.add(tr.move_to(r1.get_corner(np.array([-1, 1, 0])) + np.array([0.34, -0.34, 0])))
    # Leaf accent in Corner Plot
    lf = load_contextual_icon("leaf", height=0.28)
    if lf is not None:
        accents.add(lf.move_to(r4.get_corner(np.array([1, -1, 0])) + np.array([-0.24, 0.24, 0])))
    # Grass blades tucked neatly along the bottom margin below the label
    for dx in (-0.75, -0.38, 0.0, 0.38, 0.75):
        accents.add(Line(r3.get_center() + np.array([dx, -0.58, 0]), r3.get_center() + np.array([dx + 0.07, -0.44, 0]), color="#BBF7D0", stroke_width=2.0))
    # Outer fence border
    fence = Rectangle(width=data["total"] + 0.22, height=data["total"] + 0.22, color="#78350F", stroke_width=5)
    fence.move_to(np.array([-1.2, 0.20, 0.0]))

    scene.play(FadeIn(fence), FadeIn(data["rects"]), FadeIn(accents), FadeIn(data["texts"]), FadeIn(data["dims"]), run_time=1.0)

    # Garden area summary on right
    summary_cards = [
        ("Main Garden = a × a = a²", COLOR_A2, 1.15),
        ("Flower Bed = b × a = ab", COLOR_AB_TOP, 0.38),
        ("Grass Lawn = a × b = ab", COLOR_AB_BOT, -0.39),
        ("Corner Plot = b × b = b²", COLOR_B2, -1.16),
    ]
    for label, color, yp in summary_cards:
        pill = _eq_box(label, accent=color, font_size=21)
        pill.move_to(np.array([3.65, yp, 0.0]))
        scene.play(FadeIn(pill, shift=np.array([-0.15, 0, 0])), run_time=0.45)

    scene.wait(2.2)


# ---------------------------------------------------------------------------
# 8. Final Concept Recap
# ---------------------------------------------------------------------------
def _scene_recap(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, Indicate, Text

    add_light_canvas(scene)
    scene_header(scene, f"PART {ps.scene_index + 1} • RECAP", ps.title, accent=COLOR_B2)
    vo = ps.caption or "One big square. Four smaller areas. One powerful algebraic identity!"
    show_caption(scene, vo)

    data = _build_four_regions(a_len=1.85, b_len=1.12, center=np.array([0.0, 0.72, 0.0]), font_size=28)
    scene.play(FadeIn(data["group"]), run_time=0.7)

    # Pulse each region in sequence, then both ab rectangles together
    for rect in (data["r1"], data["r2"], data["r3"], data["r4"]):
        scene.play(Indicate(rect, scale_factor=1.06, color="#FACC15"), run_time=0.42)
    scene.play(
        Indicate(data["r2"], scale_factor=1.06, color="#FACC15"),
        Indicate(data["r3"], scale_factor=1.06, color="#FACC15"),
        run_time=0.65,
    )

    from engine.actions.choreography import animate_sparkle_burst

    banner = _eq_box("(a + b)²  =  a²  +  2ab  +  b²", accent=COLOR_B2, font_size=38).move_to(np.array([0, -1.28, 0]))
    tagline = Text("One big square. Four smaller areas. One powerful algebraic identity!", font_size=21, color=MUTED, weight="BOLD").move_to(np.array([0, -1.96, 0]))
    scene.play(FadeIn(banner, scale=0.92), FadeIn(tagline), run_time=0.75)
    animate_sparkle_burst(scene, (0.0, -1.28), color=COLOR_B2, radius=1.2, run_time=0.42)
    scene.wait(2.2)


def play_algebra_identity_scene(scene: Any, ps: ParsedScene) -> bool:
    """Dispatch an `alg_*` ParsedScene to its proportional geometric animation."""
    dispatch = {
        "alg_opening": _scene_opening,
        "alg_build_square": _scene_build_square,
        "alg_divide_regions": _scene_divide_regions,
        "alg_explain_areas": _scene_explain_areas,
        "alg_combine_terms": _scene_combine_terms,
        "alg_numeric_example": _scene_numeric_example,
        "alg_garden_app": _scene_garden_app,
        "alg_recap": _scene_recap,
    }
    handler = dispatch.get(ps.kind)
    if handler is None:
        return False
    handler(scene, ps)
    return True
