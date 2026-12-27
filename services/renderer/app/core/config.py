"""Centralized configuration for the Manim rendering service."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

RENDERER_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class ServiceConfig:
    service_name: str = "manim-studio-renderer"
    version: str = "0.2.0"
    api_key: str = os.environ.get("MANIM_SERVICE_API_KEY") or os.environ.get(
        "RENDERER_API_KEY", ""
    )
    cors_origins: tuple[str, ...] = tuple(
        o.strip()
        for o in os.environ.get(
            "RENDERER_CORS_ORIGINS", "http://localhost:3001,http://127.0.0.1:3001"
        ).split(",")
        if o.strip()
    )
    max_concurrent_renders: int = max(
        1, int(os.environ.get("MAX_CONCURRENT_RENDERS", "2"))
    )
    render_timeout_sec: int = max(15, int(os.environ.get("RENDER_TIMEOUT_SEC", "120")))
    generated_dir: Path = RENDERER_ROOT / "generated"
    legacy_video_dir: Path = RENDERER_ROOT / "storage" / "videos"
    jobs_store_path: Path = RENDERER_ROOT / "storage" / "api_jobs.json"
    assets_dir: Path = RENDERER_ROOT / "assets"


def get_config() -> ServiceConfig:
    return ServiceConfig(
        api_key=(
            os.environ.get("MANIM_SERVICE_API_KEY")
            or os.environ.get("RENDERER_API_KEY", "")
        ).strip()
    )
