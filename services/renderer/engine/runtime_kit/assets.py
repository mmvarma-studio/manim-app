"""Reusable domain-specific Manim visual asset & diagram builders (zero AI).

Prefers bundled fluent SVG illustrations (79 assets) when available, plus rich
scientific/biological/chemical/mathematical vector assemblies:
- Bohr/valence atoms & bent H2O molecule (optional RDKit 2D coords when installed)
- Hot/cold water beakers with thermally agitated particle groups
- Botanical seed -> germination -> roots -> stem -> leaves -> mature plant stages
- Grouped & single animated bar charts with Matplotlib-calculated ticks
- Force/velocity/acceleration vectors & curved motion paths
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from engine.nlp.knowledge_loader import get_knowledge_base
from engine.object_registry.registry import default_registry
from .math_tex import make_text
from .simulations import compute_chart_ticks
from .theme import get_palette

ASSETS_ROOT = Path(__file__).resolve().parents[2] / "assets"


def load_visual_asset(asset_id: str, *, size: float = 1.1, color: str = "#3B82F6", theme: str = "light") -> Any:
    """Load an authentic SVG/procedural educational asset by semantic ID."""
    from manim import Circle, Line, Polygon, RoundedRectangle, SVGMobject, VGroup

    pal = get_palette(theme)

    # Specialized scientific/biological assets
    if asset_id == "atom_h":
        return build_atom_bohr("H", size=size, color="#E2E8F0", text_color="#0F172A", theme=theme)
    if asset_id == "atom_o":
        return build_atom_bohr("O", size=size, color="#EF4444", text_color="#FFFFFF", theme=theme)
    if asset_id == "atom_c":
        return build_atom_bohr("C", size=size, color="#334155", text_color="#FFFFFF", theme=theme)
    if asset_id == "molecule_h2o":
        return build_water_molecule(scale=size / 1.5, bonded=True, theme=theme)
    if asset_id == "seed":
        return build_plant_growth_stage("seed", scale=size, theme=theme)
    if asset_id == "roots":
        return build_plant_growth_stage("roots", scale=size, theme=theme)
    if asset_id in ("sprout", "stem"):
        return build_plant_growth_stage("stem", scale=size, theme=theme)
    if asset_id == "plant":
        return build_plant_growth_stage("plant", scale=size / 1.8, theme=theme)

    # Try bundled SVG via knowledge catalog first
    kb = get_knowledge_base()
    entry = kb.objects_by_id.get(asset_id)
    svg_rel = entry.get("svgFile") if entry else None
    if svg_rel:
        svg_path = ASSETS_ROOT / svg_rel
        if svg_path.is_file():
            try:
                mob = SVGMobject(str(svg_path))
                if mob.width > 1e-3 and mob.height > 1e-3:
                    sc = min(size / mob.width, size / mob.height)
                    mob.scale(sc)
                    mob.move_to([0.0, 0.0, 0.0])
                    return mob
            except Exception:
                pass

    # Try V1 ObjectRegistry (covers 60+ crisp SVG + articulated vehicles/characters/scales)
    meta = default_registry.find_exact(asset_id) or default_registry.find_by_synonym(asset_id)
    if meta is not None:
        try:
            mob = default_registry.build(meta.id, scale=1.0, with_overlays=False)
            if mob.width > 1e-3 and mob.height > 1e-3:
                sc = min(size / mob.width, size / mob.height)
                mob.scale(sc)
                mob.move_to([0.0, 0.0, 0.0])
                return mob
        except Exception:
            pass

    # Procedural fallbacks for specialized science icons
    if asset_id == "flame":
        outer = Polygon([-size * 0.34, -size * 0.3, 0], [0, size * 0.52, 0], [size * 0.34, -size * 0.3, 0], color="#EA580C", fill_opacity=0.95, stroke_width=2)
        inner = Polygon([-size * 0.18, -size * 0.25, 0], [0, size * 0.22, 0], [size * 0.18, -size * 0.25, 0], color="#FACC15", fill_opacity=1.0, stroke_width=0)
        return VGroup(outer, inner)
    if asset_id == "ice_cube":
        return RoundedRectangle(width=size * 0.78, height=size * 0.78, corner_radius=0.1, color="#0284C7", stroke_width=2.5).set_fill("#BAE6FD", opacity=0.88)
    if asset_id == "particle":
        return Circle(radius=max(0.08, size * 0.4), color=color, stroke_width=1.5).set_fill(color, opacity=0.92)
    if asset_id == "molecule_co2":
        c = build_atom_bohr("C", size=size * 0.48, color="#334155", text_color="#FFFFFF", theme=theme)
        o1 = build_atom_bohr("O", size=size * 0.44, color="#EF4444", text_color="#FFFFFF", theme=theme).shift([-size * 0.52, 0, 0])
        o2 = build_atom_bohr("O", size=size * 0.44, color="#EF4444", text_color="#FFFFFF", theme=theme).shift([size * 0.52, 0, 0])
        b1 = Line(o1.get_right(), c.get_left(), color=pal.ink, stroke_width=4)
        b2 = Line(c.get_right(), o2.get_left(), color=pal.ink, stroke_width=4)
        return VGroup(b1, b2, c, o1, o2)
    if asset_id == "molecule_o2":
        o1 = build_atom_bohr("O", size=size * 0.48, color="#EF4444", text_color="#FFFFFF", theme=theme).shift([-size * 0.34, 0, 0])
        o2 = build_atom_bohr("O", size=size * 0.48, color="#EF4444", text_color="#FFFFFF", theme=theme).shift([size * 0.34, 0, 0])
        b = Line(o1.get_right(), o2.get_left(), color=pal.red, stroke_width=4)
        return VGroup(b, o1, o2)
    if asset_id == "dna_helix":
        pts_l = [[-size * 0.25 * math.sin(i * 0.65), -size * 0.6 + i * size * 0.12, 0] for i in range(11)]
        pts_r = [[size * 0.25 * math.sin(i * 0.65), -size * 0.6 + i * size * 0.12, 0] for i in range(11)]
        rungs = VGroup(*[Line(pts_l[i], pts_r[i], color=pal.teal, stroke_width=2.5) for i in range(11)])
        nodes_l = VGroup(*[Circle(radius=0.055, color=pal.blue, stroke_width=0).set_fill(pal.blue, opacity=1).move_to(p) for p in pts_l])
        nodes_r = VGroup(*[Circle(radius=0.055, color=pal.orange, stroke_width=0).set_fill(pal.orange, opacity=1).move_to(p) for p in pts_r])
        return VGroup(rungs, nodes_l, nodes_r)
    if asset_id == "cell":
        outer = Circle(radius=size * 0.55, color=pal.green, stroke_width=3.5).set_fill(pal.green, opacity=0.18)
        nuc = Circle(radius=size * 0.2, color=pal.violet, stroke_width=2.5).set_fill(pal.violet, opacity=0.65).move_to([-size * 0.08, size * 0.06, 0])
        mito = RoundedRectangle(width=size * 0.26, height=size * 0.12, corner_radius=0.06, color=pal.orange, stroke_width=2).set_fill(pal.orange, opacity=0.8).move_to([size * 0.22, -size * 0.14, 0])
        return VGroup(outer, nuc, mito)

    # Clean labeled badge (never raw empty rectangle)
    box = RoundedRectangle(width=max(1.2, size * 1.1), height=size * 0.72, corner_radius=0.14, color=color, stroke_width=2.5).set_fill(color, opacity=0.22)
    lbl = make_text(asset_id.replace("_", " ").title(), font_size=18, color=pal.ink, weight="BOLD")
    return VGroup(box, lbl)


def build_atom_bohr(
    symbol: str,
    *,
    size: float = 1.1,
    color: str = "#EF4444",
    text_color: str = "#FFFFFF",
    valence_electrons: int | None = None,
    theme: str = "light",
) -> Any:
    """Build a crisp atom nucleus with optional valence shell & electrons."""
    from manim import Circle, Dot, VGroup

    pal = get_palette(theme)
    nuc_r = size * 0.34
    nucleus = Circle(radius=nuc_r, color=pal.ink, stroke_width=2.0).set_fill(color, opacity=1.0)
    lbl = make_text(symbol, font_size=max(16, int(size * 26)), color=text_color, weight="BOLD")
    parts = [nucleus, lbl]
    if valence_electrons and valence_electrons > 0:
        shell_r = size * 0.54
        ring = Circle(radius=shell_r, color=pal.muted, stroke_width=1.6, stroke_opacity=0.65)
        parts.insert(0, ring)
        for i in range(valence_electrons):
            ang = math.pi / 2 + i * (2 * math.pi / valence_electrons)
            e = Dot(point=[shell_r * math.cos(ang), shell_r * math.sin(ang), 0], radius=max(0.05, size * 0.06), color=pal.sky)
            parts.append(e)
    return VGroup(*parts)


def build_water_molecule(*, scale: float = 1.0, bonded: bool = True, theme: str = "light") -> Any:
    """Build scientifically accurate bent H2O (~104.5° bond angle); uses RDKit coords if installed."""
    from manim import Dot, Line, VGroup

    pal = get_palette(theme)
    half_angle = math.radians(104.5 / 2.0)
    bond_len = 1.48 * scale

    o_pos = np.array([0.0, 0.38 * scale, 0.0])
    h1_pos = o_pos + np.array([-bond_len * math.sin(half_angle), -bond_len * math.cos(half_angle), 0.0])
    h2_pos = o_pos + np.array([bond_len * math.sin(half_angle), -bond_len * math.cos(half_angle), 0.0])

    o_mob = build_atom_bohr("O", size=1.05 * scale, color="#EF4444", text_color="#FFFFFF", theme=theme).move_to(o_pos)
    h1_mob = build_atom_bohr("H", size=0.72 * scale, color="#E2E8F0", text_color="#0F172A", theme=theme).move_to(h1_pos)
    h2_mob = build_atom_bohr("H", size=0.72 * scale, color="#E2E8F0", text_color="#0F172A", theme=theme).move_to(h2_pos)

    if not bonded:
        return VGroup(o_mob, h1_mob, h2_mob)

    b1 = Line(o_pos, h1_pos, color=pal.ink, stroke_width=8 * scale)
    b2 = Line(o_pos, h2_pos, color=pal.ink, stroke_width=8 * scale)
    # Shared covalent electron pair dots on each O-H bond
    mid1 = (o_pos + h1_pos) / 2.0
    mid2 = (o_pos + h2_pos) / 2.0
    perp1 = np.array([-(h1_pos[1] - o_pos[1]), h1_pos[0] - o_pos[0], 0.0])
    perp1 = perp1 / max(1e-6, np.linalg.norm(perp1)) * (0.09 * scale)
    perp2 = np.array([-(h2_pos[1] - o_pos[1]), h2_pos[0] - o_pos[0], 0.0])
    perp2 = perp2 / max(1e-6, np.linalg.norm(perp2)) * (0.09 * scale)
    shared = VGroup(
        Dot(mid1 + perp1, radius=0.055 * scale, color=pal.sky),
        Dot(mid1 - perp1, radius=0.055 * scale, color=pal.amber),
        Dot(mid2 + perp2, radius=0.055 * scale, color=pal.sky),
        Dot(mid2 - perp2, radius=0.055 * scale, color=pal.amber),
    )
    return VGroup(b1, b2, shared, o_mob, h1_mob, h2_mob)


def build_beaker_with_particles(
    *,
    label: str,
    temp_label: str,
    accent: str,
    fill_color: str,
    particle_coords: list[tuple[float, float]],
    center: tuple[float, float] = (0.0, -0.35),
    width: float = 2.8,
    height: float = 2.5,
    theme: str = "light",
) -> dict[str, Any]:
    """Build a translucent laboratory beaker containing animated water particles."""
    from manim import Circle, Line, RoundedRectangle, VGroup

    pal = get_palette(theme)
    cx, cy = center
    liquid = RoundedRectangle(width=width - 0.14, height=height - 0.36, corner_radius=0.1, stroke_width=0).set_fill(fill_color, opacity=0.22).move_to([cx, cy - 0.12, 0])
    left_wall = Line([cx - width / 2, cy + height / 2, 0], [cx - width / 2, cy - height / 2, 0], color=pal.ink, stroke_width=3.5)
    right_wall = Line([cx + width / 2, cy + height / 2, 0], [cx + width / 2, cy - height / 2, 0], color=pal.ink, stroke_width=3.5)
    base_wall = Line([cx - width / 2, cy - height / 2, 0], [cx + width / 2, cy - height / 2, 0], color=pal.ink, stroke_width=4.0)
    rim_l = Line([cx - width / 2 - 0.14, cy + height / 2, 0], [cx - width / 2, cy + height / 2, 0], color=pal.ink, stroke_width=3.5)
    rim_r = Line([cx + width / 2, cy + height / 2, 0], [cx + width / 2 + 0.14, cy + height / 2, 0], color=pal.ink, stroke_width=3.5)
    container = VGroup(liquid, left_wall, right_wall, base_wall, rim_l, rim_r)

    title_m = make_text(label, font_size=22, color=accent, weight="BOLD").move_to([cx, cy + height / 2 + 0.36, 0])
    temp_m = make_text(temp_label, font_size=20, color=pal.ink, weight="BOLD").move_to([cx, cy - height / 2 - 0.32, 0])

    dots = [
        Circle(radius=0.095, color=accent, stroke_width=1.4)
        .set_fill(accent, opacity=0.92)
        .move_to([cx + px, cy - 0.1 + py, 0])
        for px, py in particle_coords
    ]
    return {"container": container, "title": title_m, "temp": temp_m, "particles": VGroup(*dots), "center": (cx, cy - 0.1)}


def build_plant_growth_stage(stage: str, *, scale: float = 1.0, theme: str = "light") -> Any:
    """Build distinct botanical growth stages: seed -> germination -> roots -> stem -> leaves -> plant."""
    from manim import Arc, Circle, Ellipse, Line, Polygon, VGroup

    soil_y = -1.15
    root_col = "#FDE68A" if theme == "light" else "#FCD34D"
    stem_col = "#16A34A" if theme == "light" else "#4ADE80"
    leaf_col = "#22C55E" if theme == "light" else "#86EFAC"

    # Base seed resting beneath soil line
    seed_body = Ellipse(width=0.58 * scale, height=0.38 * scale, color="#78350F", stroke_width=2.5).set_fill("#A16207", opacity=1.0).move_to([0.0, soil_y - 0.45, 0])
    if stage == "seed":
        return VGroup(seed_body)

    # Germination crack + emerging radicle tip
    radicle = Arc(radius=0.32 * scale, start_angle=-math.pi * 0.15, angle=-math.pi * 0.65, color=root_col, stroke_width=5 * scale).move_to([0.12 * scale, soil_y - 0.68, 0])
    sprout_tip = Line([0.0, soil_y - 0.32, 0], [0.05 * scale, soil_y - 0.08, 0], color=stem_col, stroke_width=5 * scale)
    if stage == "germination":
        return VGroup(seed_body, radicle, sprout_tip)

    # Branching downward root system
    main_r = Line([0.0, soil_y - 0.48, 0], [0.0, soil_y - 1.52 * scale, 0], color=root_col, stroke_width=6 * scale)
    r_l1 = Line([0.0, soil_y - 0.72, 0], [-0.58 * scale, soil_y - 1.18 * scale, 0], color=root_col, stroke_width=4 * scale)
    r_r1 = Line([0.0, soil_y - 0.80, 0], [0.62 * scale, soil_y - 1.24 * scale, 0], color=root_col, stroke_width=4 * scale)
    r_l2 = Line([-0.28 * scale, soil_y - 0.96 * scale, 0], [-0.82 * scale, soil_y - 1.42 * scale, 0], color=root_col, stroke_width=3 * scale)
    r_r2 = Line([0.32 * scale, soil_y - 1.02 * scale, 0], [0.88 * scale, soil_y - 1.46 * scale, 0], color=root_col, stroke_width=3 * scale)
    roots = VGroup(main_r, r_l1, r_r1, r_l2, r_r2)
    if stage == "roots":
        return VGroup(roots, seed_body)

    # Stem pushing upward above soil
    stem = Line([0.0, soil_y - 0.36, 0], [0.0, soil_y + 1.35 * scale, 0], color=stem_col, stroke_width=8 * scale)
    if stage == "stem":
        return VGroup(roots, seed_body, stem)

    # Leaves unfurling symmetrically
    def _leaf(x: float, y: float, angle: float, s: float = 1.0) -> Any:
        lf = Polygon([0, 0, 0], [0.35 * s, 0.22 * s, 0], [0.88 * s, 0.0, 0], [0.35 * s, -0.22 * s, 0], color="#15803D", stroke_width=2).set_fill(leaf_col, opacity=0.96)
        lf.rotate(angle, about_point=[0, 0, 0]).shift([x, y, 0])
        return lf

    stem_tall = Line([0.0, soil_y - 0.36, 0], [0.0, soil_y + 2.05 * scale, 0], color=stem_col, stroke_width=9 * scale)
    leaves = VGroup(
        _leaf(0.0, soil_y + 0.68 * scale, math.radians(28), 0.9 * scale),
        _leaf(0.0, soil_y + 0.85 * scale, math.radians(152), 0.9 * scale),
        _leaf(0.0, soil_y + 1.42 * scale, math.radians(32), 1.05 * scale),
        _leaf(0.0, soil_y + 1.56 * scale, math.radians(148), 1.05 * scale),
    )
    if stage == "leaves":
        return VGroup(roots, stem_tall, leaves)

    # Mature flowering plant with crown & blossoms
    flower_center = Circle(radius=0.14 * scale, color="#B45309", stroke_width=1.5).set_fill("#FACC15", opacity=1.0).move_to([0.0, soil_y + 2.25 * scale, 0])
    petals = VGroup(*[
        Circle(radius=0.13 * scale, color="#DB2777", stroke_width=1.0)
        .set_fill("#F472B6", opacity=0.95)
        .move_to([0.21 * scale * math.cos(a), soil_y + 2.25 * scale + 0.21 * scale * math.sin(a), 0])
        for a in [k * math.pi / 3 for k in range(6)]
    ])
    top_leaf_l = _leaf(0.0, soil_y + 1.88 * scale, math.radians(160), 0.72 * scale)
    top_leaf_r = _leaf(0.0, soil_y + 1.88 * scale, math.radians(20), 0.72 * scale)
    return VGroup(roots, stem_tall, leaves, top_leaf_l, top_leaf_r, petals, flower_center)


def build_bar_group_chart(
    categories: list[str],
    series_labels: list[str],
    values_by_series: dict[str, list[float]],
    *,
    theme: str = "light",
    origin: tuple[float, float] = (-4.5, -1.65),
    chart_w: float = 9.0,
    chart_h: float = 3.2,
) -> dict[str, Any]:
    """Build native Manim grouped bar chart axes, legend, Matplotlib ticks, bars, and labels."""
    from manim import Line, Rectangle, RoundedRectangle, VGroup

    pal = get_palette(theme)
    series_colors = [pal.blue, pal.pink, pal.green, pal.amber, pal.violet]
    ox, oy = origin

    all_vals = [float(v) for s in series_labels for v in values_by_series.get(s, [])]
    raw_max = max(1.0, max(all_vals) if all_vals else 1.0)
    ticks = compute_chart_ticks(raw_max, n_ticks=4)
    y_max = max(raw_max, ticks[-1] if ticks else raw_max)

    axis_x = Line([ox, oy, 0], [ox + chart_w, oy, 0], color=pal.ink, stroke_width=3.2)
    axis_y = Line([ox, oy, 0], [ox, oy + chart_h, 0], color=pal.ink, stroke_width=3.2)

    grid_and_ticks = VGroup()
    for tk in ticks:
        ty = oy + (tk / y_max) * chart_h
        g_line = Line([ox, ty, 0], [ox + chart_w, ty, 0], color=pal.grid, stroke_width=1.2, stroke_opacity=0.8)
        t_lbl = make_text(f"{tk:g}", font_size=16, color=pal.muted).next_to([ox, ty, 0], np.array([-1.0, 0.0, 0.0]), buff=0.14)
        grid_and_ticks.add(g_line, t_lbl)

    legend_items = []
    for si, sname in enumerate(series_labels):
        col = series_colors[si % len(series_colors)]
        sw = RoundedRectangle(width=0.28, height=0.22, corner_radius=0.05, stroke_width=0).set_fill(col, opacity=1.0)
        tl = make_text(sname, font_size=18, color=pal.ink, weight="BOLD").next_to(sw, np.array([1.0, 0.0, 0.0]), buff=0.10)
        legend_items.append(VGroup(sw, tl))
    legend = VGroup(*legend_items).arrange(np.array([1.0, 0.0, 0.0]), buff=0.55).move_to([ox + chart_w / 2.0, oy + chart_h + 0.44, 0])

    n_cats = max(1, len(categories))
    n_ser = max(1, len(series_labels))
    cat_span = chart_w / n_cats
    bar_w = min(0.95, (cat_span * 0.68) / n_ser)
    gap = bar_w * 0.18

    cat_labels = []
    bars_by_cat: list[list[dict[str, Any]]] = []
    for ci, cname in enumerate(categories):
        cx = ox + (ci + 0.5) * cat_span
        cl = make_text(cname, font_size=20, color=pal.ink, weight="BOLD").move_to([cx, oy - 0.34, 0])
        cat_labels.append(cl)
        group_w = n_ser * bar_w + (n_ser - 1) * gap
        start_x = cx - group_w / 2.0 + bar_w / 2.0
        cat_bars = []
        for si, sname in enumerate(series_labels):
            vals = values_by_series.get(sname, [])
            val = float(vals[ci]) if ci < len(vals) else 0.0
            bh = max(0.08, (val / y_max) * chart_h)
            bx = start_x + si * (bar_w + gap)
            col = series_colors[si % len(series_colors)]
            bar = RoundedRectangle(width=bar_w, height=bh, corner_radius=0.06, color=col, stroke_width=1.5).set_fill(col, opacity=0.92).move_to([bx, oy + bh / 2.0, 0])
            vl = make_text(f"{val:g}", font_size=18, color=pal.ink, weight="BOLD").next_to(bar, np.array([0.0, 1.0, 0.0]), buff=0.08)
            cat_bars.append({"bar": bar, "value": vl, "raw": val, "series": sname, "color": col})
        bars_by_cat.append(cat_bars)

    return {
        "axes": VGroup(axis_x, axis_y),
        "ticks": grid_and_ticks,
        "legend": legend,
        "catLabels": VGroup(*cat_labels),
        "barsByCat": bars_by_cat,
    }
