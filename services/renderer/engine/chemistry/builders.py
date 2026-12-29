"""ChemistryAnimationLibrary: bright 2D Manim builders for atoms, molecules, & lab equipment."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from engine.chemistry.registries import ELEMENT_REGISTRY, MOLECULE_REGISTRY


def make_atom_sphere(symbol: str, radius: float = 0.34, charge: str = "", font_scale: float = 1.0) -> Any:
    """Build a CPK-colored atom sphere with dark stroke so light atoms (like H) pop on #F8FAFC."""
    from manim import Circle, Text, VGroup

    el = ELEMENT_REGISTRY.get(symbol, ELEMENT_REGISTRY["C"])
    text_color = "#0F172A" if symbol in {"H", "He", "Be", "B", "S", "Al", "Li", "F"} else "#FFFFFF"
    sphere = Circle(radius=radius, color=el.stroke, stroke_width=3).set_fill(el.color, opacity=1.0)
    lbl = Text(f"{symbol}{charge}", font_size=max(14, int(radius * 58 * font_scale)), color=text_color, weight="BOLD")
    lbl.move_to(sphere.get_center())
    return VGroup(sphere, lbl)


def make_molecule(mol_id: str, scale: float = 1.0, show_formula: bool = True) -> Any:
    """Build a geometrically accurate 2D molecule with bonds and labeled CPK atoms."""
    from manim import DashedLine, Line, Text, VGroup

    spec = MOLECULE_REGISTRY[mol_id]
    bonds_grp = VGroup()
    for edge in spec.bonds:
        a = spec.atoms[edge.a]
        b = spec.atoms[edge.b]
        p1 = np.array([a.x, a.y, 0.0])
        p2 = np.array([b.x, b.y, 0.0])
        if edge.bond_type == "double":
            vec = p2 - p1
            perp = np.array([-vec[1], vec[0], 0.0])
            norm = np.linalg.norm(perp) or 1.0
            off = perp / norm * 0.08
            bonds_grp.add(Line(p1 + off, p2 + off, color="#334155", stroke_width=4.5))
            bonds_grp.add(Line(p1 - off, p2 - off, color="#334155", stroke_width=4.5))
        elif edge.bond_type == "ionic":
            bonds_grp.add(DashedLine(p1, p2, color="#7C3AED", stroke_width=4, dash_length=0.09))
        else:
            bonds_grp.add(Line(p1, p2, color="#334155", stroke_width=5.5))

    atoms_grp = VGroup(*[
        make_atom_sphere(node.symbol, radius=node.radius, charge=node.charge).move_to(np.array([node.x, node.y, 0.0]))
        for node in spec.atoms
    ])
    core = VGroup(bonds_grp, atoms_grp)
    if show_formula:
        ft = Text(spec.formula, font_size=22, color="#0F172A", weight="BOLD").next_to(core, np.array([0, -1, 0]), buff=0.18)
        core.add(ft)
    return core.scale(scale)


def make_bohr_atom(symbol: str = "C", scale: float = 1.0) -> tuple[Any, list[Any], Any]:
    """Build a simplified Bohr model returning (full_group, electron_dots, nucleus_group)."""
    from manim import Circle, Dot, Text, VGroup

    el = ELEMENT_REGISTRY.get(symbol, ELEMENT_REGISTRY["C"])
    nuc_bg = Circle(radius=0.58, color="#991B1B", stroke_width=3).set_fill("#FEE2E2", opacity=1.0)
    # Representative nucleons inside nucleus circle
    p_lbl = Text(f"{el.protons}p⁺", font_size=18, color="#DC2626", weight="BOLD").move_to(np.array([0, 0.14, 0]))
    n_lbl = Text(f"{el.neutrons}n⁰", font_size=18, color="#475569", weight="BOLD").move_to(np.array([0, -0.16, 0]))
    nucleus = VGroup(nuc_bg, p_lbl, n_lbl)

    shells_grp = VGroup()
    electrons: list[Any] = []
    for s_idx, count in enumerate(el.shells):
        rad = 1.15 + s_idx * 0.68
        ring = Circle(radius=rad, color="#64748B", stroke_width=2.5).set_stroke(opacity=0.8)
        shells_grp.add(ring)
        for k in range(count):
            ang = math.pi / 2.0 + (2.0 * math.pi * k) / count
            pos = np.array([math.cos(ang) * rad, math.sin(ang) * rad, 0.0])
            e_dot = Dot(pos, radius=0.12, color="#2563EB")
            e_dot.set_stroke("#1E3A8A", width=1.5)
            electrons.append(e_dot)

    e_grp = VGroup(*electrons)
    full = VGroup(shells_grp, nucleus, e_grp).scale(scale)
    return full, electrons, nucleus


