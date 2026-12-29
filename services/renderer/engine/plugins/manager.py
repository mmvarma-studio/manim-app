"""Deterministic plugin validation & registry enforcing the strict no-AI policy."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from engine.security.python_guard import inspect_python_source

_FORBIDDEN_PLUGIN_TERMS = (
    "openai", "anthropic", "gemini", "llm", "gpt-", "claude", "elevenlabs",
    "langchain", "transformers", "pytorch", "tensorflow", "onnxruntime", "spacy", "ollama",
)
_ALLOWED_PERMISSIONS = {"knowledge:read", "assets:register", "templates:register", "themes:register", "locales:register", "python:local_only"}
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass
class PluginValidationResult:
    valid: bool
    sha256: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    requires_python_approval: bool = False


def validate_plugin_manifest(manifest: dict[str, Any], python_source: str | None = None) -> PluginValidationResult:
    raw = json.dumps(manifest, sort_keys=True)
    digest = hashlib.sha256((raw + (python_source or "")).encode("utf-8")).hexdigest()
    errors: list[str] = []
    warnings: list[str] = []

    for req in ("id", "name", "version", "type", "policy"):
        if not manifest.get(req):
            errors.append(f"Missing required field '{req}'.")

    if manifest.get("policy") != "strict_no_ai":
        errors.append("Plugin must explicitly declare policy='strict_no_ai'.")

    ver = str(manifest.get("version", ""))
    if ver and not _SEMVER_RE.match(ver):
        errors.append(f"Invalid semver version '{ver}' (expected X.Y.Z).")

    perms = manifest.get("permissions") or []
    for p in perms:
        if p not in _ALLOWED_PERMISSIONS:
            errors.append(f"Unknown or forbidden permission '{p}'.")

    lower_blob = raw.lower()
    for term in _FORBIDDEN_PLUGIN_TERMS:
        if term in lower_blob:
            errors.append(f"No-AI policy violation: manifest references forbidden term '{term}'.")

    requires_approval = False
    if python_source:
        requires_approval = True
        if "python:local_only" not in perms:
            errors.append("Python plugin must declare permission 'python:local_only'.")
        insp = inspect_python_source(python_source)
        if not insp.safe:
            errors.extend(insp.violations)
        warnings.append("Python scripts require explicit user approval and run ONLY in local desktop mode.")

    return PluginValidationResult(
        valid=len(errors) == 0,
        sha256=digest,
        errors=errors,
        warnings=warnings,
        requires_python_approval=requires_approval,
    )


def list_installed_plugins(plugins_dir: Path) -> list[dict[str, Any]]:
    if not plugins_dir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for mf in sorted(plugins_dir.glob("*/manifest.json")):
        try:
            data = json.loads(mf.read_text(encoding="utf-8"))
            out.append(data)
        except Exception as exc:
            out.append({"id": mf.parent.name, "error": str(exc), "enabled": False})
    return out
