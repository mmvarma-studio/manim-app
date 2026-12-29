"""Automatic deterministic tool selection layer.

Selects only the libraries actually required for a given prompt's domains,
formulas, simulations, charts, and 3D needs — never loads unused heavy engines.
"""

from __future__ import annotations

from typing import Any

TOOL_PROFILES: dict[str, list[str]] = {
    "mathematics": ["manim", "sympy", "numpy", "latex", "cairo", "pango"],
    "algebra": ["manim", "sympy", "numpy", "latex"],
    "calculus": ["manim", "sympy", "numpy", "scipy", "latex"],
    "statistics": ["manim", "numpy", "matplotlib", "latex"],
    "physics": ["manim", "numpy", "scipy", "latex"],
    "physics_dynamics": ["manim", "numpy", "scipy", "pymunk", "latex"],
    "chemistry": ["manim", "latex", "numpy"],
    "biology": ["manim", "svg", "cairo", "pango"],
    "computer_science": ["manim", "networkx", "svg", "cairo", "pango"],
    "engineering": ["manim", "numpy", "scipy", "pymunk", "svg"],
    "geography": ["manim", "svg", "cairo", "pango"],
    "economics": ["manim", "numpy", "matplotlib", "latex"],
    "astronomy": ["manim", "numpy", "scipy", "latex"],
    "general": ["manim", "svg", "cairo", "pango"],
    "general_science": ["manim", "svg", "cairo", "pango"],
}


def select_tools_for_prompt(
    *,
    domains: list[str],
    has_formulas: bool = False,
    needs_physics_sim: bool = False,
    needs_chart: bool = False,
    needs_graph_layout: bool = False,
    needs_3d: bool = False,
    needs_chemistry: bool = False,
    toolchain_checks: dict[str, Any] | None = None,
) -> list[str]:
    """Return ordered deduplicated tool IDs actually justified by the prompt."""
    selected: list[str] = []

    def _add(tool: str) -> None:
        if tool not in selected:
            selected.append(tool)

    _add("manim")
    for d in domains or ["general"]:
        for t in TOOL_PROFILES.get(d, TOOL_PROFILES["general"]):
            _add(t)

    if has_formulas:
        _add("sympy")
        _add("latex")
    if needs_physics_sim:
        _add("numpy")
        _add("scipy")
        _add("pymunk")
    if needs_chart:
        _add("numpy")
        _add("matplotlib")
    if needs_graph_layout:
        _add("networkx")
    if needs_3d:
        _add("manim_3d")
    if needs_chemistry:
        if toolchain_checks and (toolchain_checks.get("rdkit") or {}).get("available"):
            _add("rdkit")
        else:
            _add("builtin_vsepr_builder")

    # Reflect honest runtime fallbacks when optional packages are absent
    if toolchain_checks:
        resolved: list[str] = []
        for tool in selected:
            info = toolchain_checks.get(tool)
            if info and not info.get("available") and info.get("fallback"):
                fb = str(info["fallback"])
                if fb not in resolved:
                    resolved.append(fb)
            else:
                if tool not in resolved:
                    resolved.append(tool)
        return resolved

    return selected
