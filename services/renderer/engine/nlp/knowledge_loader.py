"""Loads the shared versioned offline knowledge library from packages/knowledge-library/data."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any


def _find_knowledge_dir() -> Path:
    here = Path(__file__).resolve()
    candidates = [
        here.parents[4] / "packages" / "knowledge-library" / "data",
        here.parents[3] / "knowledge-library" / "data",
        here.parents[2] / "knowledge-library" / "data",
    ]
    for path in candidates:
        if (path / "manifest.json").is_file():
            return path
    return candidates[0]


@dataclass
class KnowledgeBase:
    root: Path
    manifest: dict[str, Any]
    dict_en: dict[str, Any]
    dict_te: dict[str, Any]
    synonyms_en: dict[str, str]
    synonyms_te: dict[str, str]
    concepts: list[dict[str, Any]]
    objects: list[dict[str, Any]]
    environments: list[dict[str, Any]]
    rules: dict[str, Any]
    templates: list[dict[str, Any]]
    actions: list[dict[str, Any]]
    objects_by_id: dict[str, dict[str, Any]] = field(default_factory=dict)
    environments_by_id: dict[str, dict[str, Any]] = field(default_factory=dict)
    concepts_by_id: dict[str, dict[str, Any]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.objects_by_id = {o["id"]: o for o in self.objects}
        self.environments_by_id = {e["id"]: e for e in self.environments}
        self.concepts_by_id = {c["id"]: c for c in self.concepts}

    def merge_plugin_pack(self, pack: dict[str, Any]) -> None:
        """Deterministically merge an approved declarative plugin pack (read-only data)."""
        for key, val in (pack.get("synonymsEn") or {}).items():
            self.synonyms_en[str(key).lower()] = str(val)
        for key, val in (pack.get("synonymsTe") or {}).items():
            self.synonyms_te[str(key).lower()] = str(val)
        for obj in pack.get("objects") or []:
            if isinstance(obj, dict) and obj.get("id"):
                self.objects.append(obj)
                self.objects_by_id[obj["id"]] = obj
        for env in pack.get("environments") or []:
            if isinstance(env, dict) and env.get("id"):
                self.environments.append(env)
                self.environments_by_id[env["id"]] = env
        for concept in pack.get("concepts") or []:
            if isinstance(concept, dict) and concept.get("id"):
                self.concepts.append(concept)
                self.concepts_by_id[concept["id"]] = concept

    def dictionary(self, lang: str) -> dict[str, Any]:
        return self.dict_te if lang == "te" else self.dict_en

    def resolve_synonym(self, term: str, lang: str = "en") -> str:
        key = term.strip().lower()
        if lang == "te":
            return self.synonyms_te.get(key) or self.synonyms_en.get(key) or key
        return self.synonyms_en.get(key) or self.synonyms_te.get(key) or key

    @property
    def version(self) -> str:
        return str(self.manifest.get("contentVersion", "1.0.0"))


def _read_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def get_knowledge_base() -> KnowledgeBase:
    root = _find_knowledge_dir()
    return KnowledgeBase(
        root=root,
        manifest=_read_json(root / "manifest.json", {"contentVersion": "1.0.0"}),
        dict_en=_read_json(root / "dictionaries" / "en.json", {}),
        dict_te=_read_json(root / "dictionaries" / "te.json", {}),
        synonyms_en=_read_json(root / "synonyms" / "en.json", {}),
        synonyms_te=_read_json(root / "synonyms" / "te.json", {}),
        concepts=_read_json(root / "subjects" / "concepts.json", []),
        objects=_read_json(root / "objects" / "catalog.json", []),
        environments=_read_json(root / "environments" / "catalog.json", []),
        rules=_read_json(root / "rules" / "science_math.json", {}),
        templates=_read_json(root / "templates" / "scenes.json", []),
        actions=_read_json(root / "actions" / "definitions.json", []),
    )
