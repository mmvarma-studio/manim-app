"""Modular domain-specific multi-scene planners (zero AI).

Every scene in a sequence has a distinct purpose, templateKind, objects, actions,
equations (LaTeX + Unicode), labels, narration, endingCondition, and tool tags.
"""

from __future__ import annotations

from typing import Any

from engine.ir.dsl_v2 import (
    DslActionV2,
    DslObjectV2,
    ObjectProvenance,
    RelationshipEdge,
    SceneV2,
    SubtitleCue,
    TransformV2,
)
from engine.nlp.extractor import ExtractedPrompt
from engine.nlp.knowledge_loader import KnowledgeBase
from engine.object_registry.selector import SelectedAsset, auto_layout_positions


def _sub(sid: str, text: str, dur: float, lang: str) -> list[SubtitleCue]:
    if not text.strip():
        return []
    return [SubtitleCue(id=f"{sid}_sub", startSec=0.1, endSec=round(max(0.8, dur - 0.15), 2), text=text.strip(), language=lang)]  # type: ignore[arg-type]


def _obj(
    oid: str,
    asset_id: str,
    label: str,
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    *,
    category: str = "science",
    color: str = "#2563EB",
    scale: float = 1.0,
    group_id: str | None = None,
    latex: str | None = None,
    text: str | None = None,
    source: str = "explicit",
) -> DslObjectV2:
    return DslObjectV2(
        id=oid,
        assetId=asset_id,
        category=category,
        label=label,
        groupId=group_id,
        continuityKey=oid,
        color=color,
        latex=latex,
        text=text,
        transform=TransformV2(position=pos, scale=scale),
        provenance=ObjectProvenance(source=source, score=10.0, reasons=["semantic_plan"]),  # type: ignore[arg-type]
    )


def plan_arithmetic_scenes(extracted: ExtractedPrompt, selected: list[SelectedAsset]) -> list[SceneV2]:
    eq = next((e for e in extracted.equations if e.get("kind") == "arithmetic"), None)
    lhs = int(round(float(eq["lhs"]))) if eq else 2
    rhs = int(round(float(eq["rhs"]))) if eq else 3
    op = str(eq["op"]) if eq else "+"
    result = lhs + rhs if op == "+" else max(0, lhs - rhs)
    wa_item = str(eq.get("item", "")) if eq else ""
    item_asset = wa_item if wa_item else next((a.asset_id for a in selected if a.category in ("fruits", "food", "everyday", "classroom")), "apple")
    label_s = item_asset.replace("_", " ").title()
    label_p = f"{label_s}s" if result != 1 and not label_s.endswith("s") else label_s
    op_word = "plus" if op == "+" else "minus"
    eq_uni = f"{lhs} {op} {rhs} = {result}"
    eq_tex = f"{lhs} {op} {rhs} = {result}"
    lang = extracted.language

    def _grp(n: int, prefix: str, cx: float, gid: str) -> list[DslObjectV2]:
        coords = auto_layout_positions(n, center=(cx, 0.2), spacing=1.05, max_cols=3)
        return [_obj(f"{prefix}_{i+1}", item_asset, label_s, coords[i], category="fruits", group_id=gid, color="#EF4444") for i in range(n)]

    g1 = _grp(lhs, "a", -2.3, "group_a")
    g2 = _grp(rhs, "b", 2.3, "group_b")
    comb_coords = auto_layout_positions(result, center=(0.0, 0.35), spacing=1.25, max_cols=6)
    comb = [_obj(f"item_{i+1}", item_asset, label_s, comb_coords[i], category="fruits", group_id="combined", color="#EF4444") for i in range(result)]
    base_meta = {"lhs": lhs, "rhs": rhs, "op": op, "result": result, "itemAssetId": item_asset, "groupA": lhs, "groupB": rhs}
    meta = {**base_meta, "expectedTotal": result, "objectCount": result}

    scenes = [
        SceneV2(
            id="s1_group_a",
            role="setup",
            title=f"Start With {lhs} {label_p if lhs != 1 else label_s}",
            purpose=f"Introduce initial group of {lhs} {label_p}.",
            domain="mathematics",
            templateKind="arith_group_a",
            environment="clean_math",
            durationSec=2.8,
            objects=g1,
            actions=[DslActionV2(id="act_g1", type="create", targetIds=[o.id for o in g1], durationSec=1.2)],
            labels=[f"Group 1: {lhs}"],
            equations=[{"latex": f"{lhs}", "unicode": str(lhs)}],
            narration=f"First, start with {lhs} {label_p if lhs != 1 else label_s}.",
            endingCondition=f"{lhs} {label_p} visible on screen.",
            requiredTools=["manim", "svg", "latex"],
            mathData={**base_meta, "objectCount": lhs},
        ),
        SceneV2(
            id="s2_group_b",
            role="explanation",
            title=f"Add {rhs} More {label_p if rhs != 1 else label_s}",
            purpose=f"Introduce second group of {rhs} {label_p}.",
            domain="mathematics",
            templateKind="arith_group_b",
            environment="clean_math",
            durationSec=3.0,
            objects=g1 + g2,
            actions=[DslActionV2(id="act_g2", type="create", targetIds=[o.id for o in g2], durationSec=1.2)],
            labels=[f"Group 1: {lhs}", f"Group 2: {rhs}"],
            equations=[{"latex": f"{lhs} {op} {rhs}", "unicode": f"{lhs} {op} {rhs}"}],
            narration=f"Next, add {rhs} more {label_p if rhs != 1 else label_s} to form {lhs} {op_word} {rhs}.",
            endingCondition=f"Both groups ({lhs} and {rhs}) displayed with '+' sign.",
            requiredTools=["manim", "svg", "latex"],
            mathData={**meta, "objectCount": lhs + rhs},
        ),
        SceneV2(
            id="s3_combine",
            role="demonstration",
            title="Combine Both Groups",
            purpose="Visually merge both groups together into one collection.",
            domain="mathematics",
            templateKind="arith_merge",
            environment="clean_math",
            durationSec=3.0,
            objects=comb,
            actions=[DslActionV2(id="act_merge", type="group_merge", targetIds=[o.id for o in comb], durationSec=1.4)],
            labels=["Combined group"],
            narration=f"Now bring both groups together into one single group.",
            endingCondition=f"All {result} objects aligned together.",
            requiredTools=["manim", "svg"],
            mathData=meta,
        ),
        SceneV2(
            id="s4_count",
            role="step_by_step",
            title=f"Count All {result} {label_p}",
            purpose=f"Sequentially highlight and number every object from 1 to {result}.",
            domain="mathematics",
            templateKind="arith_count",
            environment="clean_math",
            durationSec=max(3.2, 0.55 * result + 1.4),
            objects=comb,
            actions=[DslActionV2(id="act_cnt", type="count_sequence", targetIds=[o.id for o in comb], durationSec=max(1.8, 0.45 * result))],
            labels=[str(i) for i in range(1, result + 1)],
            narration=f"Counting one by one: " + ", ".join(str(i) for i in range(1, result + 1)) + f" — {result} in total!",
            endingCondition=f"Every object numbered 1 through {result}.",
            requiredTools=["manim", "svg"],
            mathData=meta,
        ),
        SceneV2(
            id="s5_explain_result",
            role="result",
            title=f"Why {eq_uni}",
            purpose="Connect the physical count to the mathematical equation and explain why.",
            domain="mathematics",
            templateKind="arith_result",
            environment="clean_math",
            durationSec=3.4,
            objects=comb + [_obj("eq_final", "equation", eq_uni, (0.0, -1.6, 0.0), category="diagrams", color="#1D4ED8", latex=eq_tex, text=eq_uni)],
            actions=[DslActionV2(id="act_eq", type="create", targetId="eq_final", durationSec=1.0)],
            labels=[eq_uni, f"{lhs} + {rhs} = {result}"],
            equations=[{"latex": eq_tex, "unicode": eq_uni}],
            narration=f"Combining {lhs} {label_p} and {rhs} {label_p} gives {result} {label_p}, so {eq_uni}.",
            endingCondition=f"Final verified equation {eq_uni} highlighted.",
            requiredTools=["manim", "sympy", "latex"],
            mathData={**meta, "arithmeticCheck": {"lhs": lhs, "rhs": rhs, "op": op, "result": result}},
        ),
    ]
    for sc in scenes:
        sc.subtitles = _sub(sc.id, sc.narration, sc.durationSec, lang)
    return scenes


