"""Video storage adapter (local disk in dev, extensible for Cloudflare R2 in prod)."""

from __future__ import annotations

from pathlib import Path

from .scene_ir import SAFE_ID_RE

RENDERER_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_VIDEO_DIR = RENDERER_ROOT / "storage" / "videos"


class StorageError(RuntimeError):
    """Raised on invalid or unsafe storage operations."""


class LocalVideoStorage:
    """Safe local filesystem video storage with strict path-traversal protection."""

    def __init__(self, base_dir: Path = DEFAULT_VIDEO_DIR) -> None:
        self.base_dir = base_dir.resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, job_id: str) -> Path:
        if not SAFE_ID_RE.match(job_id):
            raise StorageError(f"Invalid job ID for storage path: {job_id!r}")
        candidate = (self.base_dir / f"{job_id}.mp4").resolve()
        if not candidate.is_relative_to(self.base_dir):
            raise StorageError("Path traversal attempt rejected.")
        return candidate

    def target_path(self, job_id: str) -> Path:
        return self._safe_path(job_id)

    def exists(self, job_id: str) -> bool:
        path = self._safe_path(job_id)
        return path.exists() and path.is_file() and path.stat().st_size > 0

    def get_path(self, job_id: str) -> Path | None:
        path = self._safe_path(job_id)
        if path.exists() and path.is_file():
            return path
        return None

    def delete(self, job_id: str) -> bool:
        path = self._safe_path(job_id)
        if path.exists():
            path.unlink(missing_ok=True)
            return True
        return False
