"""Universal Deterministic Prompt -> Scene DSL v2.0 Planner (strictly no AI).

Wires Stage 1 (discourse + SymPy formula analysis) -> Stage 2 (domain selection) ->
Stage 3 (structured SceneSpec via modular domain planners) -> Completeness Checker
(with targeted enrichment pass) -> Tool Selection -> Scientific Validation.
"""

from __future__ import annotations

from typing import Any

from engine.ir.dsl_v2 import ExportProfile, RelationshipEdge, SceneDslV2, SceneV2
from engine.nlp.extractor import ExtractedPrompt, extract_prompt_semantics
from engine.nlp.knowledge_loader import KnowledgeBase, get_knowledge_base
from engine.object_registry.selector import select_visual_objects
from engine.planner.completeness import check_completeness
from engine.planner.domain_planners import (
    plan_algebra_square_scenes,
    plan_arithmetic_scenes,
    plan_collision_scenes,
    plan_compositional_scenes,
    plan_curved_motion_scenes,
    plan_gravity_scenes,
    plan_grouped_bar_scenes,
    plan_seed_growth_scenes,
    plan_thermal_particle_scenes,
    plan_water_molecule_scenes,
)
from engine.planner.domain_planners import _obj  # noqa: PLC2701
from engine.toolchain.selector import select_tools_for_prompt
from engine.toolchain.toolchain import probe_toolchain
from engine.validator.suite import validate_dsl_v2


def _enrich_missing_objects(extracted: ExtractedPrompt, dsl: SceneDslV2) -> None:
    """Single deterministic recovery pass adding any missed explicitly requested objects."""
    if not dsl.completeness.missingObjects or not dsl.scenes:
        return
    last = dsl.scenes[-1]
    existing_ids = {o.id for o in last.objects}
    for i, oid in enumerate(dsl.completeness.missingObjects[:4]):
        new_id = f"extra_{oid}"
        if new_id not in existing_ids:
            last.objects.append(_obj(new_id, oid, oid.replace("_", " ").title(), (-2.0 + i * 1.4, -2.0, 0.0)))
            last.labels.append(oid.replace("_", " ").title())


def _select_scenes(
    extracted: ExtractedPrompt,
    selected: list[Any],
    kb: KnowledgeBase,
) -> list[SceneV2]:
    cid = extracted.concept_id

    if cid == "math_visual_addition" or (
        extracted.equations and extracted.equations[0].get("kind") == "arithmetic" and cid not in ("algebra_square_identity", "physics_curved_motion")
    ):
        extracted.concept_id = "math_visual_addition"
        return plan_arithmetic_scenes(extracted, selected)
    if cid == "algebra_square_identity":
        return plan_algebra_square_scenes(extracted)
    if cid == "physics_gravity_fall":
        return plan_gravity_scenes(extracted)
    if cid == "physics_curved_motion":
        return plan_curved_motion_scenes(extracted)
    if cid == "physics_kinematics_collision":
        return plan_collision_scenes(extracted)
    if cid == "chemistry_water_molecule":
        return plan_water_molecule_scenes(extracted)
    if cid == "physics_thermal_particles":
        return plan_thermal_particle_scenes(extracted)
    if cid in ("stats_grouped_bar_chart", "stats_bar_chart"):
        return plan_grouped_bar_scenes(extracted)
    if cid == "biology_seed_germination":
        return plan_seed_growth_scenes(extracted)

    # Known legacy concepts (photosynthesis, thermometer, story child tree)
    concept = kb.concepts_by_id.get(cid or "") if cid else None
    if concept is not None:
        seq = concept.get("sceneSequence") or []
        comp = plan_compositional_scenes(extracted, selected)
        if len(comp) >= max(5, len(seq)):
            return comp
        from engine.ir.dsl_v2 import DslActionV2
        from engine.object_registry.selector import auto_layout_positions

        coords = auto_layout_positions(max(1, len(selected)), center=(0.0, 0.1), spacing=1.9, max_cols=4)
        base_objs = [
            _obj(f"obj_{a.asset_id}", a.asset_id, a.label, coords[i], category=a.category, color=a.color, scale=min(1.4, max(0.85, a.size)))
            for i, a in enumerate(selected[:6])
        ]
        seq_scenes: list[SceneV2] = []
        for idx, step in enumerate(seq):
            title_s = step["titleTe"] if extracted.language == "te" else step["titleEn"]
            seq_scenes.append(
                SceneV2(
                    id=f"s{idx+1}_{step['role']}",
                    role=step["role"],
                    title=title_s,
                    purpose=str(concept.get("summaryEn", title_s)),
                    domain=str(concept.get("subject", extracted.subject)),
                    templateKind=f"{cid}_{step['role']}",
                    environment=extracted.environment,  # type: ignore[arg-type]
                    durationSec=float(step.get("minDurationSec", 2.8)),
                    objects=base_objs,
                    actions=[DslActionV2(id=f"s{idx+1}_act", type="create", targetIds=[o.id for o in base_objs], durationSec=1.0)],
                    labels=[o.label for o in base_objs],
                    narration=str(concept.get("summaryTe") if extracted.language == "te" else concept.get("summaryEn") or title_s),
                    endingCondition=f"{title_s} illustrated.",
                    requiredTools=["manim", "svg", "cairo", "pango"],
                )
            )
        if seq_scenes:
            return seq_scenes

    # General compositional clause-by-clause planner for ANY novel prompt
    comp = plan_compositional_scenes(extracted, selected)
    if comp:
        return comp
    return plan_compositional_scenes(extracted, selected)