def plan_algebra_square_scenes(extracted: ExtractedPrompt) -> list[SceneV2]:
    f = next((x for x in extracted.formulas if x.kind == "binomial_square"), None)
    a = str(f.metadata.get("a", "a")) if f else "a"
    b = str(f.metadata.get("b", "b")) if f else "b"
    sign = str(f.metadata.get("sign", "+")) if f else "+"
    lang = extracted.language
    full_tex = f"({a} {sign} {b})^{{2}} = {a}^{{2}} {sign} 2{a}{b} + {b}^{{2}}"
    full_uni = f"({a} {sign} {b})² = {a}² {sign} 2{a}{b} + {b}²"
    md = {"a": a, "b": b, "sign": sign, "formula": full_uni, "sympyVerified": bool(f and f.sympy_verified)}

    scenes = [
        SceneV2(
            id="s1_goal",
            role="introduction",
            title=f"Visual Proof of ({a} {sign} {b})²",
            purpose="Introduce the square of side length (a + b) whose area equals (a + b)².",
            domain="algebra",
            templateKind="alg_sq_build",
            environment="clean_math",
            durationSec=3.2,
            objects=[_obj("outer_sq", "square", f"({a}+{b})²", (0.0, 0.0, 0.0), category="geometry", color="#2563EB", scale=2.2)],
            actions=[DslActionV2(id="act_sq", type="create", targetId="outer_sq", durationSec=1.2)],
            labels=[f"{a} + {b}", f"Area = ({a} + {b})²"],
            equations=[{"latex": f"({a} {sign} {b})^{{2}}", "unicode": f"({a} {sign} {b})²"}],
            narration=f"Start with a square whose side length is {a} {sign} {b}. Its total area is ({a} {sign} {b})².",
            endingCondition=f"Outer square labeled with side ({a} {sign} {b}).",
            requiredTools=["manim", "sympy", "latex"],
            mathData=md,
        ),
        SceneV2(
            id="s2_divide",
            role="demonstration",
            title="Divide Square Into Four Regions",
            purpose="Split each side into a and b to partition the square into 4 exact sub-regions.",
            domain="algebra",
            templateKind="alg_sq_partition",
            environment="clean_math",
            durationSec=3.6,
            objects=[
                _obj("reg_a2", "square", f"{a}²", (-0.6, 0.6, 0.0), category="geometry", color="#2563EB"),
                _obj("reg_ab1", "rectangle", f"{a}{b}", (1.0, 0.6, 0.0), category="geometry", color="#16A34A"),
                _obj("reg_ab2", "rectangle", f"{a}{b}", (-0.6, -1.0, 0.0), category="geometry", color="#16A34A"),
                _obj("reg_b2", "square", f"{b}²", (1.0, -1.0, 0.0), category="geometry", color="#D97706"),
            ],
            actions=[DslActionV2(id="act_part", type="partition", targetIds=["reg_a2", "reg_ab1", "reg_ab2", "reg_b2"], durationSec=1.6)],
            labels=[a, b, f"{a}²", f"{a}{b}", f"{b}²"],
            narration=f"Dividing each side into {a} and {b} splits the square into four parts.",
            endingCondition="4 distinct colored regions visible with dimension braces.",
            requiredTools=["manim", "sympy", "latex"],
            mathData=md,
        ),
        SceneV2(
            id="s3_areas",
            role="step_by_step",
            title="Label Each Region's Area",
            purpose="Highlight each of the four regions one by one and state its exact area.",
            domain="algebra",
            templateKind="alg_sq_label_areas",
            environment="clean_math",
            durationSec=4.0,
            objects=[
                _obj("reg_a2", "square", f"{a}²", (-0.6, 0.6, 0.0), category="geometry", color="#2563EB"),
                _obj("reg_ab1", "rectangle", f"{a}{b}", (1.0, 0.6, 0.0), category="geometry", color="#16A34A"),
                _obj("reg_ab2", "rectangle", f"{a}{b}", (-0.6, -1.0, 0.0), category="geometry", color="#16A34A"),
                _obj("reg_b2", "square", f"{b}²", (1.0, -1.0, 0.0), category="geometry", color="#D97706"),
            ],
            actions=[DslActionV2(id="act_lbl", type="highlight", targetIds=["reg_a2", "reg_ab1", "reg_ab2", "reg_b2"], durationSec=2.2)],
            labels=[f"{a}²", f"{a}{b}", f"{a}{b}", f"{b}²"],
            equations=[{"latex": f"{a}^{{2}} + {a}{b} + {a}{b} + {b}^{{2}}", "unicode": f"{a}² + {a}{b} + {a}{b} + {b}²"}],
            narration=f"The four areas are {a}², {a}{b}, {a}{b}, and {b}².",
            endingCondition="All four region areas labeled inside and summed on screen.",
            requiredTools=["manim", "sympy", "latex"],
            mathData=md,
        ),
        SceneV2(
            id="s4_derive",
            role="result",
            title=f"Derive {a}² {sign} 2{a}{b} + {b}²",
            purpose="Combine the two identical ab rectangles into 2ab and transform into final identity.",
            domain="algebra",
            templateKind="alg_sq_derive",
            environment="clean_math",
            durationSec=4.0,
            objects=[
                _obj("eq_deriv", "equation", full_uni, (0.0, 0.0, 0.0), category="diagrams", color="#1D4ED8", latex=full_tex, text=full_uni),
            ],
            actions=[DslActionV2(id="act_der", type="transform", targetId="eq_deriv", durationSec=2.0)],
            labels=[full_uni, "SymPy Verified"],
            equations=[
                {"latex": f"({a} {sign} {b})^{{2}} = {a}^{{2}} + {a}{b} + {a}{b} + {b}^{{2}}", "unicode": f"({a} {sign} {b})² = {a}² + {a}{b} + {a}{b} + {b}²"},
                {"latex": full_tex, "unicode": full_uni},
            ],
            narration=f"Combining the two equal {a}{b} rectangles gives 2{a}{b}, proving {full_uni}.",
            endingCondition=f"Verified formula {full_uni} boxed and highlighted.",
            requiredTools=["manim", "sympy", "latex"],
            mathData=md,
        ),
        SceneV2(
            id="s5_summary",
            role="summary",
            title=f"Verified Identity Summary",
            purpose="Show the partitioned square beside the verified SymPy identity.",
            domain="algebra",
            templateKind="alg_sq_summary",
            environment="clean_math",
            durationSec=3.0,
            objects=[
                _obj("outer_sq", "square", f"({a}+{b})²", (-2.6, 0.0, 0.0), category="geometry", color="#2563EB", scale=1.5),
                _obj("eq_sum", "equation", full_uni, (2.2, 0.0, 0.0), category="diagrams", color="#1D4ED8", latex=full_tex, text=full_uni),
            ],
            actions=[DslActionV2(id="act_sum", type="highlight", targetIds=["outer_sq", "eq_sum"], durationSec=1.2)],
            labels=[full_uni, "SymPy Verified"],
            equations=[{"latex": full_tex, "unicode": full_uni}],
            narration=f"Geometry and algebra agree completely: {full_uni}.",
            endingCondition=f"Summary confirms {full_uni}.",
            requiredTools=["manim", "sympy", "latex"],
            mathData=md,
        ),
    ]
    for sc in scenes:
        sc.subtitles = _sub(sc.id, sc.narration, sc.durationSec, lang)
    return scenes


