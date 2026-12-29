"""System telemetry & dependency verification (zero AI)."""

from __future__ import annotations

import os
import platform
import shutil
from pathlib import Path
from typing import Any

try:
    import psutil  # type: ignore[import-untyped]
except Exception:  # pragma: no cover
    psutil = None


def collect_system_metrics(target_path: Path | None = None) -> dict[str, Any]:
    cand = (target_path or Path.cwd()).resolve()
    while not cand.exists() and cand.parent != cand:
        cand = cand.parent
    disk_target = str(cand)
    usage = shutil.disk_usage(disk_target)
    disk_total_gb = round(usage.total / (1024**3), 2)
    disk_free_gb = round(usage.free / (1024**3), 2)
    disk_used_pct = round(((usage.total - usage.free) / usage.total) * 100, 1) if usage.total else 0.0

    cpu_pct = 0.0
    ram_total_gb = 8.0
    ram_used_gb = 0.0
    ram_pct = 0.0

    if psutil is not None:
        cpu_pct = round(float(psutil.cpu_percent(interval=0.05)), 1)
        vm = psutil.virtual_memory()
        ram_total_gb = round(vm.total / (1024**3), 2)
        ram_used_gb = round(vm.used / (1024**3), 2)
        ram_pct = round(float(vm.percent), 1)

    low_memory_recommended = ram_total_gb <= 8.5 or ram_pct >= 80.0
    warnings: list[str] = []
    if ram_pct >= 85.0:
        warnings.append("High RAM usage detected — sequential low-memory rendering recommended.")
    if disk_free_gb < 2.0:
        warnings.append("Low disk space (< 2 GB free) — clean render cache before exporting.")

    return {
        "platform": platform.platform(),
        "cpuCount": os.cpu_count() or 1,
        "cpuPercent": cpu_pct,
        "ramTotalGb": ram_total_gb,
        "ramUsedGb": ram_used_gb,
        "ramPercent": ram_pct,
        "diskTotalGb": disk_total_gb,
        "diskFreeGb": disk_free_gb,
        "diskUsedPercent": disk_used_pct,
        "lowMemoryRecommended": low_memory_recommended,
        "psutilAvailable": psutil is not None,
        "warnings": warnings,
    }


def check_runtime_dependencies() -> dict[str, Any]:
    from engine.toolchain import probe_toolchain

    return probe_toolchain(run_latex_test=False)
