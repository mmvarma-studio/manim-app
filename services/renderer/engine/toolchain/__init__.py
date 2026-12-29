"""Scientific and rendering toolchain detection and selection layer (zero AI)."""

from .selector import TOOL_PROFILES, select_tools_for_prompt
from .toolchain import ToolchainReport, probe_toolchain

__all__ = [
    "TOOL_PROFILES",
    "ToolchainReport",
    "probe_toolchain",
    "select_tools_for_prompt",
]
