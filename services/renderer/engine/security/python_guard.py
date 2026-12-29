"""Security guard for imported Python scripts & local desktop plugins."""

from __future__ import annotations

import ast
import hashlib
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

FORBIDDEN_MODULES = {
    "openai",
    "anthropic",
    "google.generativeai",
    "langchain",
    "llamaindex",
    "transformers",
    "torch",
    "tensorflow",
    "keras",
    "onnxruntime",
    "spacy",
    "ollama",
    "litellm",
    "elevenlabs",
    "whisper",
    "requests",
    "urllib",
    "http",
    "socket",
    "subprocess",
    "ctypes",
    "multiprocessing",
    "pty",
    "webbrowser",
    "shutil",
}

FORBIDDEN_CALLS = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "system",
    "popen",
    "remove",
    "unlink",
    "rmdir",
    "rmtree",
}


@dataclass
class PythonInspectionResult:
    safe: bool
    sha256: str
    violations: list[str] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)


def sha256_text(source: str) -> str:
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def inspect_python_source(source: str) -> PythonInspectionResult:
    """Parse Python via AST and block forbidden AI, network, and OS execution APIs."""
    digest = sha256_text(source)
    violations: list[str] = []
    imports: list[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return PythonInspectionResult(safe=False, sha256=digest, violations=[f"SyntaxError: {exc}"])

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mod = alias.name.split(".")[0]
                imports.append(alias.name)
                if alias.name in FORBIDDEN_MODULES or mod in FORBIDDEN_MODULES:
                    violations.append(f"Forbidden import '{alias.name}' (line {node.lineno})")
        elif isinstance(node, ast.ImportFrom):
            mod_full = node.module or ""
            mod_top = mod_full.split(".")[0]
            imports.append(mod_full)
            if mod_full in FORBIDDEN_MODULES or mod_top in FORBIDDEN_MODULES:
                violations.append(f"Forbidden import-from '{mod_full}' (line {node.lineno})")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                violations.append(f"Forbidden call '{node.func.id}()' (line {node.lineno})")
            elif isinstance(node.func, ast.Attribute) and node.func.attr in FORBIDDEN_CALLS:
                violations.append(f"Forbidden method call '.{node.func.attr}()' (line {node.lineno})")

    return PythonInspectionResult(safe=len(violations) == 0, sha256=digest, violations=violations, imports=sorted(set(imports)))


def is_custom_python_allowed() -> bool:
    """Hard-disable custom Python execution on hosted shared cloud workers."""
    return os.environ.get("ALLOW_CUSTOM_PYTHON", "false").strip().lower() in ("1", "true", "yes")


def execute_approved_python_local(
    source: str,
    *,
    approved_sha256: str,
    timeout_sec: int = 30,
) -> dict[str, object]:
    """Run user-approved, AST-verified Python strictly in an isolated local subprocess."""
    if not is_custom_python_allowed():
        return {"ok": False, "error": "Custom Python execution is disabled in this environment (local desktop only)."}

    report = inspect_python_source(source)
    if not report.safe:
        return {"ok": False, "error": "AST security scan blocked script.", "violations": report.violations, "sha256": report.sha256}
    if report.sha256 != approved_sha256:
        return {"ok": False, "error": "SHA-256 mismatch: script modified after approval.", "sha256": report.sha256}

    with tempfile.TemporaryDirectory(prefix="manim_sandbox_") as tmpdir:
        script_path = Path(tmpdir) / "user_scene.py"
        script_path.write_text(source, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(script_path)],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                check=False,
            )
            return {
                "ok": proc.returncode == 0,
                "returncode": proc.returncode,
                "stdout": proc.stdout[-4000:],
                "stderr": proc.stderr[-4000:],
                "sha256": report.sha256,
            }
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"Execution exceeded timeout of {timeout_sec}s.", "sha256": report.sha256}
