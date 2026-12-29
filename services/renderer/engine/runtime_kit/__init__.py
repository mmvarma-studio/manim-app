"""Reusable deterministic Manim runtime helpers imported by generated scene code.

Provides unified Light (#F8FAFC) & 3Blue1Brown-inspired Dark (#0F172A) themes,
verified MiKTeX MathTex with seamless Unicode fallback, 79+ SVG & domain procedural
asset builders, NumPy/SciPy/Pymunk/Matplotlib/NetworkX bridges, and safe framing.
"""

from .assets import (
    build_atom_bohr,
    build_bar_group_chart,
    build_beaker_with_particles,
    build_plant_growth_stage,
    build_water_molecule,
    load_visual_asset,
)
from .math_tex import make_formula, make_text, make_text_formula
from .simulations import (
    simulate_curved_path_motion,
    simulate_free_fall_track,
    simulate_thermal_particles,
)
from .theme import (
    ThemePalette,
    add_background,
    add_caption_bar,
    add_header,
    add_tag,
    clamp_pos,
    get_palette,
)

__all__ = [
    "ThemePalette",
    "add_background",
    "add_caption_bar",
    "add_header",
    "add_tag",
    "build_atom_bohr",
    "build_bar_group_chart",
    "build_beaker_with_particles",
    "build_plant_growth_stage",
    "build_water_molecule",
    "clamp_pos",
    "get_palette",
    "load_visual_asset",
    "make_formula",
    "make_text",
    "make_text_formula",
    "simulate_curved_path_motion",
    "simulate_free_fall_track",
    "simulate_thermal_particles",
]
