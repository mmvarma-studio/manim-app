"""Trusted static template compiler for validated SceneIR.

Never interpolates untrusted user strings or code into generated Python source.
Instead, writes a fixed runner script that validates and interprets scene_ir.json
through app.factory.
"""

from __future__ import annotations

from pathlib import Path

from .scene_ir import SceneIR

TRUSTED_SCENE_TEMPLATE = '''"""Auto-generated trusted Manim scene wrapper. Do not execute untrusted code."""
from pathlib import Path
import json
import sys

# Ensure services/renderer package root is importable
RENDERER_ROOT = Path(__file__).resolve().parents[2]
if str(RENDERER_ROOT) not in sys.path:
    sys.path.insert(0, str(RENDERER_ROOT))

from manim import Scene
from app.scene_ir import SceneIR
from app.factory import play_scene_ir


class GeneratedScene(Scene):
    def construct(self) -> None:
        ir_path = Path(__file__).with_name("scene_ir.json")
        data = json.loads(ir_path.read_text(encoding="utf-8"))
        scene_ir = SceneIR.model_validate(data)
        play_scene_ir(self, scene_ir)
'''


def compile_scene_workspace(scene_ir: SceneIR, work_dir: Path) -> tuple[Path, Path]:
    """Validate SceneIR and emit static trusted scene script + scene_ir.json."""
    validated = SceneIR.model_validate(scene_ir.model_dump())
    work_dir.mkdir(parents=True, exist_ok=True)

    ir_path = work_dir / "scene_ir.json"
    ir_path.write_text(validated.model_dump_json(indent=2) + "\n", encoding="utf-8")

    scene_path = work_dir / "generated_scene.py"
    scene_path.write_text(TRUSTED_SCENE_TEMPLATE, encoding="utf-8")

    return scene_path, ir_path
