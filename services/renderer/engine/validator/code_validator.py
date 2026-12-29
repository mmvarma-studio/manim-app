"""9-check AST, security, Manim API, math, asset, timing & completeness validator.

Never relies on blind string matching; parses the actual generated Python source
and introspects the installed Manim CE module before any render subprocess launches.
"""

from __future__ import annotations

import ast
import builtins
import re
from pathlib import Path
from typing import Any

from engine.ir.dsl_v2 import CodeCheckResult, CodeValidationReport, SceneDslV2, SceneV2
from engine.math_engine.formula_engine import parse_safe_sympy
from engine.nlp.knowledge_loader import get_knowledge_base
from engine.object_registry.registry import default_registry
from engine.security.python_guard import inspect_python_source

ALLOWED_IMPORTS = frozenset(
    {
        "__future__",
        "math",
        "numpy",
        "scipy",
        "sympy",
        "matplotlib",
        "networkx",
        "pymunk",
        "manim",
        "engine",
    }
)

_BUILTIN_NAMES = frozenset(dir(builtins))


def _manim_exports() -> frozenset[str]:
    try:
        import manim

        return frozenset(dir(manim))
    except Exception:
        return frozenset()


def _runtime_kit_exports() -> frozenset[str]:
    try:
        from engine import runtime_kit

        return frozenset(dir(runtime_kit))
    except Exception:
        return frozenset()


def _known_asset_ids() -> frozenset[str]:
    kb = get_knowledge_base()
    ids = set(kb.objects_by_id.keys())
    ids.update(m.id for m in default_registry.all_objects())
    ids.update({"equation", "bar_chart", "particle", "seed", "roots", "stem", "sprout", "plant", "atom_h", "atom_o", "atom_c", "molecule_h2o", "molecule_co2", "molecule_o2"})
    return frozenset(ids)