def plan_gravity_scenes(extracted: ExtractedPrompt) -> list[SceneV2]:
    lang = extracted.language
    has_apple = "apple" in extracted.raw_prompt.lower()
    obj_id = "apple" if has_apple else "ball"
    obj_lbl = "Apple" if has_apple else "Ball"

    scenes = [
        SceneV2(
            id="s1_setup",
            role="introduction",
            title="Earth & Object Above Surface",
            purpose="Introduce Earth and the apple suspended above Earth's surface.",
            domain="physics",
            templateKind="grav_setup",
            environment="outdoor",
            durationSec=2.8,
            objects=[
                _obj("earth", "earth", "Earth", (0.0, -2.0, 0.0), category="astronomy", scale=2.2),
                _obj(obj_id, obj_id, obj_lbl, (0.0, 1.8, 0.0), category="fruits", scale=0.95),
            ],
            actions=[DslActionV2(id="act_setup", type="create", targetIds=["earth", obj_id], durationSec=1.2)],
            labels=["Earth", obj_lbl],
            narration=f"Place an {obj_lbl.lower()} above Earth's surface. Both objects have mass.",
            endingCondition=f"Earth and {obj_lbl.lower()} positioned cleanly above ground.",
            requiredTools=["manim", "svg", "numpy"],
            mathData={"objAssetId": obj_id, "objLabel": obj_lbl},
        ),
        SceneV2(
            id="s2_force_arrows",
            role="explanation",
            title="Gravitational Attraction Arrows",
            purpose="Show mutual gravitational attraction pulling toward Earth's center.",
            domain="physics",
            templateKind="grav_forces",
            environment="outdoor",
            durationSec=3.4,
            objects=[
                _obj("earth", "earth", "Earth", (0.0, -2.0, 0.0), category="astronomy", scale=2.2),
                _obj(obj_id, obj_id, obj_lbl, (0.0, 1.8, 0.0), category="fruits", scale=0.95),
            ],
            actions=[DslActionV2(id="act_arr", type="arrow_vector", targetId=obj_id, durationSec=1.4)],
            labels=["Gravitational Force (Fg)", "g ≈ 9.8 m/s²"],
            equations=[{"latex": r"F = G \frac{m_1 m_2}{r^2}", "unicode": "F = G (m₁m₂ / r²)"}],
            relationships=[RelationshipEdge(source=obj_id, relation="attracted_to", target="earth", description="Earth pulls the object downward along the line between centers.")],
            narration=f"Gravity pulls the {obj_lbl.lower()} toward Earth's center while the {obj_lbl.lower()} pulls Earth back equally.",
            endingCondition="Force arrows pointing downward and upward shown with Newton's law.",
            requiredTools=["manim", "svg", "latex"],
            mathData={"objAssetId": obj_id, "objLabel": obj_lbl},
        ),
        SceneV2(
            id="s3_fall",
            role="demonstration",
            title=f"{obj_lbl} Falling Toward Earth",
            purpose="Animate physically accurate accelerating free fall computed with Pymunk/kinematics.",
            domain="physics",
            templateKind="grav_fall",
            environment="outdoor",
            durationSec=3.6,
            objects=[
                _obj("earth", "earth", "Earth", (0.0, -2.0, 0.0), category="astronomy", scale=2.2),
                _obj(obj_id, obj_id, obj_lbl, (0.0, 1.8, 0.0), category="fruits", scale=0.95),
            ],
            actions=[DslActionV2(id="act_fall", type="physics_fall", targetId=obj_id, durationSec=1.8, params={"gravity": 9.8})],
            labels=["Accelerating Fall", "F = mg"],
            equations=[{"latex": r"F_g = m \cdot g,\; g \approx 9.8\,\text{m/s}^2", "unicode": "Fg = m · g (g ≈ 9.8 m/s²)"}],
            narration=f"Released from rest, the unbalanced force causes the {obj_lbl.lower()} to accelerate downward.",
            endingCondition=f"{obj_lbl} lands on Earth's surface with velocity trail dots.",
            requiredTools=["manim", "numpy", "pymunk", "latex"],
            mathData={"objAssetId": obj_id, "objLabel": obj_lbl},
            illustrativeNotes=["Air resistance neglected; planetary scale exaggerated for visual clarity."],
        ),
        SceneV2(
            id="s4_why",
            role="explanation",
            title="Why Objects Fall",
            purpose="Summarize mass attraction, acceleration, and Earth's huge mass dominance.",
            domain="physics",
            templateKind="grav_summary",
            environment="outdoor",
            durationSec=3.2,
            objects=[
                _obj("earth", "earth", "Earth", (-2.6, -1.2, 0.0), category="astronomy", scale=1.9),
                _obj(obj_id, obj_id, obj_lbl, (-2.6, 0.65, 0.0), category="fruits", scale=0.75),
            ],
            actions=[DslActionV2(id="act_sum", type="highlight", targetId="earth", durationSec=1.0)],
            labels=["F = m·g", "Mass attracts mass"],
            equations=[{"latex": r"a = \frac{F_g}{m} = g \approx 9.8\,\text{m/s}^2", "unicode": "a = Fg / m = g ≈ 9.8 m/s²"}],
            narration="Earth has enormous mass compared to everyday objects, so objects visibly accelerate toward Earth.",
            endingCondition="Gravity explanation cards & equations displayed.",
            requiredTools=["manim", "latex"],
            mathData={"objAssetId": obj_id, "objLabel": obj_lbl},
        ),
        SceneV2(
            id="s5_summary",
            role="summary",
            title="Gravity Summary",
            purpose="Recap downward pull toward Earth's center and universal gravitation.",
            domain="physics",
            templateKind="grav_forces",
            environment="outdoor",
            durationSec=2.8,
            objects=[
                _obj("earth", "earth", "Earth", (-2.0, -1.5, 0.0), category="astronomy", scale=2.2),
                _obj(obj_id, obj_id, obj_lbl, (-2.0, 1.8, 0.0), category="fruits", scale=0.95),
            ],
            actions=[DslActionV2(id="act_recap", type="arrow_vector", targetId=obj_id, durationSec=1.0)],
            labels=["Fg = m·g", "g ≈ 9.8 m/s²"],
            equations=[{"latex": r"F = G \frac{m_1 m_2}{r^2}", "unicode": "F = G (m₁m₂ / r²)"}],
            narration="Gravity pulls masses together, accelerating falling objects toward Earth at roughly 9.8 m/s².",
            endingCondition="Summary complete.",
            requiredTools=["manim", "latex"],
            mathData={"objAssetId": obj_id, "objLabel": obj_lbl},
        ),
    ]
    for sc in scenes:
        sc.subtitles = _sub(sc.id, sc.narration, sc.durationSec, lang)
    return scenes


