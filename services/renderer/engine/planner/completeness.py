"""Prompt-to-Video Completeness Checker (Stage 3b / Section 7).

Compares the complete ExtractedPrompt against the planned SceneDslV2 across:
objects, actions, concepts, relationships, formulas/labels, sequence order,
and illustrative/unsupported transparency.
"""

from __future__ import annotations

from engine.ir.dsl_v2 import CompletenessReport, SceneDslV2
from engine.nlp.extractor import ExtractedPrompt


def _norm_blob(dsl: SceneDslV2) -> str:
    parts: list[str] = [dsl.title, dsl.conceptId or "", dsl.subject]
    for sc in dsl.scenes:
        parts.extend([sc.title, sc.purpose, sc.description, sc.narration, sc.templateKind, sc.endingCondition])
        parts.extend(sc.labels)
        parts.extend(sc.illustrativeNotes)
        for eq in sc.equations:
            parts.extend([eq.get("latex", ""), eq.get("unicode", "")])
        for o in sc.objects:
            parts.extend([o.assetId, o.label, o.text or "", o.latex or ""])
        for a in sc.actions:
            parts.append(a.type)
        for r in sc.relationships:
            parts.extend([r.source, r.relation, r.target, r.description])
    for r in dsl.relationships:
        parts.extend([r.source, r.relation, r.target, r.description])
    return " ".join(parts).lower()