def plan_prompt_to_dsl_v2(
    prompt: str,
    *,
    language: str | None = None,
    style_override: str | None = None,
    environment_override: str | None = None,
    engine_override: str | None = None,
    theme: str = "light",
    manual_object_overrides: dict[str, str] | None = None,
    export_profile: dict[str, Any] | None = None,
    kb: KnowledgeBase | None = None,
) -> SceneDslV2:
    """Execute the full deterministic prompt-to-DSL pipeline (zero AI)."""
    kb = kb or get_knowledge_base()
    extracted = extract_prompt_semantics(prompt, override_lang=language, kb=kb)
    if style_override:
        extracted.style = style_override
    if environment_override:
        extracted.environment = environment_override

    selected = select_visual_objects(extracted, manual_overrides=manual_object_overrides, kb=kb)
    scenes = _select_scenes(extracted, selected, kb)

    if not scenes:
        scenes = [
            SceneV2(
                id="s1_unsupported",
                role="introduction",
                title="Prompt Needs More Detail",
                purpose="No recognizable educational concept or visual objects were extracted.",
                domain="general",
                templateKind="unsupported",
                durationSec=2.0,
                narration="Please specify concrete objects, concepts, or formulas to animate.",
            )
        ]

    if engine_override in ("manim", "svg", "html_css_js"):
        for sc in scenes:
            sc.engine = engine_override  # type: ignore[arg-type]

    # Automatic tool selection justified by the actual prompt
    tc = probe_toolchain(run_latex_test=False)
    domains = extracted.domains or [extracted.subject]
    selected_tools = select_tools_for_prompt(
        domains=domains,
        has_formulas=bool(extracted.formulas or any(sc.equations for sc in scenes)),
        needs_physics_sim=extracted.concept_id in ("physics_gravity_fall", "physics_curved_motion", "physics_thermal_particles"),
        needs_chart=extracted.concept_id in ("stats_grouped_bar_chart", "stats_bar_chart"),
        needs_graph_layout=any(d == "computer_science" for d in domains),
        needs_3d=bool(extracted.discourse and extracted.discourse.wants_3d),
        needs_chemistry=extracted.concept_id == "chemistry_water_molecule" or "chemistry" in domains,
        toolchain_checks=tc.get("checks"),
    )

    concept = kb.concepts_by_id.get(extracted.concept_id or "") if extracted.concept_id else None
    if extracted.concept_id == "math_visual_addition" and extracted.equations:
        title = f"Visual Addition: {extracted.equations[0].get('expression', '')}".strip()
    elif extracted.concept_id == "algebra_square_identity" and extracted.formulas:
        title = f"Geometric Proof of {extracted.formulas[0].unicode_text}"
    elif concept:
        title = concept["labelTe"] if extracted.language == "te" else concept["labelEn"]
    else:
        title = extracted.normalized[:72] or "Untitled Animation"

    profile = ExportProfile(**(export_profile or {}))
    dsl = SceneDslV2(
        dslVersion="2.0",
        title=title,
        prompt=prompt.strip(),
        language=extracted.language,
        subject=extracted.subject,
        conceptId=extracted.concept_id,
        style=extracted.style,  # type: ignore[arg-type]
        theme="dark_3b1b" if theme == "dark_3b1b" else "light",
        domains=domains,
        selectedTools=selected_tools,
        defaultEnvironment=extracted.environment,  # type: ignore[arg-type]
        exportProfile=profile,
        scenes=scenes,
        relationships=[
            RelationshipEdge(source=r.source, relation=r.relation, target=r.target, description=r.description)
            for r in extracted.relationships
        ],
        knowledgeVersion=kb.version,
        policy="strict_no_ai",
    )

    dsl.validation.unsupportedParts = list(extracted.unsupported_parts)
    dsl.completeness = check_completeness(extracted, dsl)
    if not dsl.completeness.passed and dsl.completeness.missingObjects:
        _enrich_missing_objects(extracted, dsl)
        dsl.completeness = check_completeness(extracted, dsl)
    dsl.validation = validate_dsl_v2(dsl, kb=kb)
    return dsl
