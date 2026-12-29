"""Telemetry, dependency diagnostics & error classification."""

from .error_classifier import ClassifiedError, classify_error
from .system_metrics import check_runtime_dependencies, collect_system_metrics

__all__ = ["ClassifiedError", "check_runtime_dependencies", "classify_error", "collect_system_metrics"]