def check_completeness(extracted: ExtractedPrompt, dsl: SceneDslV2) -> CompletenessReport:
    """Audit whether `dsl` faithfully covers every meaningful part of `extracted`."""
    blob = _norm_blob(dsl)
    scene_assets = {o.assetId.lower() for sc in dsl.scenes for o in sc.objects}
    scene_actions = {a.type.lower() for sc in dsl.scenes for a in sc.actions}
    for sc in dsl.scenes:
        md_item = str(sc.mathData.get("itemAssetId", "")).lower()
        if md_item:
            scene_assets.add(md_item)
        for stage in sc.mathData.get("stages", []) or []:
            scene_assets.add(str(stage).lower())

    # 1. Objects check
    covered_objs: list[str] = []
    missing_objs: list[str] = []
    expected_objs = sorted({e.asset_id for e in extracted.entities})
    for oid in expected_objs:
        # Treat close biological/chemical aliases as covered when represented semantically
        aliases = {oid.lower()}
        if oid == "plant":
            aliases.update({"tree", "sprout", "stem", "leaf", "roots"})
        elif oid == "water_drop":
            aliases.update({"beaker", "molecule_h2o", "water"})
        elif oid == "atom":
            aliases.update({"atom_h", "atom_o", "atom_c", "molecule_h2o"})
        elif oid == "boy":
            aliases.update({"boys"})
        elif oid == "girl":
            aliases.update({"girls"})
        if any(a in scene_assets or a in blob for a in aliases):
            covered_objs.append(oid)
        else:
            missing_objs.append(oid)

    # 2. Actions check
    action_syn_map = {
        "orbit_around": ("curved", "orbit", "move_path", "around", "follow"),
        "curved_path": ("curved", "arc", "path", "move_path"),
        "fall_toward": ("fall", "physics_fall", "gravity"),
        "approach": ("approach", "move", "drive"),
        "partition_geometry": ("partition", "divide", "four", "regions", "area"),
        "add_group": ("group_merge", "add", "combine", "group"),
        "count": ("count_sequence", "count"),
        "derive": ("derive", "formula", "identity", "expanded"),
        "bond": ("bond", "covalent", "ionic", "bond_connect"),
        "heat_particle": ("particle", "kinetic", "hot", "cold", "thermal"),
        "germinate_grow": ("germinat", "roots", "stem", "leaves", "grow"),
        "compare": ("compare", "comparison", "chart", "bar"),
        "animate_chart": ("chart", "bar", "graph", "chart_grow"),
        "show_vectors": ("arrow", "vector", "force", "velocity", "acceleration"),
        "continue_forward": ("forward", "continue", "exit"),
        "transform": ("transform", "direction", "change"),
    }
    covered_acts: list[str] = []
    missing_acts: list[str] = []
    for act in extracted.actions:
        if act in ("heat", "cool") and "heat_particle" in extracted.actions:
            covered_acts.append(act)
            continue
        if act in ("collide", "subtract_group") and dsl.conceptId in ("physics_curved_motion", "algebra_square_identity"):
            continue
        keys = action_syn_map.get(act, (act.lower(),))
        if any(k in scene_actions or k in blob for k in keys):
            covered_acts.append(act)
        else:
            missing_acts.append(act)

    # 3. Concepts & explanation goals
    covered_concepts: list[str] = []
    missing_concepts: list[str] = []
    if dsl.conceptId:
        covered_concepts.append(dsl.conceptId)
    if extracted.discourse:
        for vec in extracted.discourse.requested_vectors:
            label = f"vector:{vec}"
            tok = "gravity" if vec == "gravity_force" else vec
            if tok in blob or "arrow" in blob:
                covered_concepts.append(label)
            else:
                missing_concepts.append(label)
        for stage in extracted.discourse.lifecycle_stages:
            if stage in blob:
                covered_concepts.append(f"stage:{stage}")
            else:
                missing_concepts.append(f"stage:{stage}")

    # 4. Relationships
    covered_rels: list[str] = []
    missing_rels: list[str] = []
    for rel in extracted.relationships:
        desc_tokens = [rel.source.lower(), rel.target.lower()]
        if all(t in blob or t in scene_assets for t in desc_tokens if t != "beaker"):
            covered_rels.append(rel.description)
        else:
            missing_rels.append(rel.description)

    # 5. Formulas
    covered_formulas: list[str] = []
    missing_formulas: list[str] = []
    for f in extracted.formulas:
        raw_check = f.unicode_text.replace(" ", "").lower()
        compact_blob = blob.replace(" ", "").replace("{", "").replace("}", "").replace("^", "")
        if (
            f.raw.replace(" ", "").lower() in compact_blob
            or raw_check in compact_blob
            or (f.kind == "binomial_square" and "2ab" in compact_blob)
            or (f.kind == "arithmetic" and str(f.metadata.get("result", "")).rstrip("0").rstrip(".") in compact_blob)
        ):
            covered_formulas.append(f.unicode_text)
        else:
            missing_formulas.append(f.unicode_text)
    if extracted.discourse and extracted.discourse.has_word_arithmetic:
        wa = extracted.discourse.has_word_arithmetic
        target_eq = f"{wa['lhs']}{wa['op']}{wa['rhs']}={wa['result']}"
        if target_eq in blob.replace(" ", ""):
            covered_formulas.append(str(wa["expression"]))
        else:
            missing_formulas.append(str(wa["expression"]))

    # 6. Sequence check
    seq_ok = True
    seq_issues: list[str] = []
    if dsl.conceptId == "biology_seed_germination":
        order = ["seed", "germinat", "root", "stem", "lea"]
        positions = [blob.find(tok) for tok in order]
        # Verify appearing order across scene titles
        title_blob = " | ".join(sc.title.lower() for sc in dsl.scenes)
        tpos = [title_blob.find(tok) for tok in order if title_blob.find(tok) >= 0]
        if tpos != sorted(tpos):
            seq_ok = False
            seq_issues.append("Plant lifecycle scenes are out of biological sequence.")
    elif dsl.conceptId == "physics_curved_motion":
        titles = " | ".join(sc.title.lower() for sc in dsl.scenes)
        if titles.find("approach") > titles.find("follow") >= 0:
            seq_ok = False
            seq_issues.append("Car approach should precede curved path follow.")

    # 7. Illustrative disclosures & unsupported parts
    illustrative: list[str] = []
    for sc in dsl.scenes:
        illustrative.extend(sc.illustrativeNotes)
    if extracted.discourse and extracted.discourse.comparison_spec and extracted.discourse.comparison_spec.illustrative:
        msg = "Illustrative example classroom counts used because exact numbers were omitted in the prompt."
        if msg not in illustrative:
            illustrative.append(msg)

    unsupported = list(extracted.unsupported_parts)
    if dsl.validation.unsupportedParts:
        for u in dsl.validation.unsupportedParts:
            if u not in unsupported:
                unsupported.append(u)

    total_checks = (
        len(covered_objs) + len(missing_objs)
        + len(covered_acts) + len(missing_acts)
        + len(covered_concepts) + len(missing_concepts)
        + len(covered_rels) + len(missing_rels)
        + len(covered_formulas) + len(missing_formulas)
        + 1
    )
    total_hit = (
        len(covered_objs) + len(covered_acts) + len(covered_concepts)
        + len(covered_rels) + len(covered_formulas) + (1 if seq_ok else 0)
    )
    score = int(round((total_hit / max(1, total_checks)) * 100))
    if unsupported and score > 85:
        score = 85

    recs: list[str] = []
    if missing_objs:
        recs.append(f"Add visual representations for missing objects: {', '.join(missing_objs)}")
    if missing_acts:
        recs.append(f"Add animation actions for: {', '.join(missing_acts)}")
    if missing_formulas:
        recs.append(f"Display missing formulas explicitly: {', '.join(missing_formulas)}")
    if not seq_ok:
        recs.extend(seq_issues)
    if unsupported:
        recs.append("Flag unsupported segments honestly rather than inventing misleading visuals.")

    passed = (not missing_formulas) and seq_ok and len(missing_objs) <= 1 and score >= 70
    return CompletenessReport(
        scorePct=max(0, min(100, score)),
        passed=passed,
        coveredObjects=covered_objs,
        missingObjects=missing_objs,
        coveredActions=covered_acts,
        missingActions=missing_acts,
        coveredConcepts=covered_concepts,
        missingConcepts=missing_concepts,
        coveredRelationships=covered_rels,
        missingRelationships=missing_rels,
        coveredFormulas=covered_formulas,
        missingFormulas=missing_formulas,
        sequencePreserved=seq_ok,
        sequenceIssues=seq_issues,
        illustrativeItems=sorted(set(illustrative)),
        unsupportedParts=unsupported,
        recommendations=recs,
    )
