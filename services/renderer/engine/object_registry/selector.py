"""Automatic Visual Object Selection Engine (deterministic, explainable, continuity-aware)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from engine.nlp.extractor import ExtractedPrompt
from engine.nlp.knowledge_loader import KnowledgeBase, get_knowledge_base


@dataclass
class SelectedAsset:
    asset_id: str
    category: str
    label: str
    quantity: int
    color: str
    size: float
    svg_file: str | None
    manim_builder: str | None
    fallback_shape: str
    continuity_key: str
    source: str  # explicit | synonym | concept_default | fallback | manual
    score: int
    reasons: list[str] = field(default_factory=list)


def select_visual_objects(
    extracted: ExtractedPrompt,
    manual_overrides: dict[str, str] | None = None,
    kb: KnowledgeBase | None = None,
) -> list[SelectedAsset]:
    """Select meaningful visual objects based on prompt semantics & concept knowledge."""
    kb = kb or get_knowledge_base()
    overrides = manual_overrides or {}
    lang = extracted.language
    selected: dict[str, SelectedAsset] = {}

    def _register(asset_id: str, qty: int, color: str | None, source: str, score: int, reason: str) -> None:
        final_id = overrides.get(asset_id, asset_id)
        if final_id != asset_id:
            source = "manual"
            reason = f"manual override {asset_id} -> {final_id}"
        entry = kb.objects_by_id.get(final_id)
        if not entry:
            # Deterministic fallback illustration descriptor
            if final_id not in selected:
                selected[final_id] = SelectedAsset(
                    asset_id=final_id,
                    category="everyday",
                    label=final_id.replace("_", " ").title(),
                    quantity=max(1, min(qty, 24)),
                    color=color or "#3B82F6",
                    size=1.0,
                    svg_file=None,
                    manim_builder=None,
                    fallback_shape="icon_badge",
                    continuity_key=final_id,
                    source="fallback",
                    score=1,
                    reasons=[f"fallback vector illustration for '{final_id}'"],
                )
            return

        if final_id in selected:
            existing = selected[final_id]
            existing.quantity = max(existing.quantity, max(1, min(qty, 24)))
            existing.score += score
            if reason not in existing.reasons:
                existing.reasons.append(reason)
            return

        label = entry["labelTe"] if lang == "te" and entry.get("labelTe") else entry.get("labelEn", final_id)
        selected[final_id] = SelectedAsset(
            asset_id=final_id,
            category=entry.get("category", "everyday"),
            label=label,
            quantity=max(1, min(qty, 24)),
            color=color or entry.get("defaultColor", "#3B82F6"),
            size=float(entry.get("defaultSize", 1.0)),
            svg_file=entry.get("svgFile"),
            manim_builder=entry.get("manimBuilder"),
            fallback_shape=entry.get("fallbackShape", "circle"),
            continuity_key=final_id,
            source=source,
            score=score,
            reasons=[reason],
        )

    # 1. Explicit and synonym entities extracted from user text (highest priority)
    for ent in extracted.entities:
        _register(
            ent.asset_id,
            ent.quantity,
            ent.color,
            ent.source,
            ent.score,
            f"matched '{ent.raw_term}' ({ent.source})",
        )

    # 2. Concept defaults to guarantee visual completeness (e.g., Earth for gravity, atoms for H2O)
    if extracted.concept_id:
        concept = kb.concepts_by_id.get(extracted.concept_id)
        if concept:
            for default_id in concept.get("defaultObjects") or []:
                if default_id not in selected:
                    _register(
                        default_id,
                        1,
                        None,
                        "concept_default",
                        8,
                        f"required by concept '{extracted.concept_id}'",
                    )

    # 3. Handle arithmetic grouping quantity accurately (e.g. 2 + 2 apples -> 4 apples total)
    if extracted.concept_id == "math_visual_addition" and extracted.equations:
        eq = extracted.equations[0]
        if eq.get("kind") == "arithmetic" and eq.get("op") == "+":
            total = int(round(float(eq.get("result", 4))))
            # Find first fruit/countable entity or apple
            target_id = next(
                (k for k, v in selected.items() if v.category in ("fruits", "food", "everyday", "classroom")),
                "apple",
            )
            if target_id not in selected:
                _register(target_id, min(total, 20), None, "concept_default", 10, "default countable object")
            else:
                selected[target_id].quantity = max(selected[target_id].quantity, min(total, 20))

    # 4. Never fall back to text-only if nothing matched
    if not selected:
        _register("circle", 1, "#3B82F6", "fallback", 1, "generic geometric fallback")

    return sorted(selected.values(), key=lambda a: (-a.score, a.asset_id))


def auto_layout_positions(count: int, center: tuple[float, float] = (0.0, 0.0), spacing: float = 1.25, max_cols: int = 5) -> list[tuple[float, float, float]]:
    """Deterministic anti-overlap grid solver returning (x, y, 0.0) positions."""
    if count <= 0:
        return []
    cols = min(max_cols, count)
    rows = (count + cols - 1) // cols
    cx, cy = center
    out: list[tuple[float, float, float]] = []
    for i in range(count):
        r = i // cols
        c = i % cols
        row_len = cols if r < rows - 1 else (count - r * cols)
        x = cx + (c - (row_len - 1) / 2.0) * spacing
        y = cy + ((rows - 1) / 2.0 - r) * (spacing * 0.95)
        out.append((round(x, 3), round(y, 3), 0.0))
    return out