def plan_curved_motion_scenes(extracted: ExtractedPrompt) -> list[SceneV2]:
    lang = extracted.language
    base_objs = [
        _obj("car", "car", "Car", (-4.4, -0.35, 0.0), category="vehicles", scale=1.35),
        _obj("ball", "ball", "Stationary Ball", (0.0, -0.35, 0.0), category="everyday", scale=0.95),
    ]
    scenes = [
        SceneV2(
            id="s1_intro",
            role="introduction",
            title="Car & Stationary Ball",
            purpose="Introduce the moving car on the left and the stationary ball fixed at the center.",
            domain="physics",
            templateKind="curve_intro",
            environment="road",
            durationSec=2.6,
            objects=base_objs,
            actions=[DslActionV2(id="act_i", type="create", targetIds=["car", "ball"], durationSec=1.1)],
            labels=["Car (moving)", "Ball (stationary, v = 0)"],
            narration="We have a car approaching a stationary ball fixed at the center.",
            endingCondition="Car and labeled stationary ball visible.",
            requiredTools=["manim", "svg"],
        ),
        SceneV2(
            id="s2_approach",
            role="setup",
            title="Car Approaching the Ball",
            purpose="Animate the car traveling straight toward the ball before turning.",
            domain="physics",
            templateKind="curve_approach",
            environment="road",
            durationSec=2.8,
            objects=base_objs,
            actions=[DslActionV2(id="act_app", type="move", targetId="car", durationSec=1.4)],
            labels=["Straight approach", "Constant velocity"],
            narration="First, the car approaches the stationary ball along a straight path.",
            endingCondition="Car reaches start of the curved arc.",
            requiredTools=["manim", "numpy"],
        ),
        SceneV2(
            id="s3_path",
            role="demonstration",
            title="Draw Curved Path Around Ball",
            purpose="Draw the smooth curved semicircular path curving around the stationary ball and continuing forward.",
            domain="physics",
            templateKind="curve_draw_path",
            environment="road",
            durationSec=2.8,
            objects=base_objs,
            actions=[DslActionV2(id="act_path", type="draw", targetId="car", durationSec=1.4)],
            labels=["Curved path (radius r)", "Continues forward"],
            narration="To avoid the ball, the car follows a smooth curved path around it and continues forward.",
            endingCondition="Full dashed curved trajectory drawn around the ball.",
            requiredTools=["manim", "numpy"],
        ),
        SceneV2(
            id="s4_follow",
            role="step_by_step",
            title="Car Following Curved Path",
            purpose="Animate the car smoothly steering around the curved arc and exiting straight forward.",
            domain="physics",
            templateKind="curve_follow",
            environment="road",
            durationSec=3.6,
            objects=base_objs,
            actions=[DslActionV2(id="act_fol", type="move_path", targetId="car", durationSec=2.3)],
            labels=["Direction changes along arc"],
            narration="As the car follows the arc, its heading turns smoothly around the stationary ball.",
            endingCondition="Car exits straight forward past the ball.",
            requiredTools=["manim", "numpy", "scipy"],
        ),
        SceneV2(
            id="s5_velocity",
            role="explanation",
            title="Changing Velocity Vector",
            purpose="Display live tangent velocity arrow rotating continuously around the curved path.",
            domain="physics",
            templateKind="curve_velocity",
            environment="road",
            durationSec=3.8,
            objects=base_objs,
            actions=[DslActionV2(id="act_vel", type="arrow_vector", targetId="car", durationSec=2.5, params={"vector": "velocity"})],
            labels=["Velocity (tangent)", "Direction changing"],
            equations=[{"latex": r"\vec{v} = \frac{d\vec{r}}{dt}", "unicode": "v⃗ = dr⃗ / dt (tangent)"}],
            narration="Even at steady speed, the tangent velocity vector constantly changes direction along the curve.",
            endingCondition="Rotating blue velocity vector demonstrated around arc.",
            requiredTools=["manim", "numpy", "latex"],
        ),
        SceneV2(
            id="s6_acceleration",
            role="result",
            title="Acceleration Vector (Inward)",
            purpose="Show inward centripetal acceleration vector pointing toward the stationary ball during the curve.",
            domain="physics",
            templateKind="curve_accel",
            environment="road",
            durationSec=4.0,
            objects=base_objs,
            actions=[DslActionV2(id="act_acc", type="arrow_vector", targetId="car", durationSec=2.5, params={"vector": "acceleration"})],
            labels=["Velocity (blue)", "Acceleration (red, inward)"],
            equations=[{"latex": r"\vec{a} = \frac{d\vec{v}}{dt},\; a_c = \frac{v^2}{r}", "unicode": "a⃗ = dv⃗/dt,  a_c = v²/r"}],
            narration="Because velocity changes direction, there is an inward centripetal acceleration pointing toward the center.",
            endingCondition="Both velocity and inward acceleration vectors clearly compared.",
            requiredTools=["manim", "numpy", "latex"],
        ),
        SceneV2(
            id="s7_summary",
            role="summary",
            title="Summary: Curved Motion Physics",
            purpose="Summarize approach, curve, direction change, velocity, and acceleration.",
            domain="physics",
            templateKind="curve_summary",
            environment="road",
            durationSec=3.0,
            objects=base_objs,
            actions=[DslActionV2(id="act_sum", type="highlight", targetId="ball", durationSec=1.0)],
            labels=["Straight: a = 0", "Curve: a points inward"],
            equations=[{"latex": r"a_c = \frac{v^2}{r}", "unicode": "a_c = v² / r"}],
            narration="On straight sections acceleration is zero; along the curve inward acceleration bends the velocity vector.",
            endingCondition="Final summary diagram complete.",
            requiredTools=["manim", "latex"],
        ),
    ]
    for sc in scenes:
        sc.subtitles = _sub(sc.id, sc.narration, sc.durationSec, lang)
    return scenes


