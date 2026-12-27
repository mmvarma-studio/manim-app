"""Deterministic layout & collision manager keeping all objects inside camera bounds."""

from __future__ import annotations

import math
from dataclasses import dataclass

FRAME_W = 14.22
FRAME_H = 8.0

SAFE_X_MIN = -5.6
SAFE_X_MAX = 5.6
SAFE_Y_MIN = -2.0
SAFE_Y_MAX = 2.0


@dataclass(frozen=True)
class Box2D:
    cx: float
    cy: float
    w: float
    h: float


def boxes_overlap(a: Box2D, b: Box2D, margin: float = 0.05) -> bool:
    dx = abs(a.cx - b.cx)
    dy = abs(a.cy - b.cy)
    return dx < (a.w + b.w) / 2.0 + margin and dy < (a.h + b.h) / 2.0 + margin


def clamp_point(x: float, y: float, bbox: tuple[float, float] = (1.0, 1.0)) -> tuple[float, float]:
    half_w, half_h = bbox[0] / 2.0, bbox[1] / 2.0
    cx = max(SAFE_X_MIN + half_w, min(SAFE_X_MAX - half_w, x))
    cy = max(SAFE_Y_MIN + half_h, min(SAFE_Y_MAX - half_h, y))
    return (round(cx, 3), round(cy, 3))


class LayoutEngine:
    """Computes clean non-overlapping positions inside Manim's safe camera zone."""

    def place_row(
        self,
        count: int,
        *,
        center_y: float = 0.1,
        x_span: float = 9.2,
        bbox: tuple[float, float] = (1.0, 1.0),
    ) -> list[tuple[float, float]]:
        if count <= 0:
            return []
        if count == 1:
            return [clamp_point(0.0, center_y, bbox)]
        step = min(x_span / max(1, count - 1), bbox[0] + 0.85)
        start_x = -((count - 1) * step) / 2.0
        return [clamp_point(start_x + i * step, center_y, bbox) for i in range(count)]

    def place_grid(
        self,
        count: int,
        *,
        center: tuple[float, float] = (0.0, 0.15),
        max_cols: int = 4,
        cell_w: float = 1.25,
        cell_h: float = 1.15,
        bbox: tuple[float, float] = (0.85, 0.85),
    ) -> list[tuple[float, float]]:
        if count <= 0:
            return []
        cols = min(max_cols, count)
        rows = math.ceil(count / cols)
        total_w = (cols - 1) * cell_w
        total_h = (rows - 1) * cell_h
        positions: list[tuple[float, float]] = []
        for idx in range(count):
            r = idx // cols
            c = idx % cols
            x = center[0] - total_w / 2.0 + c * cell_w
            y = center[1] + total_h / 2.0 - r * cell_h
            positions.append(clamp_point(x, y, bbox))
        return positions

    def place_pair(
        self,
        *,
        offset_x: float = 3.0,
        center_y: float = 0.1,
        bbox: tuple[float, float] = (1.6, 1.4),
    ) -> list[tuple[float, float]]:
        return [
            clamp_point(-offset_x, center_y, bbox),
            clamp_point(offset_x, center_y, bbox),
        ]

    def place_orbit(
        self,
        count: int,
        *,
        radius: float = 2.6,
        center: tuple[float, float] = (0.0, 0.0),
    ) -> list[tuple[float, float]]:
        if count <= 0:
            return []
        return [
            clamp_point(
                center[0] + radius * math.cos(2 * math.pi * i / count),
                center[1] + (radius * 0.62) * math.sin(2 * math.pi * i / count),
                (0.7, 0.7),
            )
            for i in range(count)
        ]

    def validate_no_overlaps(self, items: list[Box2D], margin: float = 0.02) -> bool:
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                if boxes_overlap(items[i], items[j], margin=margin):
                    return False
        return True
