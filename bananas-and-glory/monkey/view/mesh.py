"""Building shapes. Locally x points forward, y up and z to the right."""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

Color = tuple[int, int, int]


class MeshBuilder:
    """Collects triangles: position, normal, colour, how far they take the tint, glow by themselves and shine."""

    FLOATS = 12

    def __init__(self) -> None:
        self._parts: list[np.ndarray] = []

    @property
    def data(self) -> np.ndarray:
        return np.concatenate(self._parts).astype("f4")

    def _add(self, points: np.ndarray, normals: np.ndarray, colors: np.ndarray, look: tuple[float, float, float]) -> None:
        self._parts.append(np.hstack((points, normals, colors / 255, np.tile(look, (len(points), 1)))))

    def box(self, low, high, color: Color, tint: float = 0.0, glow: float = 0.0, shine: float = 0.1) -> None:
        low, high = np.array(low, float), np.array(high, float)
        for axis in range(3):
            a, b = [i for i in range(3) if i != axis]
            for side in (0, 1):
                corners = np.empty((4, 3))
                corners[:, axis] = (low, high)[side][axis]
                corners[:, a] = [low[a], high[a], high[a], low[a]]
                corners[:, b] = [low[b], low[b], high[b], high[b]]
                normal = np.zeros(3)
                normal[axis] = side * 2 - 1
                self._add(corners[[0, 1, 2, 0, 2, 3]], np.tile(normal, (6, 1)), np.tile(color, (6, 1)), (tint, glow, shine))

    def lathe(self, profile: Sequence[tuple[float, float, Color]], sides: int = 32, tint: float = 0.0, glow: float = 0.0, shine: float = 0.3) -> None:
        """Turned around the y axis: radius, height and colour of each ring, from the bottom to the top outside."""
        angles = np.arange(sides + 1) * math.tau / sides
        circle = np.stack((np.cos(angles), np.zeros(sides + 1), np.sin(angles)), 1)
        up = np.array((0.0, 1.0, 0.0))
        for (r0, y0, c0), (r1, y1, c1) in zip(profile, profile[1:]):
            long = math.hypot(r1 - r0, y1 - y0)
            if long < 1e-9:
                continue
            normals = circle * (y1 - y0) / long - up * (r1 - r0) / long
            low, high = circle * r0 + up * y0, circle * r1 + up * y1
            i, j = np.arange(sides), np.arange(1, sides + 1)
            points = np.stack((low[i], low[j], high[j], low[i], high[j], high[i]), 1).reshape(-1, 3)
            around = np.stack((normals[i], normals[j], normals[j], normals[i], normals[j], normals[i]), 1).reshape(-1, 3)
            colors = np.tile(np.array((c0, c0, c1, c0, c1, c1), float), (sides, 1))
            self._add(points, around, colors, (tint, glow, shine))

    def ball(self, color: Color, tint: float = 0.0, glow: float = 0.0, shine: float = 0.3, detail: int = 10) -> None:
        """With a radius of one, and really round: every corner has its own normal."""
        up, around = np.arange(detail + 1) * math.pi / detail, np.arange(detail * 2 + 1) * math.pi / detail
        p = np.stack((np.outer(np.sin(up), np.cos(around)), np.outer(-np.cos(up), np.ones(len(around))), np.outer(np.sin(up), np.sin(around))), 2)
        a, b, c, d = p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]
        points = np.stack((a, b, c, a, c, d), 2).reshape(-1, 3)
        self._add(points, points, np.tile(np.array(color, float), (len(points), 1)), (tint, glow, shine))

    def tube(self, points: Sequence, radii: Sequence[float], colors: Sequence[Color], sides: int = 10, tint: float = 0.0, glow: float = 0.0, shine: float = 0.3) -> None:
        """Along a bent line in the plane of x and y."""
        points, rings = np.array(points, float), []
        for i, p in enumerate(points):
            way = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
            way /= np.linalg.norm(way)
            side = np.array((-way[1], way[0], 0.0))
            angles = np.arange(sides + 1) * math.tau / sides
            around = np.outer(np.cos(angles), side) + np.outer(np.sin(angles), (0, 0, 1))
            rings.append((p + around * radii[i], around))
        for i in range(len(points) - 1):
            (a, na), (b, nb) = rings[i], rings[i + 1]
            j, k = np.arange(sides), np.arange(1, sides + 1)
            order = lambda u, v: np.stack((u[j], u[k], v[k], u[j], v[k], v[j]), 1).reshape(-1, 3)
            shades = np.tile(np.array((colors[i], colors[i], colors[i + 1], colors[i], colors[i + 1], colors[i + 1]), float), (sides, 1))
            self._add(order(a, b), order(na, nb), shades, (tint, glow, shine))

    def sheet(self, points: Sequence, widths: Sequence[float], color: Color, tint: float = 1.0, fold: float = 0.35) -> None:
        """A leaf: a strip with a fold in the middle, seen from both sides. Along x and y."""
        points = np.array(points, float)
        for i in range(len(points) - 1):
            a, b = points[i], points[i + 1]
            for side in (-1, 1):
                c, d = (p + np.array((0, -fold * w, side * w)) for p, w in ((b, widths[i + 1]), (a, widths[i])))
                corners = np.array((a, b, c, a, c, d))
                normal = np.cross(b - a, d - a) if widths[i] > 1e-6 else np.cross(b - a, c - a)
                normal = normal / (np.linalg.norm(normal) or 1) * (1 if normal[1] >= 0 else -1)
                shade = np.array(color, float) * (0.85 + 0.15 * i / len(points))
                self._add(corners, np.tile(normal, (6, 1)), np.tile(shade, (6, 1)), (tint, 0.0, 0.05))