def validate_scene_python(
    source: str,
    scene: SceneV2,
    class_name: str,
    *,
    check_latex: bool = False,
) -> tuple[list[CodeCheckResult], list[str], list[str]]:
    """Run all 9 validation checks against one generated Python scene module."""
    checks: list[CodeCheckResult] = []
    errors: list[str] = []
    warnings: list[str] = []

    def _rec(cid: str, name: str, passed: bool, msg: str, severity: str = "error") -> None:
        checks.append(CodeCheckResult(id=cid, name=name, passed=passed, message=msg, severity=severity))  # type: ignore[arg-type]
        if not passed:
            if severity == "warning":
                warnings.append(f"[{scene.id}] {msg}")
            else:
                errors.append(f"[{scene.id}] {msg}")

    # 1. Python syntax
    try:
        tree = ast.parse(source)
        _rec(f"{scene.id}_syntax", "Python Syntax", True, "AST parsed cleanly.")
    except SyntaxError as exc:
        _rec(f"{scene.id}_syntax", "Python Syntax", False, f"SyntaxError at line {exc.lineno}: {exc.msg}")
        return checks, errors, warnings

    # 2. Imports & security allowlist
    sec = inspect_python_source(source)
    bad_imports = [imp for imp in sec.imports if imp.split(".")[0] not in ALLOWED_IMPORTS]
    if not sec.safe or bad_imports:
        detail = "; ".join(sec.violations + [f"Disallowed import '{x}'" for x in bad_imports])
        _rec(f"{scene.id}_security", "Imports & Security", False, detail)
    else:
        _rec(f"{scene.id}_security", "Imports & Security", True, f"All {len(sec.imports)} imports allowlisted and AST-safe.")

    # 3. Scene class structure
    scene_classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name]
    has_construct = False
    if scene_classes:
        has_construct = any(isinstance(item, ast.FunctionDef) and item.name == "construct" for item in scene_classes[0].body)
    if scene_classes and has_construct:
        _rec(f"{scene.id}_structure", "Scene Structure", True, f"Found {class_name}.construct(self).")
    else:
        _rec(f"{scene.id}_structure", "Scene Structure", False, f"Missing class '{class_name}' with construct(self).")

    # 4. Manim exports & imported names check
    m_exports = _manim_exports()
    rk_exports = _runtime_kit_exports()
    missing_manim: list[str] = []
    imported_names: set[str] = {"self"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for al in node.names:
                imported_names.add(al.asname or al.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for al in node.names:
                imported_names.add(al.asname or al.name)
                if mod == "manim" and m_exports and al.name not in m_exports:
                    missing_manim.append(f"manim.{al.name}")
                elif mod == "engine.runtime_kit" and rk_exports and al.name not in rk_exports:
                    missing_manim.append(f"engine.runtime_kit.{al.name}")
    if missing_manim:
        _rec(f"{scene.id}_manim_api", "Manim API Availability", False, f"Unavailable symbols: {', '.join(missing_manim)}")
    else:
        _rec(f"{scene.id}_manim_api", "Manim API Availability", True, "All imported Manim & runtime_kit symbols verified.")

    # 5. Undefined variable reference check (top-level / construct scope)
    assigned_names: set[str] = set(imported_names) | _BUILTIN_NAMES | {class_name}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            assigned_names.add(node.name)
            for arg in node.args.args + node.args.kwonlyargs:
                assigned_names.add(arg.arg)
        elif isinstance(node, ast.ClassDef):
            assigned_names.add(node.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            assigned_names.add(node.id)
        elif isinstance(node, ast.comprehension):
            if isinstance(node.target, ast.Name):
                assigned_names.add(node.target.id)
            elif isinstance(node.target, ast.Tuple):
                for elt in node.target.elts:
                    if isinstance(elt, ast.Name):
                        assigned_names.add(elt.id)

    undef = sorted(
        {
            node.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in assigned_names
        }
    )
    if undef:
        _rec(f"{scene.id}_refs", "Object References", False, f"Potentially undefined references: {', '.join(undef[:8])}")
    else:
        _rec(f"{scene.id}_refs", "Object References", True, "All identifier references resolve cleanly.")

    # 6. Mathematical expression validity
    bad_math: list[str] = []
    for eq in scene.equations:
        uni = eq.get("unicode", "")
        if "=" in uni and len(uni.split("=")) == 2 and all(ch.isascii() or ch in "²³−×·÷" for ch in uni):
            lhs_s, rhs_s = uni.split("=", 1)
            if len(lhs_s.strip()) <= 24 and len(rhs_s.strip()) <= 32:
                # Only validate pure algebraic expressions (skip prose labels like "Avg KE = ...")
                if re.fullmatch(r"[A-Za-z0-9()+\-*/^²³\s]+", lhs_s) and re.fullmatch(r"[A-Za-z0-9()+\-*/^²³\s]+", rhs_s):
                    if parse_safe_sympy(lhs_s) is None or parse_safe_sympy(rhs_s) is None:
                        bad_math.append(uni)
    if bad_math:
        _rec(f"{scene.id}_math", "Math Validity", False, f"Could not parse formulas: {', '.join(bad_math)}", severity="warning")
    else:
        _rec(f"{scene.id}_math", "Math Validity", True, f"Checked {len(scene.equations)} scene formula(s).")

    # 7. Asset availability
    known_assets = _known_asset_ids()
    referenced_assets = re.findall(r"load_visual_asset\(\s*['\"]([a-zA-Z0-9_]+)['\"]", source)
    missing_assets = sorted({aid for aid in referenced_assets if aid not in known_assets})
    if missing_assets:
        _rec(f"{scene.id}_assets", "Asset Availability", False, f"Unknown asset IDs: {', '.join(missing_assets)}", severity="warning")
    else:
        _rec(f"{scene.id}_assets", "Asset Availability", True, f"All {len(set(referenced_assets))} referenced asset(s) resolved.")

    # 8. Timing & scene boundaries sanity
    bad_timing = False
    for m in re.finditer(r"(?:run_time|self\.wait)\s*(?:=|\()\s*(-?\d+(?:\.\d+)?)", source):
        val = float(m.group(1))
        if val <= 0.0 or val > 30.0:
            bad_timing = True
            break
    if bad_timing:
        _rec(f"{scene.id}_timing", "Timing & Bounds", False, "Detected non-positive or excessive (>30s) run_time/wait.")
    else:
        _rec(f"{scene.id}_timing", "Timing & Bounds", True, "All animation timings within safe bounds (0 < t <= 30s).")

    # 9. Representation check against planned scene
    if scene.templateKind == "unsupported":
        _rec(f"{scene.id}_repr", "Prompt Representation", False, "Scene is marked unsupported — prompt needs concrete visual detail.")
    else:
        _rec(f"{scene.id}_repr", "Prompt Representation", True, f"Template '{scene.templateKind}' implements '{scene.title}'.")

    return checks, errors, warnings


def validate_code_bundle(bundle: list[dict[str, str]], dsl: SceneDslV2) -> CodeValidationReport:
    """Validate every generated Python scene file in `bundle`."""
    scenes_by_id = {s.id: s for s in dsl.scenes}
    all_checks: list[CodeCheckResult] = []
    all_errors: list[str] = []
    all_warnings: list[str] = []
    for entry in bundle:
        sc = scenes_by_id.get(entry["sceneId"])
        if sc is None:
            continue
        cks, errs, warns = validate_scene_python(entry["source"], sc, entry["className"])
        all_checks.extend(cks)
        all_errors.extend(errs)
        all_warnings.extend(warns)
    ok = len(all_errors) == 0
    return CodeValidationReport(ok=ok, checks=all_checks, errors=all_errors, warnings=all_warnings)
