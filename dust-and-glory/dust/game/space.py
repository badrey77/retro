"""Rays, boxes and lines: whether a bullet meets something."""
from __future__ import annotations

from dataclasses import dataclass

from pygame import Vector3

UP = Vector3(0, 1, 0)


@dataclass(frozen=True)
class Box:
    """Stops bullets."""
    low: tuple[float, float, float]
    high: tuple[float, float, float]
    stuff: str = "wood"

    def meets(self, start: Vector3, way: Vector3) -> float | None:
        """How far along the ray, or None."""
        near, far = 0.0, 1e9
        for i in range(3):
            if abs(way[i]) < 1e-9:
                if not self.low[i] <= start[i] <= self.high[i]:
                    return None
                continue
            a, b = (self.low[i] - start[i]) / way[i], (self.high[i] - start[i]) / way[i]
            near, far = max(near, min(a, b)), min(far, max(a, b))
            if near > far:
                return None
        return near if near > 1e-6 else None


def gap_to_line(start: Vector3, way: Vector3, a: Vector3, b: Vector3) -> tuple[float, float]:
    """How far along the ray it comes closest to the line from a to b, and how close."""
    line, off = b - a, start - a
    length, along = line.length_squared(), way.dot(line)
    bottom = length - along * along
    s = 0.0 if bottom < 1e-9 else max(0.0, min(1.0, (off.dot(line) - off.dot(way) * along) / bottom))
    point = a + line * s
    t = max(0.0, (point - start).dot(way))
    return t, (start + way * t - point).length()


def flat(v: Vector3) -> Vector3:
    v = Vector3(v.x, 0, v.z)
    return v.normalize() if v.length_squared() > 1e-9 else Vector3(0, 0, 1)
