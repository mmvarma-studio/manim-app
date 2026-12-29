"""NumPy, SciPy, Pymunk, Matplotlib, and NetworkX simulation/data bridges (zero AI).

Precomputes deterministic, seek-safe arrays at animation framerate so generated
Manim Python code stays crisp, fast, reproducible, and physically accurate.
"""

from __future__ import annotations

import math
import os
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

if "MPLCONFIGDIR" not in os.environ:
    _mpl_tmp = Path(tempfile.gettempdir()) / "manim_mpl_cache"
    _mpl_tmp.mkdir(parents=True, exist_ok=True)
    os.environ["MPLCONFIGDIR"] = str(_mpl_tmp)


def simulate_free_fall_track(
    *,
    y0: float = 2.0,
    ground_y: float = -0.35,
    g: float = 9.80665,
    visual_scale: float = 0.25,
    steps: int = 60,
) -> list[dict[str, float]]:
    """Use Pymunk (falling back to analytic kinematics) for falling motion toward Earth."""
    try:
        import pymunk

        space = pymunk.Space()
        space.gravity = (0.0, -g * visual_scale)
        body = pymunk.Body(1.0, 1.0)
        body.position = (0.0, y0)
        shape = pymunk.Circle(body, 0.25)
        space.add(body, shape)
        dt = 1.0 / 30.0
        track: list[dict[str, float]] = []
        for i in range(steps):
            t = i * dt
            y = max(ground_y, float(body.position.y))
            vy = float(body.velocity.y)
            track.append({"t": round(t, 4), "y": round(y, 4), "vy": round(vy, 4)})
            if body.position.y <= ground_y:
                body.position = (0.0, ground_y)
                body.velocity = (0.0, 0.0)
                break
            space.step(dt)
        return track
    except Exception:
        # Analytic fallback: y(t) = y0 - 0.5 * g_vis * t^2
        g_vis = g * visual_scale
        dt = 1.0 / 30.0
        track = []
        for i in range(steps):
            t = i * dt
            y = y0 - 0.5 * g_vis * t * t
            vy = -g_vis * t
            track.append({"t": round(t, 4), "y": round(max(ground_y, y), 4), "vy": round(vy, 4)})
            if y <= ground_y:
                break
        return track


def simulate_curved_path_motion(
    *,
    ball_pos: tuple[float, float] = (0.0, -0.35),
    radius: float = 1.9,
    approach_x: float = -4.6,
    exit_x: float = 4.6,
    n_approach: int = 24,
    n_arc: int = 48,
    n_exit: int = 24,
) -> list[dict[str, float]]:
    """Compute smooth C1 path: straight approach -> semicircular arc around stationary ball -> exit forward.

    Returns exact position (x, y), unit tangent heading (tx, ty), velocity vector (vx, vy),
    and acceleration vector (ax, ay) — zero acceleration on straight segments, inward
    centripetal acceleration v^2/r along the curved arc!
    """
    bx, by = ball_pos
    speed = 2.1
    samples: list[dict[str, float]] = []

    # Segment 1: straight horizontal approach toward (-radius, by)
    x_start = approach_x
    x_arc_in = bx - radius
    for i in range(n_approach):
        u = i / max(1, n_approach)
        x = x_start + (x_arc_in - x_start) * u
        y = by
        samples.append(
            {
                "phase": 0.0,
                "x": round(x, 4),
                "y": round(y, 4),
                "angle": 0.0,
                "vx": speed,
                "vy": 0.0,
                "ax": 0.0,
                "ay": 0.0,
            }
        )

    # Segment 2: upper semicircle curving clockwise around stationary ball: pi -> 0
    a_c = (speed * speed) / max(0.3, radius)
    for i in range(n_arc + 1):
        u = i / max(1, n_arc)
        theta = math.pi * (1.0 - u)  # pi -> 0
        x = bx + radius * math.cos(theta)
        y = by + radius * math.sin(theta)
        # Clockwise tangent: (sin(theta), -cos(theta))
        tx = math.sin(theta)
        ty = -math.cos(theta)
        heading = math.atan2(ty, tx)
        # Inward centripetal direction toward ball_pos: (-cos(theta), -sin(theta))
        nx = -math.cos(theta)
        ny = -math.sin(theta)
        samples.append(
            {
                "phase": 1.0,
                "x": round(x, 4),
                "y": round(y, 4),
                "angle": round(heading, 4),
                "vx": round(speed * tx, 4),
                "vy": round(speed * ty, 4),
                "ax": round(a_c * nx, 4),
                "ay": round(a_c * ny, 4),
            }
        )

    # Segment 3: straight horizontal exit forward from (+radius, by) to exit_x
    x_arc_out = bx + radius
    for i in range(1, n_exit + 1):
        u = i / max(1, n_exit)
        x = x_arc_out + (exit_x - x_arc_out) * u
        y = by
        samples.append(
            {
                "phase": 2.0,
                "x": round(x, 4),
                "y": round(y, 4),
                "angle": 0.0,
                "vx": speed,
                "vy": 0.0,
                "ax": 0.0,
                "ay": 0.0,
            }
        )
    return samples


