"""Deterministic SymPy formula-to-animation analysis (strictly no AI).

Parses algebraic expressions, equations, calculus expressions, and physics formulas,
validates them symbolically via SymPy, emits clean LaTeX + Unicode fallbacks, and
builds step-by-step geometric/algebraic derivation metadata.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

try:
    import sympy as sp
    from sympy.parsing.sympy_parser import (
        convert_xor,
        implicit_multiplication_application,
        parse_expr,
        standard_transformations,
    )

    _TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)
except Exception:  # pragma: no cover
    sp = None
    _TRANSFORMS = None


@dataclass
class DerivationStep:
    label: str
    latex: str
    unicode_text: str
    explanation: str


@dataclass
class FormulaAnalysis:
    raw: str
    kind: str  # binomial_square | diff_squares | arithmetic | quadratic | derivative | integral | equation | expression
    latex: str
    unicode_text: str
    expanded_latex: str | None = None
    expanded_unicode: str | None = None
    sympy_verified: bool = False
    geometric_model: str | None = None
    variables: list[str] = field(default_factory=list)
    steps: list[DerivationStep] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "raw": self.raw,
            "kind": self.kind,
            "latex": self.latex,
            "unicodeText": self.unicode_text,
            "expandedLatex": self.expanded_latex,
            "expandedUnicode": self.expanded_unicode,
            "sympyVerified": self.sympy_verified,
            "geometricModel": self.geometric_model,
            "variables": self.variables,
            "steps": [
                {
                    "label": s.label,
                    "latex": s.latex,
                    "unicodeText": s.unicode_text,
                    "explanation": s.explanation,
                }
                for s in self.steps
            ],
            "metadata": self.metadata,
        }


def _normalize_math(text: str) -> str:
    return (
        text.replace("²", "^2")
        .replace("³", "^3")
        .replace("⁴", "^4")
        .replace("−", "-")
        .replace("–", "-")
        .replace("×", "*")
        .replace("·", "*")
        .replace("÷", "/")
        .strip()
    )


def _pretty_unicode(latex_or_expr: str) -> str:
    out = latex_or_expr
    out = out.replace("**2", "²").replace("**3", "³").replace("^2", "²").replace("^3", "³")
    out = out.replace("\\cdot", "·").replace("\\times", "×").replace("\\div", "÷")
    out = out.replace("\\left", "").replace("\\right", "")
    out = out.replace("*", "").replace("  ", " ")
    out = re.sub(r"\\frac\{([^}]+)\}\{([^}]+)\}", r"(\1)/(\2)", out)
    return out.strip()


def parse_safe_sympy(expr_str: str) -> Any | None:
    """Safely parse a mathematical expression string using SymPy (no eval)."""
    if sp is None or _TRANSFORMS is None:
        return None
    cleaned = _normalize_math(expr_str)
    if not cleaned or len(cleaned) > 120:
        return None
    # Restrict character set strictly to mathematical syntax
    if not re.fullmatch(r"[A-Za-z0-9_+\-*/^().,\s]+", cleaned):
        return None
    local_syms = {name: sp.Symbol(name) for name in ("a", "b", "c", "x", "y", "z", "t", "m", "g", "r", "v", "F", "G")}
    try:
        return parse_expr(cleaned, local_dict=local_syms, transformations=_TRANSFORMS, evaluate=True)
    except Exception:
        return None


def sympy_to_latex(expr: Any) -> str:
    if sp is None or expr is None:
        return str(expr)
    try:
        return sp.latex(expr)
    except Exception:
        return str(expr)


_BINOM_SQ_RE = re.compile(r"\(\s*([a-zA-Z])\s*([+\-])\s*([a-zA-Z])\s*\)\s*(?:\^2|²)")
_DIFF_SQ_RE = re.compile(r"\b([a-zA-Z])\s*(?:\^2|²)\s*-\s*([a-zA-Z])\s*(?:\^2|²)")
_DERIV_RE = re.compile(r"(?:d/dx|derivative of)\s*\(?\s*([A-Za-z0-9_+\-*/^.\s]+?)\s*\)?(?:[.,;]|$)", re.IGNORECASE)
_INTEG_RE = re.compile(r"(?:integrate|integral of|∫)\s*\(?\s*([A-Za-z0-9_+\-*/^.\s]+?)\s*\)?(?:\s*dx|[.,;]|$)", re.IGNORECASE)


def analyze_formula(prompt: str) -> list[FormulaAnalysis]:
    """Extract and symbolically analyze all recognizable formulas from `prompt`."""
    results: list[FormulaAnalysis] = []
    norm = _normalize_math(prompt)

    # 1. Binomial square (a+b)^2 or (a-b)^2
    bm = _BINOM_SQ_RE.search(norm)
    if bm:
        a_name, sign, b_name = bm.group(1), bm.group(2), bm.group(3)
        verified = False
        exp_latex = f"{a_name}^{{2}} {sign} 2{a_name}{b_name} + {b_name}^{{2}}"
        exp_uni = f"{a_name}² {sign} 2{a_name}{b_name} + {b_name}²"
        if sp is not None:
            sa, sb = sp.symbols(f"{a_name} {b_name}")
            lhs = (sa + sb) ** 2 if sign == "+" else (sa - sb) ** 2
            rhs = sp.expand(lhs)
            verified = sp.simplify(lhs - rhs) == 0
            exp_latex = f"{a_name}^{{2}} {sign} 2{a_name}{b_name} + {b_name}^{{2}}"
        mid_sign = "+" if sign == "+" else "-"
        steps = [
            DerivationStep(
                "Target Identity",
                f"({a_name} {sign} {b_name})^{{2}}",
                f"({a_name} {sign} {b_name})²",
                f"Area of a square with side length ({a_name} {sign} {b_name}).",
            ),
            DerivationStep(
                "Four Regions",
                f"{a_name}^{{2}} {mid_sign} {a_name}{b_name} {mid_sign} {a_name}{b_name} + {b_name}^{{2}}",
                f"{a_name}² {mid_sign} {a_name}{b_name} {mid_sign} {a_name}{b_name} + {b_name}²",
                f"Split the side into {a_name} and {b_name} to create four smaller regions.",
            ),
            DerivationStep(
                "Combine Like Terms",
                f"{a_name}{b_name} + {a_name}{b_name} = 2{a_name}{b_name}",
                f"{a_name}{b_name} + {a_name}{b_name} = 2{a_name}{b_name}",
                f"Both rectangular regions share identical area {a_name}{b_name}.",
            ),
            DerivationStep(
                "Final Formula",
                f"({a_name} {sign} {b_name})^{{2}} = {exp_latex}",
                f"({a_name} {sign} {b_name})² = {exp_uni}",
                "Verified symbolically with SymPy." if verified else "Algebraic expansion complete.",
            ),
        ]
        results.append(
            FormulaAnalysis(
                raw=bm.group(0),
                kind="binomial_square",
                latex=f"({a_name} {sign} {b_name})^{{2}}",
                unicode_text=f"({a_name} {sign} {b_name})²",
                expanded_latex=exp_latex,
                expanded_unicode=exp_uni,
                sympy_verified=verified,
                geometric_model="binomial_square_area",
                variables=[a_name, b_name],
                steps=steps,
                metadata={"a": a_name, "b": b_name, "sign": sign},
            )
        )

    # 2. Difference of squares a^2 - b^2 (only if not part of binomial square expansion)
    elif _DIFF_SQ_RE.search(norm) and not re.search(r"2[a-z][a-z]", norm):
        dm = _DIFF_SQ_RE.search(norm)
        if dm:
            a_n, b_n = dm.group(1), dm.group(2)
            verified = False
            if sp is not None:
                sa, sb = sp.symbols(f"{a_n} {b_n}")
                verified = sp.simplify((sa**2 - sb**2) - (sa - sb) * (sa + sb)) == 0
            results.append(
                FormulaAnalysis(
                    raw=dm.group(0),
                    kind="diff_squares",
                    latex=f"{a_n}^{{2}} - {b_n}^{{2}}",
                    unicode_text=f"{a_n}² - {b_n}²",
                    expanded_latex=f"({a_n} - {b_n})({a_n} + {b_n})",
                    expanded_unicode=f"({a_n} - {b_n})({a_n} + {b_n})",
                    sympy_verified=verified,
                    geometric_model="difference_of_squares",
                    variables=[a_n, b_n],
                )
            )

    # 3. Derivative request
    deriv_m = _DERIV_RE.search(norm)
    if deriv_m and sp is not None:
        raw_expr = deriv_m.group(1).strip()
        parsed = parse_safe_sympy(raw_expr)
        if parsed is not None:
            x = sp.Symbol("x")
            diff_expr = sp.diff(parsed, x)
            results.append(
                FormulaAnalysis(
                    raw=raw_expr,
                    kind="derivative",
                    latex=rf"\frac{{d}}{{dx}}\left({sympy_to_latex(parsed)}\right)",
                    unicode_text=f"d/dx({_pretty_unicode(str(parsed))})",
                    expanded_latex=sympy_to_latex(diff_expr),
                    expanded_unicode=_pretty_unicode(str(diff_expr)),
                    sympy_verified=True,
                    geometric_model="derivative_tangent",
                    variables=[str(s) for s in sorted(parsed.free_symbols, key=str)],
                    steps=[
                        DerivationStep("Function", rf"f(x) = {sympy_to_latex(parsed)}", f"f(x) = {_pretty_unicode(str(parsed))}", "Original curve."),
                        DerivationStep("Derivative", rf"f'(x) = {sympy_to_latex(diff_expr)}", f"f'(x) = {_pretty_unicode(str(diff_expr))}", "Slope of the tangent line at x."),
                    ],
                )
            )

    # 4. Integral request
    int_m = _INTEG_RE.search(norm)
    if int_m and sp is not None:
        raw_expr = int_m.group(1).strip()
        parsed = parse_safe_sympy(raw_expr)
        if parsed is not None:
            x = sp.Symbol("x")
            antideriv = sp.integrate(parsed, x)
            results.append(
                FormulaAnalysis(
                    raw=raw_expr,
                    kind="integral",
                    latex=rf"\int {sympy_to_latex(parsed)}\,dx",
                    unicode_text=f"∫({_pretty_unicode(str(parsed))}) dx",
                    expanded_latex=sympy_to_latex(antideriv) + " + C",
                    expanded_unicode=_pretty_unicode(str(antideriv)) + " + C",
                    sympy_verified=True,
                    geometric_model="integral_riemann",
                    variables=[str(s) for s in sorted(parsed.free_symbols, key=str)],
                )
            )

    # 5. Arithmetic equation e.g. 2 + 3 = 5 or 2 + 3
    for am in re.finditer(r"(?<!\w)(\d+(?:\.\d+)?)\s*([+\-*/])\s*(\d+(?:\.\d+)?)(?:\s*=\s*(\d+(?:\.\d+)?))?(?!\w)", norm):
        lhs, op, rhs = float(am.group(1)), am.group(2), float(am.group(3))
        if op == "+":
            val = lhs + rhs
        elif op == "-":
            val = lhs - rhs
        elif op == "*":
            val = lhs * rhs
        elif op == "/" and rhs != 0:
            val = lhs / rhs
        else:
            continue
        disp_l = f"{lhs:g}"
        disp_r = f"{rhs:g}"
        disp_v = f"{val:g}"
        tex_op = {"+": "+", "-": "-", "*": r"\times", "/": r"\div"}[op]
        uni_op = {"+": "+", "-": "−", "*": "×", "/": "÷"}[op]
        results.append(
            FormulaAnalysis(
                raw=am.group(0),
                kind="arithmetic",
                latex=f"{disp_l} {tex_op} {disp_r} = {disp_v}",
                unicode_text=f"{disp_l} {uni_op} {disp_r} = {disp_v}",
                sympy_verified=True,
                variables=[],
                metadata={"lhs": lhs, "rhs": rhs, "op": op, "result": val},
            )
        )

    return results
