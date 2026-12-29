"""Verified MiKTeX MathTex/Tex wrapper with seamless per-expression Unicode fallback."""

from __future__ import annotations

import os
import re
import shutil
from typing import Any


def _latex_bin_available() -> bool:
    if os.environ.get("MANIM_DISABLE_LATEX") == "1":
        return False
    if shutil.which("latex") and shutil.which("dvisvgm"):
        return True
    miktex_dir = r"C:\Program Files\MiKTeX\miktex\bin\x64"
    if os.path.isfile(os.path.join(miktex_dir, "latex.exe")) and os.path.isfile(os.path.join(miktex_dir, "dvisvgm.exe")):
        if miktex_dir not in os.environ.get("PATH", ""):
            os.environ["PATH"] = miktex_dir + os.pathsep + os.environ.get("PATH", "")
        return True
    return False


def latex_to_unicode_clean(expr: str) -> str:
    out = expr
    out = re.sub(r"\\frac\{([^}]+)\}\{([^}]+)\}", r"(\1/\2)", out)
    out = re.sub(r"\\sqrt\{([^}]+)\}", r"√(\1)", out)
    out = out.replace("\\cdot", "·").replace("\\times", "×").replace("\\div", "÷")
    out = out.replace("\\approx", "≈").replace("\\rightarrow", "→").replace("\\to", "→")
    out = out.replace("\\vec{v}", "v⃗").replace("\\vec{a}", "a⃗").replace("\\vec{F}", "F⃗")
    out = out.replace("\\left", "").replace("\\right", "")
    out = out.replace("\\,", " ").replace("\\;", " ").replace("\\text{", "").replace("}", "")
    out = out.replace("^{2}", "²").replace("^2", "²").replace("^{3}", "³").replace("^3", "³")
    out = out.replace("_{1}", "₁").replace("_{2}", "₂").replace("_1", "₁").replace("_2", "₂")
    out = out.replace("{", "").replace("}", "").replace("\\", "")
    return re.sub(r"\s+", " ", out).strip()


def make_text(content: str, *, font_size: int = 24, color: str = "#0F172A", weight: str = "NORMAL", max_chars: int = 80) -> Any:
    from manim import Text

    shown = content.strip()
    if len(shown) > max_chars:
        shown = shown[: max_chars - 1].rstrip() + "…"
    if not shown:
        shown = " "
    font = "Noto Sans Telugu" if any(0x0C00 <= ord(c) <= 0x0C7F for c in shown) else "Sans"
    try:
        return Text(shown, font=font, font_size=font_size, color=color, weight=weight)
    except Exception:
        return Text(shown, font_size=font_size, color=color)


def make_text_formula(unicode_text: str, *, font_size: int = 34, color: str = "#0F172A") -> Any:
    return make_text(unicode_text, font_size=font_size, color=color, weight="BOLD", max_chars=96)


def make_formula(
    latex: str,
    fallback_unicode: str | None = None,
    *,
    font_size: int = 40,
    color: str = "#0F172A",
    use_latex: bool = True,
) -> Any:
    """Render equation with MiKTeX MathTex when available; fall back cleanly to Unicode Text."""
    from manim import MathTex

    if use_latex and _latex_bin_available():
        try:
            mob = MathTex(latex, font_size=font_size, color=color)
            return mob
        except Exception:
            pass
    uni = fallback_unicode or latex_to_unicode_clean(latex)
    return make_text_formula(uni, font_size=max(20, int(font_size * 0.78)), color=color)