def simulate_thermal_particles(
    *,
    temp_c: float,
    n_particles: int = 16,
    box_w: float = 2.6,
    box_h: float = 2.2,
    steps: int = 75,
    dt: float = 1.0 / 30.0,
    seed: int = 42,
) -> list[list[tuple[float, float]]]:
    """Simulate 2D elastic water particles with RMS speed proportional to sqrt(T_kelvin)."""
    rng = np.random.default_rng(seed)
    t_kelvin = max(273.15, temp_c + 273.15)
    # Reference 10°C (~283 K) = gentle motion, 85°C (~358 K) = energetic motion (amplified visually with disclosure)
    base_speed = 0.65 if temp_c < 35 else 2.65
    speed_mag = base_speed * math.sqrt(t_kelvin / (283.15 if temp_c < 35 else 358.15))

    half_w = box_w / 2.0 - 0.14
    half_h = box_h / 2.0 - 0.14
    pos = np.column_stack(
        [
            rng.uniform(-half_w, half_w, size=n_particles),
            rng.uniform(-half_h, half_h, size=n_particles),
        ]
    )
    angles = rng.uniform(0.0, 2.0 * math.pi, size=n_particles)
    speeds = speed_mag * rng.uniform(0.75, 1.25, size=n_particles)
    vel = np.column_stack([np.cos(angles) * speeds, np.sin(angles) * speeds])

    frames: list[list[tuple[float, float]]] = []
    for _ in range(steps):
        frames.append([(round(float(x), 4), round(float(y), 4)) for x, y in pos])
        pos = pos + vel * dt
        for i in range(n_particles):
            if pos[i, 0] > half_w:
                pos[i, 0] = half_w
                vel[i, 0] = -abs(vel[i, 0])
            elif pos[i, 0] < -half_w:
                pos[i, 0] = -half_w
                vel[i, 0] = abs(vel[i, 0])
            if pos[i, 1] > half_h:
                pos[i, 1] = half_h
                vel[i, 1] = -abs(vel[i, 1])
            elif pos[i, 1] < -half_h:
                pos[i, 1] = -half_h
                vel[i, 1] = abs(vel[i, 1])
    return frames


def compute_chart_ticks(max_val: float, n_ticks: int = 5) -> list[float]:
    """Use Matplotlib MaxNLocator to generate clean human-readable axis ticks."""
    try:
        from matplotlib.ticker import MaxNLocator

        loc = MaxNLocator(nbins=n_ticks, integer=(max_val >= 5))
        ticks = [float(t) for t in loc.tick_values(0.0, max(1.0, max_val)) if 0.0 <= t <= max(1.0, max_val) * 1.15]
        if ticks:
            return ticks
    except Exception:
        pass
    step = max(1.0, math.ceil(max_val / max(1, n_ticks)))
    return [i * step for i in range(n_ticks + 1)]


def compute_graph_layout(nodes: list[str], edges: list[tuple[str, str]]) -> dict[str, tuple[float, float]]:
    """Use NetworkX spring/shell layout for CS & concept graphs."""
    try:
        import networkx as nx

        g = nx.DiGraph()
        g.add_nodes_from(nodes)
        g.add_edges_from(edges)
        raw = nx.spring_layout(g, seed=7, scale=2.6)
        return {n: (round(float(xy[0]), 3), round(float(xy[1]), 3)) for n, xy in raw.items()}
    except Exception:
        n = max(1, len(nodes))
        return {
            name: (round(2.4 * math.cos(2 * math.pi * i / n), 3), round(1.8 * math.sin(2 * math.pi * i / n), 3))
            for i, name in enumerate(nodes)
        }
