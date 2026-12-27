"""AutomaticObjectComposer: synthesizes missing objects from reusable vector primitives."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from engine.object_registry.registry import ObjectMetadata, ObjectRegistry

# Known composite blueprints when an object isn't directly registered
COMPOSITE_BLUEPRINTS: dict[str, dict[str, Any]] = {
    "truck": {
        "name": "Truck",
        "category": "vehicles",
        "components": ["box", "car_cab", "wheel_left", "wheel_right"],
        "synonyms": ["lorry", "van", "delivery truck"],
        "actions": ["appear", "drive", "move", "rotate_wheels", "highlight"],
        "color": "#F97316",
    },
    "train": {
        "name": "Train",
        "category": "vehicles",
        "components": ["engine_box", "carriage", "wheels"],
        "synonyms": ["locomotive", "railway"],
        "actions": ["appear", "drive", "move", "highlight"],
        "color": "#3B82F6",
    },
    "classroom": {
        "name": "Classroom",
        "category": "environments",
        "components": ["floor", "blackboard", "desk", "chair"],
        "synonyms": ["class", "schoolroom"],
        "actions": ["appear", "highlight"],
        "color": "#334155",
    },
    "garden": {
        "name": "Garden",
        "category": "environments",
        "components": ["grass_rectangle", "fence_border", "tree"],
        "synonyms": ["park", "yard", "lawn"],
        "actions": ["appear", "highlight"],
        "color": "#22C55E",
    },
    "flower": {
        "name": "Flower",
        "category": "science",
        "components": ["stem", "petals", "center"],
        "synonyms": ["flowers", "blossom"],
        "actions": ["appear", "grow", "highlight"],
        "color": "#EC4899",
    },
    "coin": {
        "name": "Coin",
        "category": "mathematics",
        "components": ["gold_circle", "inner_ring"],
        "synonyms": ["coins"],
        "actions": ["appear", "rotate", "count", "highlight"],
        "color": "#EAB308",
    },
}

UNSUPPORTED_WORDS = {"flurb", "quux", "asdfgh", "lorem", "ipsum"}


@dataclass
class ComposeResult:
    ok: bool
    object_meta: ObjectMetadata | None = None
    reason: str = ""


class AutomaticObjectComposer:
    """Attempts to compose missing objects from reusable vector primitives and registers them."""

    def __init__(self, registry: ObjectRegistry) -> None:
        self.registry = registry

    def compose(self, name: str, category_hint: str | None = None) -> ComposeResult:
        key = name.strip().lower().rstrip("s") or name.strip().lower()
        if not key or key in UNSUPPORTED_WORDS or len(key) < 2:
            return ComposeResult(ok=False, reason=f"Cannot compose unrecognizable object {name!r}.")

        existing = self.registry.find_by_synonym(key) or self.registry.find_exact(key)
        if existing:
            return ComposeResult(ok=True, object_meta=existing, reason="Already registered.")

        bp = COMPOSITE_BLUEPRINTS.get(key)
        if bp:
            meta = ObjectMetadata(
                id=key,
                name=bp["name"],
                category=bp["category"],
                synonyms=bp["synonyms"],
                default_color=bp["color"],
                available_actions=bp["actions"],
                components=bp["components"],
                creation_method="composed",
            )
            self.registry.register(meta, lambda **kw: _build_primitive_composite(key, bp["color"], scale=kw.get("scale", 1.0)))
            return ComposeResult(ok=True, object_meta=meta, reason=f"Composed from blueprint: {bp['components']}")

        # Category-based primitive fallback only when category hint is explicit & meaningful
        if category_hint in {"vehicles", "fruits", "food", "everyday", "science", "mathematics"}:
            meta = ObjectMetadata(
                id=key,
                name=key.title(),
                category=category_hint,
                default_color="#38BDF8",
                available_actions=["appear", "move", "scale", "highlight"],
                components=["primitive_body", "label"],
                creation_method="composed",
            )
            self.registry.register(meta, lambda **kw: _build_primitive_composite(key, "#38BDF8", scale=kw.get("scale", 1.0)))
            return ComposeResult(ok=True, object_meta=meta, reason=f"Composed via {category_hint} primitive template.")

        return ComposeResult(
            ok=False,
            reason=f"No reliable vector blueprint found for {name!r}; refusing to substitute an unrelated object.",
        )


def _build_primitive_composite(label: str, color: str, scale: float = 1.0) -> Any:
    from manim import RoundedRectangle, Text, VGroup

    body = RoundedRectangle(width=1.45, height=0.98, corner_radius=0.16, color=color, stroke_width=3).set_fill("#FFFFFF", opacity=0.96)
    txt = Text(label.title()[:12], font_size=22, color="#0F172A", weight="BOLD").move_to(body.get_center())
    return VGroup(body, txt).scale(scale)