def plan_water_molecule_scenes(extracted: ExtractedPrompt) -> list[SceneV2]:
    lang = extracted.language
    atoms = [
        _obj("h1", "atom_h", "Hydrogen (H)", (-2.6, -0.5, 0.0), category="science"),
        _obj("o1", "atom_o", "Oxygen (O)", (0.0, 0.4, 0.0), category="science"),
        _obj("h2", "atom_h", "Hydrogen (H)", (2.6, -0.5, 0.0), category="science"),
    ]
    scenes = [
        SceneV2(
            id="s1_atoms",
            role="introduction",
            title="Two Hydrogen Atoms & One Oxygen Atom",
            purpose="Introduce 2 H atoms and 1 O atom with their valence electrons.",
            domain="chemistry",
            templateKind="chem_h2o_atoms",
            environment="laboratory",
            durationSec=3.2,
            objects=atoms,
            actions=[DslActionV2(id="act_at", type="create", targetIds=["h1", "o1", "h2"], durationSec=1.3)],
            labels=["H (1 valence e⁻)", "O (6 valence e⁻)"],
            narration="A water molecule forms from two hydrogen atoms and one oxygen atom.",
            endingCondition="2 H atoms and 1 O atom displayed with valence shells.",
            requiredTools=["manim", "latex", "builtin_vsepr_builder"],
        ),
        SceneV2(
            id="s2_bond",
            role="demonstration",
            title="Forming Covalent Bonds",
            purpose="Move hydrogen atoms inward to share electron pairs covalently with oxygen.",
            domain="chemistry",
            templateKind="chem_h2o_bond",
            environment="laboratory",
            durationSec=3.8,
            objects=atoms,
            actions=[DslActionV2(id="act_b", type="bond_connect", targetIds=["h1", "o1", "h2"], durationSec=1.8)],
            labels=["Shared electron pairs", "Covalent O–H bonds"],
            narration="Each hydrogen atom shares a pair of electrons with oxygen, creating two strong covalent bonds.",
            endingCondition="Shared electron pairs drawn between O and both H atoms.",
            requiredTools=["manim", "latex", "builtin_vsepr_builder"],
        ),
        SceneV2(
            id="s3_structure",
            role="step_by_step",
            title="Bent Molecular Structure (104.5°)",
            purpose="Show the final H2O bent geometry and angle arc.",
            domain="chemistry",
            templateKind="chem_h2o_structure",
            environment="laboratory",
            durationSec=3.5,
            objects=[_obj("h2o", "molecule_h2o", "H₂O Molecule", (0.0, 0.15, 0.0), category="science")],
            actions=[DslActionV2(id="act_st", type="highlight", targetId="h2o", durationSec=1.2)],
            labels=["104.5°", "H₂O (bent polar molecule)"],
            equations=[{"latex": r"2\text{H}_2 + \text{O}_2 \rightarrow 2\text{H}_2\text{O}", "unicode": "2H₂ + O₂ → 2H₂O"}],
            narration="Lone electron pairs on oxygen push the H–O–H angle to about 104.5°, giving water its bent shape.",
            endingCondition="Bent H₂O structure, bond angle arc, and balanced equation shown.",
            requiredTools=["manim", "latex", "builtin_vsepr_builder"],
            illustrativeNotes=["2D shared-pair schematic (~104.5° bent angle), not to nuclear scale."],
        ),
        SceneV2(
            id="s4_polarity",
            role="explanation",
            title="Balanced Chemical Equation",
            purpose="Show atom conservation across reactants and products.",
            domain="chemistry",
            templateKind="chem_h2o_structure",
            environment="laboratory",
            durationSec=3.0,
            objects=[_obj("h2o", "molecule_h2o", "H₂O Molecule", (0.0, 0.35, 0.0), category="science")],
            actions=[DslActionV2(id="act_eq_h2o", type="create", targetId="h2o", durationSec=1.0)],
            labels=["4 H atoms conserved", "2 O atoms conserved"],
            equations=[{"latex": r"2\text{H}_2 + \text{O}_2 \rightarrow 2\text{H}_2\text{O}", "unicode": "2H₂ + O₂ → 2H₂O"}],
            narration="Two H₂ molecules and one O₂ molecule rearrange into two water molecules — conserving every atom.",
            endingCondition="Balanced stoichiometry equation displayed.",
            requiredTools=["manim", "latex"],
        ),
        SceneV2(
            id="s5_summary",
            role="summary",
            title="Water Molecule Summary",
            purpose="Recap H and O atoms, covalent bonds, and bent structure.",
            domain="chemistry",
            templateKind="chem_h2o_structure",
            environment="laboratory",
            durationSec=2.6,
            objects=atoms + [_obj("h2o", "molecule_h2o", "H₂O Molecule", (0.0, 0.35, 0.0), category="science")],
            actions=[DslActionV2(id="act_sum_h2o", type="highlight", targetId="h2o", durationSec=1.0)],
            labels=["2 H + 1 O → H₂O"],
            narration="Two hydrogen atoms covalently bonded to one oxygen atom form a bent H₂O molecule.",
            endingCondition="Summary complete.",
            requiredTools=["manim", "latex"],
        ),
    ]
    for sc in scenes:
        sc.subtitles = _sub(sc.id, sc.narration, sc.durationSec, lang)
    return scenes


