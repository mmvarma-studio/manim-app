"""Structured error taxonomy & actionable recovery instructions."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ClassifiedError:
    code: str
    retryable: bool
    message: str
    recovery: str


def classify_error(exc: Exception | str) -> ClassifiedError:
    text = str(exc)
    low = text.lower()

    if "cancel" in low:
        return ClassifiedError("CANCELLED", False, text, "Job was cancelled by user. Completed scene segments remain cached.")
    if "ffmpeg" in low and ("not found" in low or "no such file" in low):
        return ClassifiedError("DEPENDENCY_MISSING", False, text, "Install FFmpeg or re-run the Windows installer repair check.")
    if "latex" in low or "pdflatex" in low or "dvisvgm" in low:
        return ClassifiedError("LATEX_UNAVAILABLE", False, text, "Enable Unicode/Pango fallback or install the optional offline TinyTeX pack.")
    if "font" in low:
        return ClassifiedError("FONT_MISSING", False, text, "Switch to bundled Noto Sans / Noto Sans Telugu fallback font.")
    if "memory" in low or "oom" in low or "killed" in low:
        return ClassifiedError("OUT_OF_MEMORY", True, text, "Enable Low-Memory sequential mode and retry at 480p15 or 720p30.")
    if "timeout" in low or "timed out" in low:
        return ClassifiedError("TIMEOUT", True, text, "Retry with lower FPS/resolution or split into shorter scenes.")
    if "contradiction" in low or "invalid" in low and "dsl" in low:
        return ClassifiedError("INVALID_DSL", False, text, "Inspect the Validation tab to fix scene object counts or references.")
    if "ast security" in low or "forbidden" in low:
        return ClassifiedError("PLUGIN_BLOCKED", False, text, "Remove forbidden AI/network/subprocess imports before approving.")
    if "permission" in low or "io error" in low or "temporar" in low:
        return ClassifiedError("TRANSIENT_IO", True, text, "Check disk space and retry; successfully rendered scenes are preserved.")
    return ClassifiedError("INTERNAL", False, text, "Inspect full diagnostics log and retry individual failed scenes.")