def make_lab_beaker(liquid_color: str = "#38BDF8", fill_ratio: float = 0.55, scale: float = 1.0) -> Any:
    """Crisp flat-vector laboratory beaker for Chemistry experiments."""
    from manim import Line, Rectangle, VGroup

    w, h = 1.2, 1.5
    liq_h = max(0.1, h * min(0.85, max(0.1, fill_ratio)))
    liq = Rectangle(width=w - 0.08, height=liq_h, color=liquid_color, stroke_width=0).set_fill(liquid_color, opacity=0.7)
    liq.move_to(np.array([0, -h / 2 + liq_h / 2 + 0.04, 0]))
    left = Line(np.array([-w / 2, h / 2, 0]), np.array([-w / 2, -h / 2, 0]), color="#334155", stroke_width=4)
    bottom = Line(np.array([-w / 2, -h / 2, 0]), np.array([w / 2, -h / 2, 0]), color="#334155", stroke_width=4)
    right = Line(np.array([w / 2, -h / 2, 0]), np.array([w / 2, h / 2, 0]), color="#334155", stroke_width=4)
    lip_l = Line(np.array([-w / 2 - 0.08, h / 2, 0]), np.array([-w / 2, h / 2, 0]), color="#334155", stroke_width=4)
    lip_r = Line(np.array([w / 2, h / 2, 0]), np.array([w / 2 + 0.08, h / 2, 0]), color="#334155", stroke_width=4)
    return VGroup(liq, left, bottom, right, lip_l, lip_r).scale(scale)


def make_ph_scale_bar(width: float = 10.5, height: float = 0.72) -> Any:
    """Build a 0–14 universal indicator pH bar with Acid / Neutral / Base labels."""
    from manim import Rectangle, Text, VGroup
    from engine.chemistry.registries import PH_SCALE_COLORS

    cell_w = width / 15.0
    cells = VGroup()
    for val in range(15):
        cx = -width / 2 + cell_w * (val + 0.5)
        box = (
            Rectangle(width=cell_w - 0.04, height=height, color="#FFFFFF", stroke_width=1.5)
            .set_fill(PH_SCALE_COLORS[val], opacity=0.95)
            .move_to(np.array([cx, 0.0, 0.0]))
        )
        num = Text(str(val), font_size=18, color="#FFFFFF", weight="BOLD").move_to(box.get_center())
        cells.add(VGroup(box, num))

    acid_lbl = Text("← Strong Acid   (pH < 7)", font_size=17, color="#DC2626", weight="BOLD").move_to(np.array([-width * 0.28, -height * 0.85, 0.0]))
    neut_lbl = Text("Neutral (7)", font_size=17, color="#16A34A", weight="BOLD").move_to(np.array([0.0, -height * 0.85, 0.0]))
    base_lbl = Text("(pH > 7)   Strong Base →", font_size=17, color="#6D28D9", weight="BOLD").move_to(np.array([width * 0.28, -height * 0.85, 0.0]))
    return VGroup(cells, acid_lbl, neut_lbl, base_lbl)


def make_dropper(drop_color: str = "#DC2626", scale: float = 1.0) -> tuple[Any, Any]:
    """Return (dropper_group, droplet_dot)."""
    from manim import Circle, Dot, Polygon, RoundedRectangle, VGroup

    bulb = RoundedRectangle(corner_radius=0.14, width=0.34, height=0.45, color="#334155", stroke_width=2.5).set_fill("#94A3B8", opacity=0.95).move_to(np.array([0, 0.52, 0]))
    stem = Polygon(
        np.array([-0.1, 0.30, 0]),
        np.array([0.1, 0.30, 0]),
        np.array([0.03, -0.25, 0]),
        np.array([-0.03, -0.25, 0]),
        color="#334155",
        stroke_width=2.5,
    ).set_fill("#E2E8F0", opacity=0.8)
    tip_liquid = Circle(radius=0.055, stroke_width=0).set_fill(drop_color, opacity=0.95).move_to(np.array([0, -0.22, 0]))
    drop = Dot(np.array([0, -0.34, 0]), radius=0.08, color=drop_color)
    return VGroup(bulb, stem, tip_liquid).scale(scale), drop.scale(scale)