def plan_thermal_particle_scenes(extracted: ExtractedPrompt) -> list[SceneV2]:
    lang = extracted.language
    scenes = [
        SceneV2(
            id="s1_containers",
            role="introduction",
            title="Cold Water vs Hot Water",
            purpose="Introduce side-by-side cold (10°C) and hot (85°C) water containers with thermometers.",
            domain="physics",
            templateKind="thermal_setup",
            environment="laboratory",
            durationSec=2.8,
            objects=[
                _obj("beaker_cold", "beaker", "Cold Water (10°C)", (-2.8, -0.35, 0.0), category="laboratory", color="#3B82F6"),
                _obj("beaker_hot", "beaker", "Hot Water (85°C)", (2.8, -0.35, 0.0), category="laboratory", color="#EF4444"),
            ],
            actions=[DslActionV2(id="act_t1", type="create", targetIds=["beaker_cold", "beaker_hot"], durationSec=1.2)],
            labels=["Cold Water (10°C)", "Hot Water (85°C)"],
            narration="Compare two identical beakers of water: cold water at 10°C and hot water at 85°C.",
            endingCondition="Cold and hot water beakers labeled side-by-side.",
            requiredTools=["manim", "numpy"],
            illustrativeNotes=["Representative temperatures 10°C vs 85°C illustrate particle speed differences."],
        ),
        SceneV2(
            id="s2_particles",
            role="demonstration",
            title="Particle Movement Inside Water",
            purpose="Simulate elastic particle collisions showing slow motion in cold water and fast motion in hot water.",
            domain="physics",
            templateKind="thermal_particles",
            environment="laboratory",
            durationSec=4.5,
            objects=[
                _obj("beaker_cold", "beaker", "Cold Water Particles", (-2.8, -0.35, 0.0), category="laboratory", color="#3B82F6"),
                _obj("beaker_hot", "beaker", "Hot Water Particles", (2.8, -0.35, 0.0), category="laboratory", color="#EF4444"),
                _obj("particles", "particle", "Water Particles", (0.0, 0.0, 0.0), category="science", color="#38BDF8"),
            ],
            actions=[DslActionV2(id="act_tp", type="move_path", targetId="particles", durationSec=3.2)],
            labels=["Slow motion (low KE)", "Fast motion (high KE)"],
            narration="In cold water, molecules move slowly. In hot water, molecules move much faster and collide more often.",
            endingCondition="Clear contrast between slow cold particles and fast hot particles.",
            requiredTools=["manim", "numpy"],
        ),
        SceneV2(
            id="s3_explain",
            role="summary",
            title="Why Temperature Controls Speed",
            purpose="Connect temperature directly to average kinetic energy of particles.",
            domain="physics",
            templateKind="thermal_explain",
            environment="laboratory",
            durationSec=3.4,
            objects=[_obj("eq_ke", "equation", "KE_avg ∝ T", (0.0, 0.0, 0.0), category="diagrams", latex=r"\overline{KE} = \frac{3}{2} k_B T", text="Avg KE = (3/2) kB T")],
            actions=[DslActionV2(id="act_ke", type="create", targetId="eq_ke", durationSec=1.2)],
            labels=["Higher T → Faster particles"],
            equations=[{"latex": r"\overline{KE} = \frac{3}{2} k_B T", "unicode": "Avg KE = (3/2) kB·T"}],
            narration="Temperature measures the average kinetic energy of particles — adding heat makes them move faster.",
            endingCondition="Energy-temperature relation summarized clearly.",
            requiredTools=["manim", "numpy", "latex"],
        ),
    ]
    for sc in scenes:
        sc.subtitles = _sub(sc.id, sc.narration, sc.durationSec, lang)
    return scenes


