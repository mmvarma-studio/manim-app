"""Reusable, NumPy-verified Manim Matrix & multi-scene educational animations.

Zero AI / zero LLMs: renders clean, continuous, 3Blue1Brown-style educational
scenes for all 16 Matrices chapters plus generic multi-scene scripts.
"""

from __future__ import annotations

import math
import random
from typing import Any

import numpy as np

from engine.analyzer.script_parser import ParsedScene

BG_COLOR = "#0F172A"
COLOR_A = "#3B82F6"
COLOR_B = "#22C55E"
COLOR_C = "#EF4444"
COLOR_ROW = "#38BDF8"
COLOR_COL = "#A855F7"
COLOR_GOLD = "#EAB308"
COLOR_TEXT = "#F8FAFC"
COLOR_MUTED = "#94A3B8"


def _add_grid(scene: Any) -> None:
    from manim import NumberPlane

    grid = NumberPlane(
        x_range=[-7, 7, 1],
        y_range=[-4, 4, 1],
        background_line_style={"stroke_color": "#1E293B", "stroke_width": 1, "stroke_opacity": 0.42},
        axis_config={"stroke_opacity": 0.0},
    )
    scene.add(grid)


def _header(scene: Any, label: str, title_text: str, accent: str = COLOR_A) -> Any:
    from manim import Create, FadeIn, Line, Text, VGroup, Write

    badge = Text(label.upper(), font_size=18, color=accent).to_edge(np.array([0, 1, 0]), buff=0.22)
    title = Text(title_text, font_size=34, color=COLOR_TEXT)
    if title.width > 12.2:
        title.scale_to_fit_width(12.2)
    title.next_to(badge, np.array([0, -1, 0]), buff=0.12)
    line = Line(np.array([-3.2, 0, 0]), np.array([3.2, 0, 0]), color=accent, stroke_width=3)
    line.next_to(title, np.array([0, -1, 0]), buff=0.1)
    grp = VGroup(badge, title, line)
    scene.play(FadeIn(badge), Write(title), Create(line), run_time=0.85)
    return grp


def _build_bracket_matrix(
    rows: list[list[str]],
    *,
    color: str = COLOR_TEXT,
    bracket_color: str = COLOR_A,
    cell_w: float = 0.95,
    cell_h: float = 0.72,
    font_size: int = 34,
) -> tuple[Any, list[list[Any]], Any]:
    """Build a crisp aligned Manim matrix with geometric square brackets.

    Returns (full_group, entry_grid[r][c], brackets_group).
    """
    from manim import Line, Text, VGroup

    n_rows = len(rows)
    n_cols = len(rows[0]) if rows else 0
    grid_entries: list[list[Any]] = []
    all_entries = VGroup()

    total_w = n_cols * cell_w
    total_h = n_rows * cell_h

    for r in range(n_rows):
        row_mobs: list[Any] = []
        for c in range(n_cols):
            x = -total_w / 2.0 + (c + 0.5) * cell_w
            y = total_h / 2.0 - (r + 0.5) * cell_h
            mob = Text(str(rows[r][c]), font_size=font_size, color=color)
            if mob.width > cell_w * 0.85:
                mob.scale_to_fit_width(cell_w * 0.85)
            mob.move_to(np.array([x, y, 0.0]))
            row_mobs.append(mob)
            all_entries.add(mob)
        grid_entries.append(row_mobs)

    pad_x = total_w / 2.0 + 0.18
    pad_y = total_h / 2.0 + 0.16
    tick = 0.22

    left_b = VGroup(
        Line(np.array([-pad_x + tick, pad_y, 0]), np.array([-pad_x, pad_y, 0]), color=bracket_color, stroke_width=4),
        Line(np.array([-pad_x, pad_y, 0]), np.array([-pad_x, -pad_y, 0]), color=bracket_color, stroke_width=4),
        Line(np.array([-pad_x, -pad_y, 0]), np.array([-pad_x + tick, -pad_y, 0]), color=bracket_color, stroke_width=4),
    )
    right_b = VGroup(
        Line(np.array([pad_x - tick, pad_y, 0]), np.array([pad_x, pad_y, 0]), color=bracket_color, stroke_width=4),
        Line(np.array([pad_x, pad_y, 0]), np.array([pad_x, -pad_y, 0]), color=bracket_color, stroke_width=4),
        Line(np.array([pad_x, -pad_y, 0]), np.array([pad_x - tick, -pad_y, 0]), color=bracket_color, stroke_width=4),
    )
    brackets = VGroup(left_b, right_b)
    return VGroup(brackets, all_entries), grid_entries, brackets


def _to_numeric_matrix(rows: list[list[str]]) -> np.ndarray | None:
    try:
        return np.array([[int(float(v)) for v in r] for r in rows], dtype=int)
    except Exception:
        return None


def _fmt_num_rows(arr: np.ndarray) -> list[list[str]]:
    return [[str(int(v)) for v in row] for row in arr.tolist()]


def _pick_matrix(ps: ParsedScene, idx: int, default_rows: list[list[str]]) -> list[list[str]]:
    if idx < len(ps.matrices):
        m = ps.matrices[idx].rows
        if _to_numeric_matrix(m) is not None or (m and m[0]):
            return m
    return default_rows


def _highlight_row_rect(grid: list[list[Any]], r: int, color: str) -> Any:
    from manim import RoundedRectangle, VGroup

    grp = VGroup(*grid[r])
    return RoundedRectangle(
        width=grp.width + 0.55,
        height=grp.height + 0.34,
        corner_radius=0.14,
        color=color,
        stroke_width=3,
    ).set_fill(color, opacity=0.18).move_to(grp.get_center())


