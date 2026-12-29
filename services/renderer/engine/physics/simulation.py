"""Deterministic fixed-timestep 1D/2D physics engine (zero AI)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Fidelity = Literal["exact_physics", "simplified_physics", "illustrative"]


@dataclass
class TrackSample:
    t: float
    x: float
    y: float
    vx: float
    vy: float
    ax: float
    ay: float


def simulate_free_fall(
    y0: float = 2.4,
    ground_y: float = -1.6,
    g: float = 9.80665,
    duration_sec: float = 2.0,
    dt: float = 1.0 / 120.0,
    restitution: float = 0.45,
) -> tuple[list[TrackSample], Fidelity]:
    """Simulate uniform-gravity free fall with deterministic bounce restitution."""
    samples: list[TrackSample] = []
    y = y0
    vy = 0.0
    t = 0.0
    steps = max(1, int(duration_sec / dt))
    for i in range(steps + 1):
        if i % 4 == 0:
            samples.append(TrackSample(round(t, 4), 0.0, round(y, 4), 0.0, round(vy, 4), 0.0, -round(g, 4)))
        vy -= g * dt
        y += vy * dt
        if y <= ground_y:
            y = ground_y
            vy = -vy * restitution
            if abs(vy) < 0.25:
                vy = 0.0
        t += dt
    return samples, "simplified_physics"


def simulate_kinematics_1d(
    x0: float = -4.0,
    v0: float = 1.4,
    accel: float = 1.2,
    friction_coeff: float = 0.0,
    g: float = 9.80665,
    duration_sec: float = 3.0,
    dt: float = 1.0 / 120.0,
) -> tuple[list[TrackSample], Fidelity]:
    """Simulate 1D kinematics with optional kinetic friction opposing motion."""
    samples: list[TrackSample] = []
    x, vx, t = x0, v0, 0.0
    steps = max(1, int(duration_sec / dt))
    for i in range(steps + 1):
        fric = (-friction_coeff * g * (1.0 if vx > 0 else (-1.0 if vx < 0 else 0.0))) if friction_coeff > 0 else 0.0
        ax = accel + fric
        if i % 4 == 0:
            samples.append(TrackSample(round(t, 4), round(x, 4), 0.0, round(vx, 4), 0.0, round(ax, 4), 0.0))
        vx += ax * dt
        x += vx * dt
        t += dt
    return samples, "exact_physics" if friction_coeff == 0 else "simplified_physics"


def resolve_collision_1d(
    m1: float,
    v1: float,
    m2: float,
    v2: float,
    restitution: float = 1.0,
) -> dict[str, float]:
    """Exact 1D conservation of linear momentum with restitution coefficient e in [0, 1]."""
    e = max(0.0, min(1.0, restitution))
    v1_after = (m1 * v1 + m2 * v2 - m2 * e * (v1 - v2)) / (m1 + m2)
    v2_after = (m1 * v1 + m2 * v2 + m1 * e * (v1 - v2)) / (m1 + m2)
    p_before = m1 * v1 + m2 * v2
    p_after = m1 * v1_after + m2 * v2_after
    ke_before = 0.5 * m1 * v1 * v1 + 0.5 * m2 * v2 * v2
    ke_after = 0.5 * m1 * v1_after * v1_after + 0.5 * m2 * v2_after * v2_after
    return {
        "v1After": round(v1_after, 6),
        "v2After": round(v2_after, 6),
        "pBefore": round(p_before, 6),
        "pAfter": round(p_after, 6),
        "keBefore": round(ke_before, 6),
        "keAfter": round(ke_after, 6),
        "restitution": e,
    }
