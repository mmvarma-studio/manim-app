"""Security helpers: constant-time API key verification and safe path/ID checks."""

from __future__ import annotations

import hmac
import re
from pathlib import Path

from fastapi import Header, HTTPException, status

from .config import get_config

SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


def verify_service_api_key(
    x_renderer_api_key: str | None = Header(default=None),
    x_manim_api_key: str | None = Header(default=None),
) -> None:
    expected = get_config().api_key
    if not expected:
        return
    provided = x_manim_api_key or x_renderer_api_key
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing service API key header.",
        )


def ensure_safe_id(value: str, label: str = "id") -> str:
    if not SAFE_ID_RE.match(value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {label} format.",
        )
    return value


def resolve_safe_child(base_dir: Path, filename: str) -> Path:
    base_resolved = base_dir.resolve()
    candidate = (base_resolved / filename).resolve()
    if not candidate.is_relative_to(base_resolved):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsafe storage path rejected.",
        )
    return candidate