def _highlight_col_rect(grid: list[list[Any]], c: int, color: str) -> Any:
    from manim import RoundedRectangle, VGroup

    grp = VGroup(*[grid[r][c] for r in range(len(grid))])
    return RoundedRectangle(
        width=grp.width + 0.42,
        height=grp.height + 0.4,
        corner_radius=0.14,
        color=color,
        stroke_width=3,
    ).set_fill(color, opacity=0.18).move_to(grp.get_center())


def _scene_intro(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, FadeOut, Text, VGroup, Write

    _header(scene, "Scene 1 · Introduction", "What Are Matrices?", COLOR_A)

    nums = ["1", "2", "3", "4", "5", "6"]
    rng = random.Random(42)
    scattered = VGroup()
    for val in nums:
        mob = Text(val, font_size=44, color=COLOR_TEXT)
        mob.move_to(np.array([rng.uniform(-4.5, 4.5), rng.uniform(-1.3, 1.3), 0]))
        scattered.add(mob)
    scene.play(FadeIn(scattered, lag_ratio=0.12), run_time=1.0)
    scene.wait(0.4)

    mat_grp, grid, brackets = _build_bracket_matrix([["1", "2", "3"], ["4", "5", "6"]], bracket_color=COLOR_A, cell_w=1.15, cell_h=0.95, font_size=44)
    mat_grp.move_to(np.array([0, 0.35, 0]))
    targets = [grid[r][c] for r in range(2) for c in range(3)]
    scene.play(
        *[mob.animate.move_to(t.get_center()) for mob, t in zip(scattered, targets)],
        run_time=1.2,
    )
    scene.play(Create(brackets), run_time=0.6)

    defn = Text(
        "A matrix is a rectangular array of numbers arranged in rows & columns.",
        font_size=24,
        color=COLOR_GOLD,
    ).move_to(np.array([0, -1.35, 0]))
    apps = VGroup(*[
        Text(tag, font_size=20, color=COLOR_ROW)
        for tag in ("Math", "Computer Graphics", "Engineering", "Physics", "Data Science")
    ]).arrange(np.array([1, 0, 0]), buff=0.55).move_to(np.array([0, -2.35, 0]))
    scene.play(Write(defn), run_time=0.9)
    scene.play(FadeIn(apps, lag_ratio=0.12), run_time=0.8)
    scene.wait(1.0)
    scene.play(FadeOut(VGroup(scattered, brackets, defn, apps)), run_time=0.35)


def _scene_rows_cols(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, FadeOut, Text, Write

    _header(scene, "Scene 2 · Structure", "Understanding Rows & Columns", COLOR_ROW)
    rows = _pick_matrix(ps, 0, [["1", "2", "3"], ["4", "5", "6"]])
    mat_grp, grid, _ = _build_bracket_matrix(rows, bracket_color=COLOR_A, cell_w=1.2, cell_h=0.95, font_size=42)
    mat_grp.move_to(np.array([0, 0.35, 0]))
    name_lbl = Text("A =", font_size=40, color=COLOR_A).next_to(mat_grp, np.array([-1, 0, 0]), buff=0.35)
    scene.play(Write(name_lbl), Create(mat_grp), run_time=1.0)

    info = Text("", font_size=26, color=COLOR_TEXT).move_to(np.array([0, -1.75, 0]))
    for r in range(len(rows)):
        rect = _highlight_row_rect(grid, r, COLOR_ROW)
        lbl = Text(f"Row {r + 1} (horizontal): {', '.join(rows[r])}", font_size=28, color=COLOR_ROW).move_to(np.array([0, -1.75, 0]))
        scene.play(Create(rect), FadeOut(info), FadeIn(lbl), run_time=0.65)
        scene.wait(0.45)
        scene.play(FadeOut(rect), run_time=0.25)
        info = lbl

    for c in range(len(rows[0])):
        rect = _highlight_col_rect(grid, c, COLOR_COL)
        col_vals = [rows[r][c] for r in range(len(rows))]
        lbl = Text(f"Column {c + 1} (vertical): {', '.join(col_vals)}", font_size=28, color=COLOR_COL).move_to(np.array([0, -1.75, 0]))
        scene.play(Create(rect), FadeOut(info), FadeIn(lbl), run_time=0.6)
        scene.wait(0.4)
        scene.play(FadeOut(rect), run_time=0.25)
        info = lbl

    summary = Text(f"Matrix A has {len(rows)} rows and {len(rows[0])} columns.", font_size=26, color=COLOR_GOLD).move_to(np.array([0, -2.55, 0]))
    scene.play(Write(summary), run_time=0.7)
    scene.wait(0.9)


def _scene_order(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, FadeOut, Text, VGroup, Write

    _header(scene, "Scene 3 · Dimensions", "Order of a Matrix", COLOR_GOLD)
    rows = [["1", "2", "3"], ["4", "5", "6"]]
    mat_grp, grid, _ = _build_bracket_matrix(rows, bracket_color=COLOR_A, cell_w=1.05, cell_h=0.82, font_size=36)
    mat_grp.move_to(np.array([-2.8, 0.55, 0]))
    scene.play(Create(mat_grp), run_time=0.9)

    formula = Text("Order = Rows × Columns", font_size=30, color=COLOR_GOLD).move_to(np.array([2.5, 1.15, 0]))
    res_txt = Text("2 rows × 3 columns = 2 × 3", font_size=32, color=COLOR_B).move_to(np.array([2.5, 0.35, 0]))
    note = Text("(Rows first, columns second)", font_size=22, color=COLOR_MUTED).move_to(np.array([2.5, -0.35, 0]))
    scene.play(Write(formula), run_time=0.7)
    r_rect = _highlight_row_rect(grid, 0, COLOR_ROW)
    c_rect = _highlight_col_rect(grid, 0, COLOR_COL)
    scene.play(Create(r_rect), Create(c_rect), Write(res_txt), FadeIn(note), run_time=0.95)
    scene.wait(0.5)
    scene.play(FadeOut(r_rect), FadeOut(c_rect), run_time=0.2)

    examples = VGroup()
    for lbl, ex_rows in (
        ("2 × 2", [["1", "2"], ["3", "4"]]),
        ("3 × 2", [["1", "2"], ["3", "4"], ["5", "6"]]),
        ("3 × 3", [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]),
    ):
        eg, _, _ = _build_bracket_matrix(ex_rows, cell_w=0.55, cell_h=0.45, font_size=22, bracket_color=COLOR_ROW)
        cap = Text(lbl, font_size=22, color=COLOR_GOLD).next_to(eg, np.array([0, -1, 0]), buff=0.14)
        examples.add(VGroup(eg, cap))
    examples.arrange(np.array([1, 0, 0]), buff=1.1).move_to(np.array([0, -2.0, 0]))
    scene.play(FadeIn(examples, lag_ratio=0.18), run_time=1.0)
    scene.wait(1.0)


def _scene_elements(scene: Any, ps: ParsedScene) -> None:
    from manim import Arrow, Create, FadeOut, Indicate, Text, VGroup, Write

    _header(scene, "Scene 4 · Notation", "Elements of a Matrix  a(i, j)", COLOR_B)
    rows = _pick_matrix(ps, 0, [["10", "20", "30"], ["40", "50", "60"]])
    mat_grp, grid, _ = _build_bracket_matrix(rows, bracket_color=COLOR_A, cell_w=1.25, cell_h=0.95, font_size=38)
    mat_grp.move_to(np.array([-2.6, 0.2, 0]))
    lbl_a = Text("A =", font_size=38, color=COLOR_A).next_to(mat_grp, np.array([-1, 0, 0]), buff=0.3)
    legend = Text("i = row number   ·   j = column number", font_size=22, color=COLOR_MUTED).move_to(np.array([0, -2.4, 0]))
    scene.play(Write(lbl_a), Create(mat_grp), Write(legend), run_time=0.9)

    entries_list = VGroup()
    for r in range(len(rows)):
        for c in range(len(rows[0])):
            txt = Text(f"a({r + 1},{c + 1}) = {rows[r][c]}", font_size=26, color=COLOR_TEXT)
            entries_list.add(txt)
    entries_list.arrange(np.array([0, -1, 0]), aligned_edge=np.array([-1, 0, 0]), buff=0.22).move_to(np.array([3.2, 0.15, 0]))

    idx = 0
    for r in range(len(rows)):
        for c in range(len(rows[0])):
            arrow = Arrow(entries_list[idx].get_left(), grid[r][c].get_right(), color=COLOR_GOLD, buff=0.18, stroke_width=3)
            scene.play(Indicate(grid[r][c], color=COLOR_GOLD, scale_factor=1.2), Create(arrow), Write(entries_list[idx]), run_time=0.42)
            scene.play(FadeOut(arrow), run_time=0.12)
            idx += 1
    scene.wait(1.0)


def _scene_types(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, Line, Text, VGroup, Write

    _header(scene, "Scene 5 · Classification", "Types of Matrices", COLOR_COL)

    specs = [
        ("Row Matrix (1×3)", [["1", "2", "3"]], COLOR_ROW),
        ("Column Matrix (3×1)", [["1"], ["2"], ["3"]], COLOR_COL),
        ("Rectangular (2×3)", [["1", "2", "3"], ["4", "5", "6"]], COLOR_A),
        ("Square (2×2)", [["1", "2"], ["3", "4"]], COLOR_B),
        ("Zero Matrix", [["0", "0"], ["0", "0"]], COLOR_MUTED),
        ("Diagonal Matrix", [["2", "0"], ["0", "5"]], COLOR_GOLD),
        ("Identity I (2×2)", [["1", "0"], ["0", "1"]], COLOR_B),
        ("Identity I (3×3)", [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]], COLOR_B),
    ]

    cards = VGroup()
    for name, ex_rows, col in specs:
        mg, grid, _ = _build_bracket_matrix(ex_rows, cell_w=0.46, cell_h=0.4, font_size=19, bracket_color=col)
        lbl = Text(name, font_size=17, color=col).next_to(mg, np.array([0, -1, 0]), buff=0.14)
        card = VGroup(mg, lbl)
        if "Diagonal" in name or "Identity" in name:
            diag = Line(grid[0][0].get_center(), grid[-1][-1].get_center(), color=COLOR_GOLD, stroke_width=2).set_opacity(0.6)
            card.add(diag)
        cards.add(card)

    row1 = VGroup(*cards[:4]).arrange(np.array([1, 0, 0]), buff=0.95).move_to(np.array([0, 0.85, 0]))
    row2 = VGroup(*cards[4:]).arrange(np.array([1, 0, 0]), buff=0.95).move_to(np.array([0, -1.6, 0]))
    for c in row1:
        scene.play(FadeIn(c), run_time=0.42)
    for c in row2:
        scene.play(FadeIn(c), run_time=0.42)
    scene.wait(1.2)


def _scene_equality(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, FadeOut, RoundedRectangle, Text, Write

    _header(scene, "Scene 6 · Comparison", "Equality of Matrices", COLOR_B)
    a_rows = [["1", "2"], ["3", "4"]]
    b_rows = [["1", "2"], ["3", "4"]]
    c_rows = [["1", "2"], ["3", "5"]]

    ma, ga, _ = _build_bracket_matrix(a_rows, bracket_color=COLOR_A, cell_w=0.9, cell_h=0.75)
    mb, _, _ = _build_bracket_matrix(b_rows, bracket_color=COLOR_B, cell_w=0.9, cell_h=0.75)
    mc, gc, _ = _build_bracket_matrix(c_rows, bracket_color=COLOR_C, cell_w=0.9, cell_h=0.75)

    ma.move_to(np.array([-3.8, 0.4, 0]))
    mb.move_to(np.array([-0.8, 0.4, 0]))
    mc.move_to(np.array([3.6, 0.4, 0]))
    eq_ab = Text("=", font_size=44, color=COLOR_B).move_to(np.array([-2.3, 0.4, 0]))
    neq_ac = Text("≠", font_size=44, color=COLOR_C).move_to(np.array([1.4, 0.4, 0]))
    la = Text("A", font_size=26, color=COLOR_A).next_to(ma, np.array([0, 1, 0]), buff=0.2)
    lb = Text("B", font_size=26, color=COLOR_B).next_to(mb, np.array([0, 1, 0]), buff=0.2)
    lc = Text("C", font_size=26, color=COLOR_C).next_to(mc, np.array([0, 1, 0]), buff=0.2)

    scene.play(Create(ma), Create(mb), Write(la), Write(lb), Write(eq_ab), run_time=1.0)
    ok_lbl = Text("Same order & all corresponding elements equal → A = B", font_size=24, color=COLOR_B).move_to(np.array([0, -1.55, 0]))
    scene.play(Write(ok_lbl), run_time=0.8)
    scene.wait(0.5)

    scene.play(Create(mc), Write(lc), Write(neq_ac), run_time=0.8)
    h1 = RoundedRectangle(width=0.65, height=0.65, corner_radius=0.1, color=COLOR_C, stroke_width=4).move_to(ga[1][1].get_center())
    h2 = RoundedRectangle(width=0.65, height=0.65, corner_radius=0.1, color=COLOR_C, stroke_width=4).move_to(gc[1][1].get_center())
    bad_lbl = Text("Element (2,2) differs: 4 ≠ 5 → A ≠ C", font_size=24, color=COLOR_C).move_to(np.array([0, -2.35, 0]))
    scene.play(Create(h1), Create(h2), Write(bad_lbl), run_time=0.9)
    scene.wait(1.1)


def _scene_elementwise_op(scene: Any, ps: ParsedScene, op: str) -> None:
    from manim import Create, FadeIn, FadeOut, Indicate, Text, Write

    is_add = op == "add"
    sym = "+" if is_add else "-"
    default_a = [["1", "2"], ["3", "4"]] if is_add else [["8", "6"], ["5", "9"]]
    default_b = [["5", "6"], ["7", "8"]] if is_add else [["3", "2"], ["1", "4"]]
    rows_a = _pick_matrix(ps, 0, default_a)
    rows_b = _pick_matrix(ps, 1, default_b)
    arr_a = _to_numeric_matrix(rows_a)
    arr_b = _to_numeric_matrix(rows_b)
    if arr_a is None or arr_b is None or arr_a.shape != arr_b.shape:
        arr_a = _to_numeric_matrix(default_a)
        arr_b = _to_numeric_matrix(default_b)
        rows_a, rows_b = default_a, default_b

    assert arr_a is not None and arr_b is not None
    arr_res = (arr_a + arr_b) if is_add else (arr_a - arr_b)
    res_rows = _fmt_num_rows(arr_res)

    label = "Scene 7 · Addition" if is_add else "Scene 8 · Subtraction"
    title = "Matrix Addition" if is_add else "Matrix Subtraction"
    _header(scene, label, title, COLOR_B if is_add else COLOR_C)

    ma, ga, _ = _build_bracket_matrix(rows_a, bracket_color=COLOR_A, cell_w=0.9, cell_h=0.78)
    mb, gb, _ = _build_bracket_matrix(rows_b, bracket_color=COLOR_ROW, cell_w=0.9, cell_h=0.78)
    mr, gr, b_res = _build_bracket_matrix(res_rows, bracket_color=COLOR_B, cell_w=0.95, cell_h=0.78)

    ma.move_to(np.array([-4.0, 0.45, 0]))
    mb.move_to(np.array([-0.5, 0.45, 0]))
    mr.move_to(np.array([3.3, 0.45, 0]))
    op_m = Text(sym, font_size=46, color=COLOR_GOLD).move_to(np.array([-2.25, 0.45, 0]))
    eq_m = Text("=", font_size=46, color=COLOR_TEXT).move_to(np.array([1.4, 0.45, 0]))

    scene.play(Create(ma), Write(op_m), Create(mb), Write(eq_m), Create(b_res), run_time=1.0)

    step_txt = Text("", font_size=30, color=COLOR_GOLD).move_to(np.array([0, -1.55, 0]))
    for r in range(arr_a.shape[0]):
        for c in range(arr_a.shape[1]):
            new_step = Text(
                f"{arr_a[r, c]} {sym} {arr_b[r, c]} = {arr_res[r, c]}",
                font_size=36,
                color=COLOR_GOLD,
            ).move_to(np.array([0, -1.55, 0]))
            scene.play(
                Indicate(ga[r][c], color=COLOR_GOLD),
                Indicate(gb[r][c], color=COLOR_GOLD),
                FadeOut(step_txt),
                FadeIn(new_step),
                Write(gr[r][c]),
                run_time=0.55,
            )
            step_txt = new_step

    cond = Text("Condition: Both matrices MUST have the same order (e.g., 2×2 + 2×3 is undefined).", font_size=22, color=COLOR_MUTED).move_to(np.array([0, -2.55, 0]))
    scene.play(Write(cond), run_time=0.75)
    scene.wait(1.0)


def _scene_scalar_mult(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, FadeOut, Indicate, Text, Write

    _header(scene, "Scene 9 · Scalar", "Scalar Multiplication", COLOR_GOLD)
    rows_a = _pick_matrix(ps, 0, [["1", "2"], ["3", "4"]])
    arr_a = _to_numeric_matrix(rows_a)
    if arr_a is None:
        arr_a = np.array([[1, 2], [3, 4]])
        rows_a = _fmt_num_rows(arr_a)
    k = 3
    arr_r = k * arr_a

    scalar = Text(str(k), font_size=56, color=COLOR_GOLD).move_to(np.array([-4.4, 0.45, 0]))
    dot = Text("×", font_size=40, color=COLOR_MUTED).move_to(np.array([-3.75, 0.45, 0]))
    ma, ga, _ = _build_bracket_matrix(rows_a, bracket_color=COLOR_A, cell_w=0.95, cell_h=0.8)
    ma.move_to(np.array([-2.2, 0.45, 0]))
    eq = Text("=", font_size=46, color=COLOR_TEXT).move_to(np.array([0.0, 0.45, 0]))
    mr, gr, br = _build_bracket_matrix(_fmt_num_rows(arr_r), bracket_color=COLOR_B, cell_w=0.95, cell_h=0.8)
    mr.move_to(np.array([2.2, 0.45, 0]))

    scene.play(Write(scalar), Write(dot), Create(ma), Write(eq), Create(br), run_time=1.0)
    step = Text("", font_size=32, color=COLOR_GOLD).move_to(np.array([0, -1.55, 0]))
    for r in range(arr_a.shape[0]):
        for c in range(arr_a.shape[1]):
            ns = Text(f"{k} × {arr_a[r, c]} = {arr_r[r, c]}", font_size=36, color=COLOR_GOLD).move_to(np.array([0, -1.55, 0]))
            scene.play(Indicate(scalar, color=COLOR_GOLD), Indicate(ga[r][c], color=COLOR_ROW), FadeOut(step), FadeIn(ns), Write(gr[r][c]), run_time=0.55)
            step = ns
    note = Text("Multiply every single entry by the scalar k.", font_size=24, color=COLOR_MUTED).move_to(np.array([0, -2.5, 0]))
    scene.play(Write(note), run_time=0.7)
    scene.wait(1.0)


def _scene_transpose(scene: Any, ps: ParsedScene) -> None:
    from manim import Arrow, Create, FadeOut, Text, Write

    _header(scene, "Scene 10 · Transpose", "Transpose of a Matrix  (A^T)", COLOR_COL)
    rows_a = _pick_matrix(ps, 0, [["1", "2", "3"], ["4", "5", "6"]])
    arr_a = np.array(rows_a)
    rows_t = arr_a.T.tolist()

    ma, ga, _ = _build_bracket_matrix(rows_a, bracket_color=COLOR_A, cell_w=0.95, cell_h=0.82)
    ma.move_to(np.array([-3.2, 0.4, 0]))
    la = Text(f"A  ({len(rows_a)}×{len(rows_a[0])})", font_size=24, color=COLOR_A).next_to(ma, np.array([0, 1, 0]), buff=0.22)

    mt, gt, bt = _build_bracket_matrix(rows_t, bracket_color=COLOR_COL, cell_w=0.95, cell_h=0.78)
    mt.move_to(np.array([3.2, 0.3, 0]))
    lt = Text(f"A^T  ({len(rows_t)}×{len(rows_t[0])})", font_size=24, color=COLOR_COL).next_to(mt, np.array([0, 1, 0]), buff=0.22)
    arr = Arrow(np.array([-1.0, 0.4, 0]), np.array([1.2, 0.4, 0]), color=COLOR_GOLD, stroke_width=5)

    scene.play(Write(la), Create(ma), Create(arr), Write(lt), Create(bt), run_time=1.0)

    # Actually animate each row's elements flying into the corresponding column!
    for r in range(len(rows_a)):
        r_rect = _highlight_row_rect(ga, r, COLOR_ROW if r == 0 else COLOR_B)
        scene.play(Create(r_rect), run_time=0.4)
        copies = [ga[r][c].copy().set_color(COLOR_ROW if r == 0 else COLOR_B) for c in range(len(rows_a[0]))]
        scene.play(*[cp.animate.move_to(gt[c][r].get_center()) for c, cp in enumerate(copies)], run_time=0.95)
        scene.play(FadeOut(r_rect), run_time=0.2)

    note = Text("Rows become columns  ·  Order flips from 2×3 to 3×2", font_size=24, color=COLOR_GOLD).move_to(np.array([0, -2.4, 0]))
    scene.play(Write(note), run_time=0.75)
    scene.wait(1.0)


def _scene_matrix_mult(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, FadeOut, Text, Write

    _header(scene, "Scene 11 · Multiplication", "Matrix Multiplication  (A × B)", COLOR_B)
    arr_a = np.array([[1, 2], [3, 4]])
    arr_b = np.array([[5, 6], [7, 8]])
    arr_res = arr_a @ arr_b  # Verified: [[19, 22], [43, 50]]

    ma, ga, _ = _build_bracket_matrix(_fmt_num_rows(arr_a), bracket_color=COLOR_A, cell_w=0.88, cell_h=0.78)
    mb, gb, _ = _build_bracket_matrix(_fmt_num_rows(arr_b), bracket_color=COLOR_COL, cell_w=0.88, cell_h=0.78)
    mr, gr, br = _build_bracket_matrix(_fmt_num_rows(arr_res), bracket_color=COLOR_B, cell_w=0.98, cell_h=0.78)

    ma.move_to(np.array([-4.0, 0.5, 0]))
    mb.move_to(np.array([-0.8, 0.5, 0]))
    mr.move_to(np.array([3.1, 0.5, 0]))
    times_m = Text("×", font_size=40, color=COLOR_GOLD).move_to(np.array([-2.4, 0.5, 0]))
    eq_m = Text("=", font_size=44, color=COLOR_TEXT).move_to(np.array([1.15, 0.5, 0]))

    scene.play(Create(ma), Write(times_m), Create(mb), Write(eq_m), Create(br), run_time=0.95)

    step = Text("", font_size=28, color=COLOR_GOLD).move_to(np.array([0, -1.55, 0]))
    for r in range(2):
        r_rect = _highlight_row_rect(ga, r, COLOR_ROW)
        for c in range(2):
            c_rect = _highlight_col_rect(gb, c, COLOR_COL)
            p1 = int(arr_a[r, 0] * arr_b[0, c])
            p2 = int(arr_a[r, 1] * arr_b[1, c])
            val = int(arr_res[r, c])
            ns = Text(
                f"({arr_a[r, 0]}×{arr_b[0, c]}) + ({arr_a[r, 1]}×{arr_b[1, c]}) = {p1} + {p2} = {val}",
                font_size=30,
                color=COLOR_GOLD,
            ).move_to(np.array([0, -1.55, 0]))
            scene.play(Create(r_rect) if c == 0 else FadeIn(c_rect), Create(c_rect), FadeOut(step), FadeIn(ns), Write(gr[r][c]), run_time=0.85)
            scene.wait(0.3)
            scene.play(FadeOut(c_rect), run_time=0.15)
            step = ns
        scene.play(FadeOut(r_rect), run_time=0.15)

    rule = Text("Dimension Rule: (m × n) × (n × p) = (m × p)", font_size=23, color=COLOR_MUTED).move_to(np.array([0, -2.5, 0]))
    scene.play(Write(rule), run_time=0.75)
    scene.wait(1.1)


def _scene_determinant(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, Line, Text, Write

    _header(scene, "Scene 12 · Determinant", "Determinant of a 2×2 Matrix", COLOR_GOLD)
    arr = np.array([[2, 3], [1, 4]])
    a, b, c, d = int(arr[0, 0]), int(arr[0, 1]), int(arr[1, 0]), int(arr[1, 1])
    ad, bc = a * d, b * c
    det = int(round(float(np.linalg.det(arr))))

    mg, grid, _ = _build_bracket_matrix(_fmt_num_rows(arr), bracket_color=COLOR_A, cell_w=1.25, cell_h=1.05, font_size=46)
    mg.move_to(np.array([-2.9, 0.25, 0]))
    lbl = Text("A =", font_size=40, color=COLOR_A).next_to(mg, np.array([-1, 0, 0]), buff=0.35)
    scene.play(Write(lbl), Create(mg), run_time=0.9)

    d1 = Line(grid[0][0].get_center(), grid[1][1].get_center(), color=COLOR_B, stroke_width=6).set_opacity(0.65)
    d2 = Line(grid[0][1].get_center(), grid[1][0].get_center(), color=COLOR_C, stroke_width=6).set_opacity(0.65)

    f1 = Text("det(A) = ad − bc", font_size=34, color=COLOR_GOLD).move_to(np.array([2.5, 1.15, 0]))
    f2 = Text(f"= ({a}×{d}) − ({b}×{c})", font_size=32, color=COLOR_TEXT).move_to(np.array([2.5, 0.25, 0]))
    f3 = Text(f"= {ad} − {bc}", font_size=32, color=COLOR_ROW).move_to(np.array([2.5, -0.6, 0]))
    f4 = Text(f"det(A) = {det}", font_size=42, color=COLOR_B).move_to(np.array([2.5, -1.55, 0]))

    scene.play(Write(f1), run_time=0.7)
    scene.play(Create(d1), Create(d2), Write(f2), run_time=0.9)
    scene.play(Write(f3), run_time=0.65)
    scene.play(Write(f4), run_time=0.8)
    scene.wait(1.1)


def _scene_inverse(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, Text, Write

    _header(scene, "Scene 13 · Inverse", "Inverse of a 2×2 Matrix  (A⁻¹)", COLOR_B)
    arr = np.array([[2, 1], [1, 1]], dtype=float)
    det = int(round(float(np.linalg.det(arr))))
    inv = np.round(np.linalg.inv(arr)).astype(int)  # [[1, -1], [-1, 2]]
    check = (arr.astype(int) @ inv).tolist()  # [[1, 0], [0, 1]]

    f = Text("A⁻¹ = (1 / (ad − bc)) × [[d, −b], [−c, a]]", font_size=26, color=COLOR_GOLD).move_to(np.array([0, 1.65, 0]))
    det_t = Text(f"det(A) = 2×1 − 1×1 = {det}  (≠ 0, invertible!)", font_size=24, color=COLOR_ROW).move_to(np.array([0, 0.95, 0]))
    scene.play(Write(f), Write(det_t), run_time=1.0)

    ma, _, _ = _build_bracket_matrix(_fmt_num_rows(arr.astype(int)), bracket_color=COLOR_A, cell_w=0.85, cell_h=0.72)
    mi, _, _ = _build_bracket_matrix(_fmt_num_rows(inv), bracket_color=COLOR_COL, cell_w=0.85, cell_h=0.72)
    m_id, _, _ = _build_bracket_matrix([[str(v) for v in r] for r in check], bracket_color=COLOR_B, cell_w=0.85, cell_h=0.72)

    ma.move_to(np.array([-3.6, -0.55, 0]))
    mi.move_to(np.array([-0.5, -0.55, 0]))
    m_id.move_to(np.array([3.2, -0.55, 0]))
    tx = Text("×", font_size=40, color=COLOR_GOLD).move_to(np.array([-2.05, -0.55, 0]))
    eq = Text("=", font_size=44, color=COLOR_TEXT).move_to(np.array([1.35, -0.55, 0]))

    la = Text("A", font_size=24, color=COLOR_A).next_to(ma, np.array([0, -1, 0]), buff=0.2)
    li = Text("A⁻¹", font_size=24, color=COLOR_COL).next_to(mi, np.array([0, -1, 0]), buff=0.2)
    lid = Text("I  (Identity)", font_size=24, color=COLOR_B).next_to(m_id, np.array([0, -1, 0]), buff=0.2)

    scene.play(Create(ma), Write(la), Write(tx), Create(mi), Write(li), run_time=1.0)
    scene.play(Write(eq), Create(m_id), Write(lid), run_time=1.0)
    scene.wait(1.2)


def _scene_applications(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, Rotate, Square, Text, VGroup, Write
    from engine.object_registry.svg_loader import load_contextual_icon

    _header(scene, "Scene 14 · Real World", "Real-World Applications of Matrices", COLOR_ROW)

    marks_lbl = Text("Student Marks Table", font_size=22, color=COLOR_GOLD).move_to(np.array([-3.0, 1.35, 0]))
    marks_icon = load_contextual_icon("student", height=0.52)
    marks_mat, _, _ = _build_bracket_matrix([["85", "92"], ["78", "88"], ["90", "95"]], bracket_color=COLOR_A, cell_w=0.85, cell_h=0.65, font_size=28)
    marks_mat.move_to(np.array([-3.3, -0.05, 0]))

    gfx_lbl = Text("2D Graphics Transform", font_size=22, color=COLOR_GOLD).move_to(np.array([3.1, 1.35, 0]))
    gfx_icon = load_contextual_icon("laptop", height=0.52)
    sq = Square(side_length=1.4, color=COLOR_B, stroke_width=5).set_fill(COLOR_B, opacity=0.3).move_to(np.array([2.9, -0.05, 0]))

    footer = VGroup(*[
        Text(s, font_size=20, color=COLOR_MUTED)
        for s in ("Data Tables", "·", "3D Games & CGI", "·", "Engineering Systems", "·", "Physics")
    ]).arrange(np.array([1, 0, 0]), buff=0.3).move_to(np.array([0, -2.35, 0]))

    extra_icons = []
    if marks_icon is not None:
        marks_icon.next_to(marks_lbl, np.array([-1, 0, 0]), buff=0.16)
        extra_icons.append(FadeIn(marks_icon, scale=0.7))
    if gfx_icon is not None:
        gfx_icon.next_to(gfx_lbl, np.array([-1, 0, 0]), buff=0.16)
        extra_icons.append(FadeIn(gfx_icon, scale=0.7))

    scene.play(Write(marks_lbl), Create(marks_mat), Write(gfx_lbl), Create(sq), FadeIn(footer), *extra_icons, run_time=1.0)
    scene.play(Rotate(sq, angle=math.pi / 4), sq.animate.scale(1.15), run_time=1.2)
    scene.play(Rotate(sq, angle=-math.pi / 4), sq.animate.shift(np.array([0.5, 0, 0])), run_time=1.0)
    scene.wait(0.8)


def _scene_practice(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, FadeOut, Text, Write

    _header(scene, "Scene 15 · Practice", "Practice Questions", COLOR_B)

    qas = [
        ("Q1: Order of  A = [[1, 2, 3], [4, 5, 6]] ?", "Answer:  2 rows × 3 columns = 2 × 3"),
        ("Q2: [[1, 2], [3, 4]] + [[5, 6], [7, 8]] ?", "Answer:  [[6, 8], [10, 12]]"),
        ("Q3: Transpose of  A = [[1, 2], [3, 4]] ?", "Answer:  A^T = [[1, 3], [2, 4]]"),
    ]
    for q_str, a_str in qas:
        qt = Text(q_str, font_size=32, color=COLOR_TEXT).move_to(np.array([0, 0.45, 0]))
        at = Text(a_str, font_size=32, color=COLOR_B).move_to(np.array([0, -0.65, 0]))
        scene.play(Write(qt), run_time=0.8)
        scene.wait(0.7)
        scene.play(FadeIn(at, shift=np.array([0, 0.2, 0])), run_time=0.65)
        scene.wait(0.8)
        scene.play(FadeOut(qt), FadeOut(at), run_time=0.35)


def _scene_summary(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, Text, VGroup, Write

    _header(scene, "Scene 16 · Closing", "Summary of Matrices", COLOR_GOLD)
    kws = [
        "Matrix", "Rows", "Columns", "Order", "Elements",
        "Types", "Addition", "Subtraction", "Scalar Mult",
        "Transpose", "Multiplication", "Determinant", "Inverse",
    ]
    row1 = VGroup(*[Text(k, font_size=22, color=COLOR_ROW) for k in kws[:5]]).arrange(np.array([1, 0, 0]), buff=0.55).move_to(np.array([0, 0.85, 0]))
    row2 = VGroup(*[Text(k, font_size=22, color=COLOR_B) for k in kws[5:9]]).arrange(np.array([1, 0, 0]), buff=0.55).move_to(np.array([0, 0.05, 0]))
    row3 = VGroup(*[Text(k, font_size=22, color=COLOR_COL) for k in kws[9:]]).arrange(np.array([1, 0, 0]), buff=0.55).move_to(np.array([0, -0.75, 0]))
    scene.play(FadeIn(row1, lag_ratio=0.1), FadeIn(row2, lag_ratio=0.1), FadeIn(row3, lag_ratio=0.1), run_time=1.3)

    closing = Text(
        "Understanding matrices becomes easy when we learn them step by step!",
        font_size=25,
        color=COLOR_GOLD,
    ).move_to(np.array([0, -2.15, 0]))
    scene.play(Write(closing), run_time=1.0)
    scene.wait(1.2)


def _scene_generic(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, Text, VGroup, Write

    _header(scene, f"Scene {ps.scene_index + 1}", ps.title, COLOR_A)
    lines = ps.equations[:3] or ps.bullets[:4] or [ps.raw_text[:95]]
    mobs = VGroup()
    for l in lines:
        t = Text(l[:84], font_size=28, color=COLOR_TEXT)
        if t.width > 11.4:
            t.scale_to_fit_width(11.4)
        mobs.add(t)
    mobs.arrange(np.array([0, -1, 0]), buff=0.42).move_to(np.array([0, -0.2, 0]))
    scene.play(FadeIn(mobs, lag_ratio=0.2), run_time=1.2)
    scene.wait(1.4)


def _subject_for_scene_kind(kind: str) -> str:
    if kind.startswith("chem_"):
        return "chemistry"
    if kind.startswith("phys_"):
        return "physics"
    if kind.startswith("bio_"):
        return "biology"
    if kind.startswith("cs_"):
        return "computer_science"
    if kind.startswith("geo_"):
        return "geography"
    return "general_science"


def _maybe_play_extra_caption_beats(scene: Any, ps: ParsedScene, base_specialist_sec: float = 7.0) -> None:
    """When a specialist scene comes from a long prompt, cycle remaining caption beats."""
    from engine.generator.storyboard_fallback import play_timed_caption_beats

    beats = ps.caption_beats or []
    if len(beats) >= 2 and ps.estimated_duration_sec > base_specialist_sec:
        play_timed_caption_beats(
            scene,
            beats,
            target_duration_sec=ps.estimated_duration_sec,
            elapsed_sec=min(base_specialist_sec, ps.estimated_duration_sec - 2.0),
        )


def play_parsed_scene(scene: Any, ps: ParsedScene) -> None:
    """Dispatch a single ParsedScene to algebra identity, multi-subject, visual math, chart, matrix, or storyboard fallback."""
    from engine.generator.algebra_identity_scenes import play_algebra_identity_scene
    from engine.generator.chart_scenes import play_chart_scene
    from engine.generator.multi_subject_scenes import MULTI_SUBJECT_DISPATCH, play_universal_plan
    from engine.generator.storyboard_fallback import play_storyboard_fallback
    from engine.generator.visual_math_scenes import play_visual_math_scene
    from engine.subjects.models import UniversalPlan

    if ps.kind.startswith("alg_") and play_algebra_identity_scene(scene, ps):
        _maybe_play_extra_caption_beats(scene, ps)
        return

    if ps.kind in MULTI_SUBJECT_DISPATCH:
        meta: dict[str, object] = dict(ps.params)
        if ps.caption:
            meta["caption"] = ps.caption
        eqs = list(ps.equations)
        if ps.kind == "universal_explainer":
            from engine.subjects.recognition import _extract_equations, _extract_key_points

            if not eqs:
                eqs = _extract_equations(f"{ps.title}. {ps.raw_text}")
            if eqs:
                meta["equations"] = eqs
            if ps.bullets:
                meta["key_points"] = list(ps.bullets[:4])
            elif ps.raw_text:
                pts = _extract_key_points(ps.raw_text)
                if pts:
                    meta["key_points"] = pts
        plan = UniversalPlan(
            supported=True,
            subject=_subject_for_scene_kind(ps.kind),
            concept=ps.kind,
            scene_kind=ps.kind,
            title=ps.title,
            raw_prompt=ps.raw_text,
            equations=eqs,
            metadata=meta,
        )
        if play_universal_plan(scene, plan):
            _maybe_play_extra_caption_beats(scene, ps)
            return

    if play_visual_math_scene(scene, ps):
        _maybe_play_extra_caption_beats(scene, ps)
        return

    if play_chart_scene(scene, ps):
        _maybe_play_extra_caption_beats(scene, ps)
        return

    dispatch = {
        "matrix_intro": _scene_intro,
        "matrix_rows_cols": _scene_rows_cols,
        "matrix_order": _scene_order,
        "matrix_elements": _scene_elements,
        "matrix_types": _scene_types,
        "matrix_equality": _scene_equality,
        "matrix_addition": lambda s, p: _scene_elementwise_op(s, p, "add"),
        "matrix_subtraction": lambda s, p: _scene_elementwise_op(s, p, "sub"),
        "matrix_scalar_mult": _scene_scalar_mult,
        "matrix_transpose": _scene_transpose,
        "matrix_mult": _scene_matrix_mult,
        "matrix_determinant": _scene_determinant,
        "matrix_inverse": _scene_inverse,
        "matrix_applications": _scene_applications,
        "matrix_practice": _scene_practice,
        "matrix_summary": _scene_summary,
    }
    fn = dispatch.get(ps.kind)
    if fn is not None:
        scene.camera.background_color = BG_COLOR
        _add_grid(scene)
        fn(scene, ps)
        _maybe_play_extra_caption_beats(scene, ps)
        return

    play_storyboard_fallback(scene, ps)
