"""Deterministic semantic extractor: entities, numbers, equations, units, actions & relationships."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .discourse import DiscourseAnalysis, analyze_discourse
from .knowledge_loader import KnowledgeBase, get_knowledge_base
from .language import LanguageCode, detect_language
from .normalizer import normalize_text
from .tokenizer import stem_en, stem_te, tokenize, word_tokens
from engine.math_engine.formula_engine import FormulaAnalysis, analyze_formula

_ARITHMETIC_RE = re.compile(
    r"(?<!\w)(\d+(?:\.\d+)?)\s*([+\-*/])\s*(\d+(?:\.\d+)?)(?:\s*=\s*(\d+(?:\.\d+)?))?(?!\w)"
)
_ALGEBRA_SQ_RE = re.compile(r"\(\s*([a-zA-Z])\s*([+\-])\s*([a-zA-Z])\s*\)\s*(?:\^2|²)", re.IGNORECASE)
_UNIT_VAL_RE = re.compile(
    r"(-?\d+(?:\.\d+)?)\s*(°C|°F|K|m/s\^2|m/s²|m/s|km/h|cm|km|m|sec|s|min|kg|g|N|J|V|A|Ω|celsius|fahrenheit|kelvin)\b",
    re.IGNORECASE,
)
_COUNT_LABEL_RE = re.compile(
    r"(?:^|[,;\n\-•])\s*([A-Za-z\u0C00-\u0C7F][A-Za-z\u0C00-\u0C7F ]{0,24}?)\s*[:=]\s*(\d+(?:\.\d+)?)",
    re.MULTILINE,
)


@dataclass
class ExtractedEntity:
    asset_id: str
    raw_term: str
    quantity: int = 1
    color: str | None = None
    source: str = "explicit"
    score: int = 10


@dataclass
class ExtractedRelationship:
    source: str
    relation: str
    target: str
    description: str


@dataclass
class ExtractedPrompt:
    raw_prompt: str
    normalized: str
    language: LanguageCode
    tokens: list[str]
    words: list[str]
    subject: str
    concept_id: str | None
    style: str
    environment: str
    entities: list[ExtractedEntity] = field(default_factory=list)
    numbers: list[float] = field(default_factory=list)
    equations: list[dict[str, Any]] = field(default_factory=list)
    units: list[dict[str, Any]] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    relationships: list[ExtractedRelationship] = field(default_factory=list)
    chart_data: dict[str, float] = field(default_factory=dict)
    unsupported_parts: list[str] = field(default_factory=list)
    conditions: list[str] = field(default_factory=list)
    discourse: DiscourseAnalysis | None = None
    formulas: list[FormulaAnalysis] = field(default_factory=list)
    domains: list[str] = field(default_factory=list)
    mixed_domains: bool = False


def _match_phrases(norm_lower: str, phrase_map: dict[str, list[str]]) -> list[str]:
    hits: list[str] = []
    for key, phrases in phrase_map.items():
        for phrase in phrases:
            p = phrase.lower()
            if p.isascii() and len(p) <= 4:
                if re.search(rf"\b{re.escape(p)}\b", norm_lower):
                    hits.append(key)
                    break
            elif p in norm_lower:
                hits.append(key)
                break
    return hits


def _detect_concept(norm_lower: str, lang: LanguageCode, kb: KnowledgeBase) -> tuple[str | None, str]:
    best_id: str | None = None
    best_score = 0
    best_subject = "general_science"

    for concept in kb.concepts:
        score = 0
        kws = list(concept.get("keywordsEn") or []) + list(concept.get("keywordsTe") or [])
        for kw in kws:
            k = kw.lower()
            if k in norm_lower:
                score += 4 if len(k.split()) > 1 else 2
        if score > best_score:
            best_score = score
            best_id = concept["id"]
            best_subject = concept.get("subject", "general_science")

    if best_score >= 4:
        return best_id, best_subject

    # Fall back to subject keyword scoring from dictionaries
    subj_scores: dict[str, int] = {}
    for dic in (kb.dict_en, kb.dict_te):
        for subj, kws in (dic.get("subjectKeywords") or {}).items():
            for kw in kws:
                if kw.lower() in norm_lower:
                    subj_scores[subj] = subj_scores.get(subj, 0) + 2
    if subj_scores:
        best_subject = max(subj_scores, key=lambda k: subj_scores[k])
    return best_id if best_score >= 2 else None, best_subject


def _extract_entities(words: list[str], norm_lower: str, lang: LanguageCode, kb: KnowledgeBase) -> list[ExtractedEntity]:
    dic = kb.dictionary(lang)
    en_nums = kb.dict_en.get("numberWords") or {}
    te_nums = kb.dict_te.get("numberWords") or {}
    all_nums = {**en_nums, **te_nums}
    color_words = {**(kb.dict_en.get("colorWords") or {}), **(kb.dict_te.get("colorWords") or {})}

    found: dict[str, ExtractedEntity] = {}
    syn_map = {**kb.synonyms_en, **kb.synonyms_te}

    # Multi-word synonym pass first (longest phrase wins)
    for phrase in sorted(syn_map.keys(), key=len, reverse=True):
        if " " in phrase and phrase in norm_lower:
            asset_id = syn_map[phrase]
            if asset_id in kb.objects_by_id and asset_id not in found:
                found[asset_id] = ExtractedEntity(
                    asset_id=asset_id, raw_term=phrase, quantity=1, source="synonym", score=12
                )

    for idx, word in enumerate(words):
        stemmed = stem_te(word) if lang == "te" else stem_en(word)
        asset_id: str | None = None
        source = "explicit"
        if word in kb.objects_by_id:
            asset_id = word
        elif stemmed in kb.objects_by_id:
            asset_id = stemmed
        elif word in syn_map:
            asset_id = syn_map[word]
            source = "synonym"
        elif stemmed in syn_map:
            asset_id = syn_map[stemmed]
            source = "synonym"
        if not asset_id or asset_id not in kb.objects_by_id:
            continue

        # Look left up to 2 tokens for quantity or color
        qty = 1
        color: str | None = None
        for back in (1, 2):
            if idx - back < 0:
                continue
            prev = words[idx - back]
            if prev.isdigit() and 1 <= int(prev) <= 24:
                qty = int(prev)
            elif prev in all_nums and prev not in ("a", "an") and 1 <= int(all_nums[prev]) <= 24:
                qty = int(all_nums[prev])
            if prev in color_words and color is None:
                color = color_words[prev]

        existing = found.get(asset_id)
        if existing:
            if qty > existing.quantity:
                existing.quantity = qty
            if color and not existing.color:
                existing.color = color
            existing.score += 4
        else:
            found[asset_id] = ExtractedEntity(
                asset_id=asset_id, raw_term=word, quantity=qty, color=color, source=source, score=10
            )

    return list(found.values())


def _extract_equations(normalized: str) -> list[dict[str, Any]]:
    eqs: list[dict[str, Any]] = []
    for m in _ALGEBRA_SQ_RE.finditer(normalized):
        a, op, b = m.group(1), m.group(2), m.group(3)
        eqs.append(
            {
                "kind": "algebra_square",
                "a": a,
                "b": b,
                "sign": op,
                "expression": f"({a} {op} {b})²",
                "expanded": f"{a}² {op} 2{a}{b} + {b}²",
            }
        )
    for m in _ARITHMETIC_RE.finditer(normalized):
        lhs = float(m.group(1))
        op = m.group(2)
        rhs = float(m.group(3))
        if op == "+":
            result = lhs + rhs
        elif op == "-":
            result = lhs - rhs
        elif op == "*":
            result = lhs * rhs
        elif op == "/" and rhs != 0:
            result = lhs / rhs
        else:
            continue
        stated = float(m.group(4)) if m.group(4) is not None else None
        eqs.append(
            {
                "kind": "arithmetic",
                "lhs": lhs,
                "op": op,
                "rhs": rhs,
                "result": result,
                "stated": stated,
                "expression": f"{m.group(1)} {op} {m.group(3)} = {int(result) if result.is_integer() else round(result, 4)}",
            }
        )
    return eqs


def _extract_relationships(
    norm_lower: str,
    entities: list[ExtractedEntity],
    actions: list[str],
    concept_id: str | None,
) -> list[ExtractedRelationship]:
    rels: list[ExtractedRelationship] = []
    ids = [e.asset_id for e in entities]

    if "move_toward" in actions and "car" in ids and "ball" in ids:
        rels.append(ExtractedRelationship("car", "moves_toward", "ball", "Car moves toward the ball."))
    elif "move_toward" in actions and len(ids) >= 2:
        rels.append(ExtractedRelationship(ids[0], "moves_toward", ids[1], f"{ids[0]} moves toward {ids[1]}."))

    if ("collide" in actions or concept_id == "physics_kinematics_collision") and len(ids) >= 2:
        rels.append(ExtractedRelationship(ids[0], "collides_with", ids[1], f"{ids[0]} collides with {ids[1]}."))

    if ("fall" in actions or "gravity" in norm_lower) and ("earth" in ids or concept_id == "physics_gravity_fall"):
        falling = next((x for x in ids if x in ("apple", "ball", "box", "seed")), "ball")
        rels.append(ExtractedRelationship(falling, "pulled_by_gravity_toward", "earth", f"{falling} falls toward Earth due to gravity."))

    if concept_id == "biology_photosynthesis" or "photosynthesis" in norm_lower:
        rels.extend([
            ExtractedRelationship("sun", "shines_onto", "plant", "Sunlight reaches the plant leaves."),
            ExtractedRelationship("water_drop", "enters", "roots", "Water enters through the roots."),
            ExtractedRelationship("molecule_co2", "absorbed_by", "leaf", "Carbon dioxide enters the leaves."),
            ExtractedRelationship("leaf", "releases", "molecule_o2", "Oxygen is released from the plant."),
        ])

    if concept_id == "chemistry_water_molecule" or ("water molecule" in norm_lower) or ("h2o" in norm_lower):
        rels.append(ExtractedRelationship("atom_h", "bonds_with", "atom_o", "Two hydrogen atoms bond covalently with one oxygen atom to form H₂O."))

    if "add_group" in actions and entities:
        rels.append(ExtractedRelationship(entities[0].asset_id, "combines_with", entities[0].asset_id, f"Two groups of {entities[0].asset_id} combine together."))

    if "heat" in actions or "cool" in actions or concept_id == "weather_temperature_thermometer":
        rels.append(ExtractedRelationship("flame", "heats", "thermometer", "Heating raises thermometer reading."))
        rels.append(ExtractedRelationship("ice_cube", "cools", "thermometer", "Cooling lowers thermometer reading."))

    if "plant" in actions and "water" in actions:
        rels.extend([
            ExtractedRelationship("child", "plants", "seed", "Child plants a seed in soil."),
            ExtractedRelationship("watering_can", "waters", "sprout", "Water helps the seed sprout and grow."),
            ExtractedRelationship("sprout", "grows_into", "tree", "Sprout grows into a full tree."),
        ])

    return rels


def _detect_unsupported_parts(norm_lower: str, concept_id: str | None, entities: list[ExtractedEntity]) -> list[str]:
    unsupported: list[str] = []
    # Explicit frontier / out-of-scope checks without ever fabricating facts
    out_of_scope_terms = [
        ("quantum entanglement", "Quantum entanglement simulation"),
        ("general relativity", "General relativity spacetime curvature"),
        ("protein folding", "3D protein folding dynamics"),
        ("krebs cycle", "Detailed Krebs cycle intermediates"),
        ("calvin cycle", "Detailed Calvin cycle molecular intermediates"),
        ("fluid dynamics", "Navier-Stokes fluid simulation"),
        ("cfd", "Computational fluid dynamics"),
        ("3d photoreal", "Photorealistic 3D rendering"),
    ]
    for phrase, label in out_of_scope_terms:
        if phrase in norm_lower:
            unsupported.append(label)
    if concept_id is None and not entities:
        unsupported.append("No matching concept or visual object found in offline knowledge library")
    return unsupported


def extract_prompt_semantics(prompt: str, override_lang: str | None = None, kb: KnowledgeBase | None = None) -> ExtractedPrompt:
    kb = kb or get_knowledge_base()
    normalized = normalize_text(prompt)
    lang: LanguageCode = (
        override_lang  # type: ignore[assignment]
        if override_lang in ("en", "te", "hi")
        else detect_language(normalized)
    )
    norm_lower = normalized.lower()
    tokens = tokenize(normalized)
    words = word_tokens(normalized)

    concept_id, subject = _detect_concept(norm_lower, lang, kb)
    concept = kb.concepts_by_id.get(concept_id) if concept_id else None

    actions = sorted(set(
        _match_phrases(norm_lower, kb.dict_en.get("actionVerbs") or {})
        + _match_phrases(norm_lower, kb.dict_te.get("actionVerbs") or {})
    ))
    entities = _extract_entities(words, norm_lower, lang, kb)
    equations = _extract_equations(normalized)

    # Extract numerical values
    numbers = [float(t) for t in tokens if re.fullmatch(r"\d+(?:\.\d+)?", t)]

    # Extract units & values
    unit_aliases = {**(kb.dict_en.get("unitAliases") or {}), **(kb.dict_te.get("unitAliases") or {})}
    units = []
    for m in _UNIT_VAL_RE.finditer(normalized):
        val = float(m.group(1))
        raw_u = m.group(2).lower().replace("^2", "²")
        norm_u = unit_aliases.get(raw_u, m.group(2))
        units.append({"value": val, "unit": norm_u})

    # Extract explicit chart pairs (e.g., "Boys: 12, Girls: 18" or "- Apple: 8")
    chart_data: dict[str, float] = {}
    for m in _COUNT_LABEL_RE.finditer(normalized):
        label = m.group(1).strip()
        if label.lower() not in ("scene", "title", "step", "prompt"):
            chart_data[label] = float(m.group(2))

    # Conditions
    conditions = _match_phrases(norm_lower, kb.dict_en.get("relationPhrases") or {})

    # Style & environment selection
    style = concept.get("recommendedStyle", "educational_cartoon") if concept else "educational_cartoon"
    for hint, st_id in (kb.dict_en.get("styleHints") or {}).items():
        if hint in norm_lower:
            style = st_id
            break
    for hint, st_id in (kb.dict_te.get("styleHints") or {}).items():
        if hint in norm_lower:
            style = st_id
            break

    environment = concept.get("recommendedEnvironment", "clean_math") if concept else "clean_math"
    for hint, env_id in (kb.dict_en.get("environmentHints") or {}).items():
        if re.search(rf"\b{re.escape(hint)}\b", norm_lower):
            environment = env_id
            break
    for hint, env_id in (kb.dict_te.get("environmentHints") or {}).items():
        if hint in norm_lower:
            environment = env_id
            break

    # First run full multi-sentence discourse & SymPy formula analysis
    discourse = analyze_discourse(normalized, chart_data=chart_data)
    formulas = analyze_formula(normalized)

    # Disambiguate concept routing using full semantic cues (prevents keyword hijacks)
    if discourse.wants_thermal_particles:
        concept_id = "physics_thermal_particles"
        subject = "physics"
    elif discourse.has_water_molecule:
        concept_id = "chemistry_water_molecule"
        subject = "chemistry"
    elif discourse.lifecycle_stages and not re.search(r"\b(?:child|kid|boy|girl)\b", norm_lower):
        concept_id = "biology_seed_germination"
        subject = "biology"
    elif discourse.motion_spec and discourse.motion_spec.kind == "curved_around":
        concept_id = "physics_curved_motion"
        subject = "physics"
    elif discourse.motion_spec and discourse.motion_spec.kind == "free_fall":
        concept_id = "physics_gravity_fall"
        subject = "physics"
    elif discourse.has_word_arithmetic is not None:
        concept_id = "math_visual_addition"
        subject = "mathematics"
        wa = discourse.has_word_arithmetic
        equations = [
            {
                "kind": "arithmetic",
                "lhs": float(wa["lhs"]),
                "op": str(wa["op"]),
                "rhs": float(wa["rhs"]),
                "result": float(wa["result"]),
                "stated": float(wa["stated"]) if wa.get("stated") is not None else None,
                "expression": str(wa["expression"]),
                "item": str(wa["item"]),
                "explainWhy": bool(wa.get("explainWhy")),
                "countAll": bool(wa.get("countAll")),
            }
        ]
    elif discourse.comparison_spec is not None and discourse.comparison_spec.chart_type == "grouped_bar":
        concept_id = "stats_grouped_bar_chart"
        subject = "statistics"
    elif any(f.kind == "binomial_square" for f in formulas):
        concept_id = "algebra_square_identity"
        subject = "algebra"
    elif discourse.comparison_spec is not None:
        concept_id = "stats_bar_chart"
        subject = "statistics"

    # Recompute actions combining dictionary + discourse verb frames
    actions = sorted(set(actions + discourse.actions))

    # Ensure core visual entities mentioned in discourse word arithmetic / lifecycle / motion appear
    if discourse.has_word_arithmetic:
        item = str(discourse.has_word_arithmetic["item"])
        if item in kb.objects_by_id and not any(e.asset_id == item for e in entities):
            entities.insert(0, ExtractedEntity(asset_id=item, raw_term=item, quantity=int(discourse.has_word_arithmetic["lhs"]), source="explicit", score=15))

    relationships = _extract_relationships(norm_lower, entities, actions, concept_id)
    if concept_id == "physics_curved_motion" and discourse.motion_spec:
        relationships = [
            ExtractedRelationship(discourse.motion_spec.mover, "moves_around", discourse.motion_spec.anchor or "center", f"{discourse.motion_spec.mover} moves along a curved path around stationary {discourse.motion_spec.anchor or 'point'}.")
        ]
    elif concept_id == "physics_thermal_particles":
        relationships = [
            ExtractedRelationship("beaker", "compared_with", "beaker", "Hot water particles move faster than cold water particles due to higher thermal kinetic energy.")
        ]
    elif concept_id == "biology_seed_germination":
        relationships = [
            ExtractedRelationship("seed", "germinates_into", "roots", "Seed absorbs water and germinates, extending roots downward."),
            ExtractedRelationship("roots", "supports", "stem", "Roots anchor the plant as the stem rises upward."),
            ExtractedRelationship("stem", "grows", "leaves", "Stem develops leaves that capture sunlight for growth."),
        ]

    # Re-evaluate unsupported parts AFTER semantic disambiguation
    unsupported = _detect_unsupported_parts(norm_lower, concept_id, entities)

    # Upgrade subject & style cleanly when equations / charts strongly signal math or stats
    if concept_id == "algebra_square_identity":
        style = "math_viz"
        environment = "clean_math"
    elif concept_id in ("stats_bar_chart", "stats_grouped_bar_chart"):
        style = "professional_presentation"
        environment = "clean_math"
    elif concept_id == "physics_curved_motion":
        style = "physics_viz"
        environment = "road"
    elif concept_id == "physics_thermal_particles":
        style = "physics_viz"
        environment = "laboratory"
    elif concept_id == "biology_seed_germination":
        style = "biology_viz"
        environment = "outdoor"

    # Merge explicit equations + discourse word arithmetic cleanly
    if equations and equations[0]["kind"] == "algebra_square" and not concept_id:
        concept_id = "algebra_square_identity"
        subject = "algebra"
        style = "math_viz"
    elif equations and equations[0]["kind"] == "arithmetic" and entities and not concept_id:
        concept_id = "math_visual_addition"
        subject = "mathematics"
    elif chart_data and not concept_id:
        concept_id = "stats_bar_chart"
        subject = "statistics"
        style = "professional_presentation"

    return ExtractedPrompt(
        raw_prompt=prompt,
        normalized=normalized,
        language=lang,
        tokens=tokens,
        words=words,
        subject=subject,
        concept_id=concept_id,
        style=style,
        environment=environment,
        entities=entities,
        numbers=numbers,
        equations=equations,
        units=units,
        actions=actions,
        relationships=relationships,
        chart_data=chart_data,
        unsupported_parts=unsupported,
        conditions=conditions,
        discourse=discourse,
        formulas=formulas,
        domains=discourse.domains,
        mixed_domains=discourse.mixed_domains,
    )
