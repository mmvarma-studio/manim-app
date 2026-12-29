"""Verify real runtime toolchain detection and scientific library smoke probes."""

from __future__ import annotations

from engine.toolchain import probe_toolchain, select_tools_for_prompt


def test_toolchain_probe_reports_real_libraries() -> None:
    report = probe_toolchain(force_refresh=True, run_latex_test=False)
    assert report["ok"] is True
    assert report["missingRequired"] == []
    checks = report["checks"]
    for req in ("python", "manim", "ffmpeg", "ffprobe", "cairo", "pango", "numpy"):
        assert checks[req]["available"] is True, f"Required tool missing: {req}"
    # Newly installed scientific libs
    for lib in ("sympy", "scipy", "matplotlib", "pymunk", "networkx", "pillow"):
        assert checks[lib]["available"] is True, f"Scientific lib failed probe: {lib} -> {checks[lib]}"


def test_tool_selection_is_domain_specific() -> None:
    math_tools = select_tools_for_prompt(domains=["algebra"], has_formulas=True)
    assert "sympy" in math_tools and "latex" in math_tools
    assert "pymunk" not in math_tools

    phys_tools = select_tools_for_prompt(domains=["physics"], needs_physics_sim=True)
    assert "numpy" in phys_tools and "pymunk" in phys_tools

    chart_tools = select_tools_for_prompt(domains=["statistics"], needs_chart=True)
    assert "matplotlib" in chart_tools
    assert "rdkit" not in chart_tools

    chem_tools = select_tools_for_prompt(domains=["chemistry"], needs_chemistry=True, toolchain_checks={"rdkit": {"available": False, "fallback": "builtin_vsepr_builder"}})
    assert "builtin_vsepr_builder" in chem_tools