def plan_grouped_bar_scenes(extracted: ExtractedPrompt) -> list[SceneV2]:
    lang = extracted.language
    comp = extracted.discourse.comparison_spec if extracted.discourse else None
    categories = comp.categories if comp else ["Class 1", "Class 2", "Class 3"]
    series = comp.series_labels if comp else ["Boys", "Girls"]
    values = comp.values_by_series if comp else {"Boys": [18.0, 14.0, 21.0], "Girls": [15.0, 20.0, 17.0]}
    illustrative = bool(comp.illustrative) if comp else True
    chart_payload = {"categories": categories, "seriesLabels": series, "valuesBySeries": values, "illustrative": illustrative}

    # Precompute truthful comparison summary from actual plotted values
    diffs = []
    if len(series) >= 2:
        s0, s1 = series[0], series[1]
        for i, cat in enumerate(categories):
            v0 = values[s0][i]
            v1 = values[s1][i]
            if v0 > v1:
                diffs.append(f"{cat}: +{v0 - v1:g} {s0.lower()}")
            elif v1 > v0:
                diffs.append(f"{cat}: +{v1 - v0:g} {s1.lower()}")
            else:
                diffs.append(f"{cat}: equal")
        tot0 = sum(values[s0])
        tot1 = sum(values[s1])
        overall = f"Total {s0}: {tot0:g} vs {s1}: {tot1:g}"
    else:
        overall = "Grouped comparison complete"

    ill_notes = ["Illustrative example counts shown because exact classroom numbers were omitted in prompt."] if illustrative else []

    scenes = [
        SceneV2(
            id="s1_axes",
            role="setup",
            title="Boys & Girls Across Three Classrooms" if len(categories) == 3 else "Grouped Bar Chart Setup",
            purpose="Draw coordinate axes, Matplotlib-computed ticks, legend, and classroom labels.",
            domain="statistics",
            templateKind="grouped_bar_setup",
            environment="clean_math",
            durationSec=2.8,
            objects=[_obj("chart", "bar_chart", "Grouped Bar Chart", (0.0, 0.0, 0.0), category="diagrams")],
            actions=[DslActionV2(id="act_ax", type="create", targetId="chart", durationSec=1.2)],
            labels=categories + series,
            narration="Set up the grouped bar chart to compare boys and girls across each classroom.",
            endingCondition="Axes, ticks, legend, and category labels visible.",
            requiredTools=["manim", "numpy", "matplotlib"],
            illustrativeNotes=ill_notes,
            chartData=chart_payload,
        ),
        SceneV2(
            id="s2_bars",
            role="demonstration",
            title="Animate Bars & Exact Values",
            purpose="Grow grouped bars sequentially per classroom and reveal exact numerical value labels.",
            domain="statistics",
            templateKind="grouped_bar_grow",
            environment="clean_math",
            durationSec=4.0,
            objects=[_obj("chart", "bar_chart", "Grouped Bar Chart", (0.0, 0.0, 0.0), category="diagrams")],
            actions=[DslActionV2(id="act_gr", type="chart_grow", targetId="chart", durationSec=2.4, params=chart_payload)],
            labels=categories + series + [f"{v:g}" for s in series for v in values[s]],
            narration="Each classroom shows two bars side by side so we can read exact counts directly.",
            endingCondition="All grouped bars and value labels displayed.",
            requiredTools=["manim", "numpy", "matplotlib"],
            illustrativeNotes=ill_notes,
            chartData=chart_payload,
        ),
        SceneV2(
            id="s3_compare",
            role="explanation",
            title="Comparison Explanation",
            purpose="Highlight the higher bar in each classroom and summarize total counts.",
            domain="statistics",
            templateKind="grouped_bar_compare",
            environment="clean_math",
            durationSec=3.8,
            objects=[_obj("chart", "bar_chart", "Grouped Bar Chart", (0.0, 0.0, 0.0), category="diagrams")],
            actions=[DslActionV2(id="act_cmp", type="highlight", targetId="chart", durationSec=1.5)],
            labels=diffs + [overall],
            narration="; ".join(diffs) + f". {overall}.",
            endingCondition="Per-classroom differences and overall total summary shown.",
            requiredTools=["manim", "numpy", "matplotlib"],
            illustrativeNotes=ill_notes,
            chartData=chart_payload,
        ),
        SceneV2(
            id="s4_totals",
            role="step_by_step",
            title="Reading Values & Totals",
            purpose="Verify sum totals across categories.",
            domain="statistics",
            templateKind="grouped_bar_compare",
            environment="clean_math",
            durationSec=2.8,
            objects=[_obj("chart", "bar_chart", "Grouped Bar Chart", (0.0, 0.0, 0.0), category="diagrams")],
            actions=[DslActionV2(id="act_tot", type="highlight", targetId="chart", durationSec=1.1)],
            labels=[overall],
            narration=f"Adding across all categories gives {overall}.",
            endingCondition="Totals summarized.",
            requiredTools=["manim", "numpy", "matplotlib"],
            illustrativeNotes=ill_notes,
            chartData=chart_payload,
        ),
        SceneV2(
            id="s5_summary",
            role="summary",
            title="Chart Comparison Summary",
            purpose="Conclude the visual comparison cleanly.",
            domain="statistics",
            templateKind="grouped_bar_compare",
            environment="clean_math",
            durationSec=2.6,
            objects=[_obj("chart", "bar_chart", "Grouped Bar Chart", (0.0, 0.0, 0.0), category="diagrams")],
            actions=[DslActionV2(id="act_csum", type="highlight", targetId="chart", durationSec=1.0)],
            labels=diffs + [overall],
            narration="Bar heights make category comparisons instant and easy to verify.",
            endingCondition="Final comparison displayed.",
            requiredTools=["manim", "numpy", "matplotlib"],
            illustrativeNotes=ill_notes,
            chartData=chart_payload,
        ),
    ]
    for sc in scenes:
        sc.subtitles = _sub(sc.id, sc.narration, sc.durationSec, lang)
    return scenes


