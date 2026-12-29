"""Lightweight deterministic code fingerprint for stale-renderer detection."""

from __future__ import annotations

import hashlib
from pathlib import Path

RENDERER_ROOT = Path(__file__).resolve().parents[2]
FINGERPRINT_DIRS = ("app", "engine")


def compute_code_fingerprint(root: Path | None = None) -> str:
    """Return a short SHA-256 hex digest covering all Python files in app/ and engine/."""
    base = (root or RENDERER_ROOT).resolve()
    files: list[tuple[str, Path]] = []
    for folder in FINGERPRINT_DIRS:
        target = base / folder
        if not target.is_dir():
            continue
        for py_file in target.rglob("*.py"):
            if "__pycache__" in py_file.parts:
                continue
            rel = py_file.relative_to(base).as_posix()
            files.append((rel, py_file))

    files.sort(key=lambda item: item[0].lower())
    digest = hashlib.sha256()
    for rel, path in files:
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()[:16]


CODE_FINGERPRINT = compute_code_fingerprint()


if __name__ == "__main__":
    print(CODE_FINGERPRINT)
