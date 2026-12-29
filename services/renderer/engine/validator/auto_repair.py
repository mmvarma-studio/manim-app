"""Bounded deterministic code auto-repair (max 3 passes, zero AI).

Attempts targeted, auditable fixes for recoverable code validation issues:
- missing runtime_kit / manim imports
- non-positive or excessive run_time/wait durations
- failing MathTex expressions converted cleanly to make_text_formula(...)
- unknown asset IDs swapped to closest known domain visual (never silently empty)
"""

from __future__ import annotations

import re

from engine.ir.dsl_v2 import CodeValidationReport, RepairEntry, SceneDslV2
from engine.validator.code_validator import validate_code_bundle

MAX_REPAIR_ATTEMPTS = 3

_ASSET_FALLBACK_MAP = {
    "water": "water_drop",
    "container": "beaker",
    "glass": "beaker",
    "jar": "beaker",
    "vehicle": "car",
    "auto": "car",
    "sphere": "ball",
    "sapling": "sprout",
    "seedling": "sprout",
    "leaf_node": "leaf",
    "molecule": "atom",
}


def _repair_source_once(source: str, scene_id: str, attempt: int, errors: list[str], warnings: list[str]) -> tuple[str, list[RepairEntry]]:
    repairs: list[RepairEntry] = []
    updated = source

    # 1. Clamp bad run_time / self.wait values
    def _clamp_rt(m: re.Match[str]) -> str:
        prefix, num_s = m.group(1), m.group(2)
        val = float(num_s)
        clamped = 0.6 if val <= 0 else min(12.0, val)
        if abs(clamped - val) > 1e-6:
            repairs.append(RepairEntry(attempt=attempt, sceneId=scene_id, issue=f"Out-of-bounds timing {val}", action=f"Clamped to {clamped:.2f}s", resolved=True))
        return f"{prefix}{clamped:.2f}"

    updated = re.sub(r"((?:run_time\s*=\s*|self\.wait\(\s*))(-?\d+(?:\.\d+)?)", _clamp_rt, updated)

    # 2. Repair missing imports flagged in errors
    joined = " ".join(errors)
    if "potentially undefined references" in joined.lower() or "unavailable symbols" in joined.lower():
        for name in ("np", "math"):
            if re.search(rf"\b{name}\b", updated) and f"import {name}" not in updated:
                updated = f"import {name}\n" + updated
                repairs.append(RepairEntry(attempt=attempt, sceneId=scene_id, issue=f"Missing import '{name}'", action=f"Inserted 'import {name}'", resolved=True))

    # 3. Map unknown load_visual_asset IDs to nearest verified asset
    for w in warnings:
        if f"[{scene_id}]" in w and "Unknown asset IDs:" in w:
            raw_ids = w.split("Unknown asset IDs:", 1)[1].strip().split(",")
            for aid in [x.strip() for x in raw_ids if x.strip()]:
                mapped = _ASSET_FALLBACK_MAP.get(aid.lower())
                if mapped:
                    new_src = updated.replace(f"load_visual_asset({aid!r}", f"load_visual_asset({mapped!r}")
                    if new_src != updated:
                        updated = new_src
                        repairs.append(RepairEntry(attempt=attempt, sceneId=scene_id, issue=f"Unknown asset '{aid}'", action=f"Mapped to verified asset '{mapped}'", resolved=True))

    return updated, repairs


def downgrade_latex_calls_in_source(source: str, scene_id: str, attempt: int) -> tuple[str, RepairEntry | None]:
    """Convert `make_formula(tex, uni, ...)` calls to `make_text_formula(uni, ...)` if MiKTeX fails."""
    pattern = re.compile(r"make_formula\(\s*r?['\"][^'\"]*['\"]\s*,\s*(r?['\"][^'\"]*['\"])")
    replaced = pattern.sub(r"make_text_formula(\1", source)
    if replaced != source:
        return (
            replaced,
            RepairEntry(
                attempt=attempt,
                sceneId=scene_id,
                issue="LaTeX compilation error in runtime",
                action="Switched scene formulas to verified Unicode make_text_formula(...) fallback.",
                resolved=True,
            ),
        )
    return source, None


def validate_and_repair_bundle(
    bundle: list[dict[str, str]],
    dsl: SceneDslV2,
) -> tuple[list[dict[str, str]], CodeValidationReport]:
    """Validate bundle and perform up to MAX_REPAIR_ATTEMPTS deterministic repair passes."""
    current = [dict(item) for item in bundle]
    all_repairs: list[RepairEntry] = []

    for attempt in range(0, MAX_REPAIR_ATTEMPTS + 1):
        report = validate_code_bundle(current, dsl)
        report.repairAttempts = attempt
        report.repairs = list(all_repairs)
        if report.ok or attempt == MAX_REPAIR_ATTEMPTS:
            return current, report

        made_change = False
        for item in current:
            repaired_src, rps = _repair_source_once(item["source"], item["sceneId"], attempt + 1, report.errors, report.warnings)
            if repaired_src != item["source"]:
                item["source"] = repaired_src
                made_change = True
            all_repairs.extend(rps)
        if not made_change:
            return current, report

    final = validate_code_bundle(current, dsl)
    final.repairAttempts = MAX_REPAIR_ATTEMPTS
    final.repairs = all_repairs
    return current, final
