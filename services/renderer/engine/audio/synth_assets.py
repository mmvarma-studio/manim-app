"""Deterministic procedural WAV SFX & ambient music synthesizer (zero AI, CC0/self-generated)."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 44100


def _write_wav(path: Path, samples: list[float], sample_rate: int = SAMPLE_RATE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            clamped = max(-0.98, min(0.98, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))
    return path


def _synth_pop(dur: float = 0.14) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 320 + 520 * (1 - t / dur)
        env = math.sin(math.pi * min(1.0, t / dur)) * math.exp(-t * 14)
        out.append(0.55 * env * math.sin(2 * math.pi * freq * t))
    return out


def _synth_click(dur: float = 0.05) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    return [0.4 * math.exp(-i / (SAMPLE_RATE * 0.008)) * math.sin(2 * math.pi * 1200 * i / SAMPLE_RATE) for i in range(n)]


def _synth_count_tick(dur: float = 0.12) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    return [0.45 * math.exp(-i / (SAMPLE_RATE * 0.03)) * math.sin(2 * math.pi * 880 * i / SAMPLE_RATE) for i in range(n)]


def _synth_whoosh(dur: float = 0.38) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.sin(math.pi * (t / dur)) ** 2
        # Deterministic pseudo-noise via irrational frequency superposition
        val = (math.sin(t * 970) + math.sin(t * 1493) + math.sin(t * 2131) + math.sin(t * 3191)) * 0.25
        out.append(0.28 * env * val)
    return out


def _synth_chime(dur: float = 0.65) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 4.2)
        out.append(0.35 * env * (math.sin(2 * math.pi * 523.25 * t) + 0.5 * math.sin(2 * math.pi * 1046.5 * t)))
    return out


def _synth_success_chord(dur: float = 1.1) -> list[float]:
    freqs = (261.63, 329.63, 392.00, 523.25)
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = min(1.0, t / 0.04) * math.exp(-t * 2.2)
        val = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
        out.append(0.42 * env * val)
    return out


def _synth_collision_thud(dur: float = 0.28) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 135 * math.exp(-t * 8) + 45
        env = math.exp(-t * 12)
        out.append(0.7 * env * math.sin(2 * math.pi * freq * t))
    return out


def _synth_water_pour(dur: float = 0.9) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.sin(math.pi * t / dur)
        mod = 0.6 + 0.4 * math.sin(2 * math.pi * 9 * t)
        droplets = 0.35 * math.sin(2 * math.pi * (620 + 180 * math.sin(t * 23)) * t)
        shimmer = 0.15 * (math.sin(t * 2600) + math.sin(t * 3700))
        out.append(0.32 * env * mod * (droplets + shimmer))
    return out


def _synth_ambient_loop(freqs: tuple[float, ...], dur: float = 8.0) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = 1.0
        if t < 0.8:
            env = t / 0.8
        elif t > dur - 0.8:
            env = (dur - t) / 0.8
        lfo = 0.78 + 0.22 * math.sin(2 * math.pi * 0.25 * t)
        val = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
        out.append(0.14 * env * lfo * val)
    return out


BUNDLED_AUDIO_SPECS: dict[str, tuple[str, str]] = {
    "pop": ("sfx", "Soft pop cue for object appearance"),
    "click": ("sfx", "Crisp UI or tick cue"),
    "count_tick": ("sfx", "Counting badge tick sound"),
    "whoosh": ("sfx", "Smooth transition or movement whoosh"),
    "chime": ("sfx", "Bell chime for highlight / reveal"),
    "success_chord": ("sfx", "Warm C-major chord for conclusions"),
    "collision_thud": ("sfx", "Low impact thud for physics collisions"),
    "water_pour": ("sfx", "Gentle water drop stream sound"),
    "ambient_study": ("bgm", "Calm educational ambient pad loop (8s)"),
    "gentle_story": ("bgm", "Warm storytelling pad loop (8s)"),
}


def ensure_bundled_audio(audio_dir: Path) -> dict[str, Path]:
    """Deterministically generate bundled WAV files if not already present."""
    audio_dir.mkdir(parents=True, exist_ok=True)
    generators = {
        "pop": _synth_pop,
        "click": _synth_click,
        "count_tick": _synth_count_tick,
        "whoosh": _synth_whoosh,
        "chime": _synth_chime,
        "success_chord": _synth_success_chord,
        "collision_thud": _synth_collision_thud,
        "water_pour": _synth_water_pour,
        "ambient_study": lambda: _synth_ambient_loop((220.0, 261.63, 329.63), 8.0),
        "gentle_story": lambda: _synth_ambient_loop((196.0, 246.94, 293.66, 392.0), 8.0),
    }
    out: dict[str, Path] = {}
    for asset_id, gen in generators.items():
        path = audio_dir / f"{asset_id}.wav"
        if not path.is_file():
            _write_wav(path, gen())
        out[asset_id] = path
    return out