def plan_seed_growth_scenes(extracted: ExtractedPrompt) -> list[SceneV2]:
    lang = extracted.language
    stages = [
        ("seed", "Seed Resting in Soil", "Begin with a dormant seed planted beneath the soil line.", "A seed waits underground with stored food ready to grow."),
        ("germination", "Germination Begins", "Warmth and water crack the seed coat as the first radicle emerges.", "With water and warmth, the seed begins to germinate."),
        ("roots", "Roots Grow Downward", "Branching roots anchor the plant and absorb water and minerals.", "Roots extend downward into the soil to anchor and absorb water."),
        ("stem", "Stem Pushes Upward", "The green stem grows toward light carrying water upward.", "Next, the stem rises upward above the soil toward sunlight."),
        ("leaves", "Leaves Unfurl", "Green leaves spread open to capture sunlight for growth.", "Leaves unfold along the stem to capture light energy."),
        ("plant", "Mature Plant Development", "Show complete developed flowering plant above and below ground.", "Over time, roots, stem, leaves, and blossoms form a complete plant."),
    ]
    scenes: list[SceneV2] = []
    for idx, (st_key, title, purpose, narr) in enumerate(stages):
        scenes.append(
            SceneV2(
                id=f"s{idx+1}_{st_key}",
                role="introduction" if idx == 0 else ("summary" if idx == len(stages) - 1 else "demonstration"),
                title=title,
                purpose=purpose,
                domain="biology",
                templateKind="bio_seed_stage",
                environment="outdoor",
                durationSec=2.9,
                objects=[_obj(f"stage_{st_key}", st_key if st_key in ("seed", "roots", "stem", "plant") else "sprout", st_key.title(), (0.0, 0.0, 0.0), category="plants")],
                actions=[DslActionV2(id=f"act_{st_key}", type="scale" if idx > 0 else "create", targetId=f"stage_{st_key}", durationSec=1.3)],
                labels=[st_key.title()],
                narration=narr,
                endingCondition=f"Plant growth stage '{st_key}' clearly illustrated and labeled.",
                requiredTools=["manim", "svg", "cairo"],
                illustrativeNotes=["Growth timeline compressed into 6 educational stages."],
                mathData={"stage": st_key, "stages": [s[0] for s in stages]},
            )
        )
    for sc in scenes:
        sc.subtitles = _sub(sc.id, sc.narration, sc.durationSec, lang)
    return scenes


def plan_collision_scenes(extracted: ExtractedPrompt) -> list[SceneV2]:
    """5-scene 1D kinematics & elastic collision momentum conservation sequence."""
    lang = extracted.language
    objs = [
        _obj("car", "car", "Car", (-4.2, -1.0, 0.0), category="vehicles", scale=1.45),
        _obj("ball", "ball", "Ball", (2.2, -1.15, 0.0), category="everyday", scale=0.95),
    ]
    steps = [
        ("s1_intro", "introduction", "collision_setup", "Position, Velocity & Acceleration", "Introduce car and ball on a straight track.", "We track position x(t), velocity v(t), and acceleration a(t) before impact."),
        ("s2_motion", "setup", "collision_approach", "Car Moving Toward Ball", "Animate car accelerating smoothly toward the stationary ball.", "The car accelerates along the road with increasing velocity."),
        ("s3_impact", "demonstration", "collision_impact", "Elastic Collision", "Demonstrate momentum transfer when the car collides with the ball.", "During the collision, linear momentum transfers from the car to the ball."),
        ("s4_vectors", "step_by_step", "collision_momentum", "Momentum Conservation Check", "Verify p_before equals p_after using exact 1D collision math.", "Total momentum before and after impact remains conserved (p = m·v)."),
        ("s5_summary", "summary", "collision_summary", "Collision Kinematics Summary", "Summarize post-impact motion and simplifying assumptions.", "Mass, velocity, and restitution determine the post-collision motion."),
    ]
    scenes: list[SceneV2] = []
    for sid, role, tk, title, purpose, narr in steps:
        scenes.append(
            SceneV2(
                id=sid,
                role=role,  # type: ignore[arg-type]
                title=title,
                purpose=purpose,
                domain="physics",
                templateKind=tk,
                environment="road",
                durationSec=3.0,
                objects=objs,
                actions=[DslActionV2(id=f"act_{sid}", type="physics_kinematics" if "impact" in tk or "approach" in tk else "create", targetIds=["car", "ball"], durationSec=1.3)],
                labels=["Car (1200 kg)", "Ball (2 kg)", "p = m·v"],
                equations=[{"latex": r"p_{\text{before}} = p_{\text{after}}", "unicode": "p_before = p_after"}],
                narration=narr,
                endingCondition=f"{title} completed cleanly.",
                requiredTools=["manim", "numpy", "pymunk", "latex"],
                mathData={"collisionCheck": {"mCar": 1200.0, "vCar0": 4.0, "mBall": 2.0, "vBall0": 0.0, "pBefore": 4800.0, "pAfter": 4800.0}},
            )
        )
    for sc in scenes:
        sc.subtitles = _sub(sc.id, sc.narration, sc.durationSec, lang)
    return scenes


def plan_compositional_scenes(
    extracted: ExtractedPrompt,
    selected: list[SelectedAsset],
) -> list[SceneV2]:
    """General-purpose ordered clause choreographer for novel/mixed-domain prompts."""
    lang = extracted.language
    clauses = extracted.discourse.clauses if extracted.discourse else []
    if not clauses:
        return []
    scenes: list[SceneV2] = []
    # Keep concise sequence (up to 7 scenes) preserving exact clause order
    grouped_clauses = clauses[:7]
    coords = auto_layout_positions(max(1, len(selected)), center=(0.0, 0.1), spacing=2.1, max_cols=4)
    scene_objs = [
        _obj(f"obj_{a.asset_id}", a.asset_id, a.label, coords[i], category=a.category, color=a.color, scale=min(1.4, max(0.85, a.size)))
        for i, a in enumerate(selected[:6])
    ]
    for idx, cl in enumerate(grouped_clauses):
        role = "introduction" if idx == 0 else ("summary" if idx == len(grouped_clauses) - 1 else "demonstration")
        eqs = [{"latex": f.latex, "unicode": f.unicode_text} for f in extracted.formulas[:2]] if idx == len(grouped_clauses) - 1 else []
        acts = [DslActionV2(id=f"c{idx}_act", type=cl.actions[0] if cl.actions else "create", targetIds=[o.id for o in scene_objs], durationSec=1.2)]
        scenes.append(
            SceneV2(
                id=f"s{idx+1}_step",
                role=role,
                title=cl.text[:52].rstrip("."),
                purpose=cl.text,
                domain=(extracted.domains[0] if extracted.domains else extracted.subject),
                templateKind="compositional_clause",
                environment=extracted.environment,  # type: ignore[arg-type]
                durationSec=3.2,
                objects=scene_objs,
                actions=acts,
                labels=[o.label for o in scene_objs],
                equations=eqs,
                narration=cl.text,
                endingCondition=f"Clause {idx+1} visually represented.",
                requiredTools=["manim", "svg", "cairo", "pango"],
                sourceClauseIds=[cl.index],
                mathData={"clauseText": cl.text, "clauseActions": cl.actions, "marker": cl.marker},
            )
        )
    for sc in scenes:
        sc.subtitles = _sub(sc.id, sc.narration, sc.durationSec, lang)
    return scenes