def make_energy_diagram(kind: str = "exothermic", width: float = 4.6, height: float = 2.6) -> Any:
    """Build a crisp Exothermic (ΔH < 0) or Endothermic (ΔH > 0) reaction energy curve."""
    from manim import Arrow, DashedLine, Line, Text, VGroup, VMobject

    ox, oy = -width / 2, -height / 2
    y_axis = Arrow(np.array([ox, oy, 0]), np.array([ox, oy + height, 0]), buff=0, color="#334155", stroke_width=3.5)
    x_axis = Arrow(np.array([ox, oy, 0]), np.array([ox + width, oy, 0]), buff=0, color="#334155", stroke_width=3.5)
    y_lbl = Text("Energy", font_size=15, color="#475569").move_to(np.array([ox + 0.45, oy + height + 0.16, 0]))
    x_lbl = Text("Reaction Progress", font_size=14, color="#475569").move_to(np.array([ox + width / 2, oy - 0.25, 0]))

    is_exo = kind == "exothermic"
    curve_color = "#DC2626" if is_exo else "#2563EB"
    if is_exo:
        pts = [
            np.array([ox + 0.25, oy + 1.45, 0]),
            np.array([ox + 1.1, oy + 1.45, 0]),
            np.array([ox + 1.85, oy + 2.25, 0]),
            np.array([ox + 2.8, oy + 0.65, 0]),
            np.array([ox + 4.15, oy + 0.65, 0]),
        ]
        dh_txt = "ΔH < 0 (Releases Heat)"
        dh_y1, dh_y2 = oy + 1.45, oy + 0.65
    else:
        pts = [
            np.array([ox + 0.25, oy + 0.65, 0]),
            np.array([ox + 1.1, oy + 0.65, 0]),
            np.array([ox + 1.85, oy + 2.25, 0]),
            np.array([ox + 2.8, oy + 1.45, 0]),
            np.array([ox + 4.15, oy + 1.45, 0]),
        ]
        dh_txt = "ΔH > 0 (Absorbs Heat)"
        dh_y1, dh_y2 = oy + 0.65, oy + 1.45

    curve = VMobject(color=curve_color, stroke_width=5)
    curve.set_points_smoothly(pts)
    base_dash = DashedLine(np.array([ox + 0.25, dh_y1, 0]), np.array([ox + 3.6, dh_y1, 0]), color="#94A3B8", stroke_width=2)
    dh_arrow = Arrow(
        np.array([ox + 3.55, dh_y1, 0]),
        np.array([ox + 3.55, dh_y2, 0]),
        buff=0.02,
        color=curve_color,
        stroke_width=4,
    )
    title = Text("Exothermic" if is_exo else "Endothermic", font_size=20, color=curve_color, weight="BOLD").move_to(
        np.array([0.0, oy + height + 0.45, 0.0])
    )
    tag = Text(dh_txt, font_size=15, color=curve_color, weight="BOLD").move_to(np.array([0.0, oy - 0.56, 0.0]))
    ea_lbl = Text("Eₐ", font_size=16, color="#334155", weight="BOLD").move_to(np.array([ox + 1.85, oy + 2.48, 0]))
    r_lbl = Text("Reactants", font_size=13, color="#334155").move_to(np.array([ox + 0.68, dh_y1 + (0.22 if is_exo else -0.22), 0]))
    p_lbl = Text("Products", font_size=13, color="#334155").move_to(np.array([ox + 3.55, dh_y2 + (-0.22 if is_exo else 0.22), 0]))
    _ = Line  # keep clean
    return VGroup(y_axis, x_axis, y_lbl, x_lbl, base_dash, curve, dh_arrow, title, tag, ea_lbl, r_lbl, p_lbl)
