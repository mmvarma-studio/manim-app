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
