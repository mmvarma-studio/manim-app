"""Deterministic offline audio synthesis & FFmpeg mixing helpers."""

from .synth_assets import BUNDLED_AUDIO_SPECS, ensure_bundled_audio

__all__ = ["BUNDLED_AUDIO_SPECS", "ensure_bundled_audio"]
