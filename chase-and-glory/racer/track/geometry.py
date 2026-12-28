"""Closed-curve maths and spatial lookup."""
from __future__ import annotations

import math
from collections import defaultdict
from functools import cached_property
from typing import Generic, Iterable, Iterator, TypeVar

from pygame import Rect, Vector2

T = TypeVar("T")


def wrap_angle(angle: float) -> float:
    return (angle + math.pi) % math.tau - math.pi


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class ClosedPath:
    """An ordered loop of points. Tangents, normals and curvature are derived on first use."""

    def __init__(self, points: Iterable[Vector2]) -> None:
        self.points = [Vector2(p) for p in points]
        n = len(self.points)
        self.segment_lengths = [self.points[i].distance_to(self.points[(i + 1) % n]) for i in range(n)]
        self.length = sum(self.segment_lengths)
        self.distances = [0.0] * n
        for i in range(1, n):
            self.distances[i] = self.distances[i - 1] + self.segment_lengths[i - 1]

    @cached_property
    def tangents(self) -> list[Vector2]:
        return [self._tangent(i) for i in range(len(self))]

    @cached_property
    def normals(self) -> list[Vector2]:
        """Unit vectors pointing to the right of travel."""
        return [Vector2(-t.y, t.x) for t in self.tangents]

    @cached_property
    def curvatures(self) -> list[float]:
        return [self._curvature(i) for i in range(len(self))]

    def __len__(self) -> int:
        return len(self.points)

    def _tangent(self, i: int) -> Vector2:
        delta = self.points[(i + 1) % len(self)] - self.points[i - 1]
        return delta.normalize() if delta.length_squared() else Vector2(1, 0)

    def _curvature(self, i: int, stride: int = 3) -> float:
        """Signed curvature (positive turns right), measured over a few points to reject noise."""
        n = len(self)
        a, b, c = self.points[i - stride], self.points[i], self.points[(i + stride) % n]
        ab, bc = b - a, c - b
        span = (ab.length() + bc.length()) / 2
        if span == 0:
            return 0.0
        return wrap_angle(math.atan2(bc.y, bc.x) - math.atan2(ab.y, ab.x)) / span

    @classmethod
    def catmull_rom(cls, controls: list[Vector2], steps: int = 24) -> "ClosedPath":
        n = len(controls)
        return cls(
            cls._catmull_point(controls[i - 1], controls[i], controls[(i + 1) % n], controls[(i + 2) % n], s / steps)
            for i in range(n) for s in range(steps)
        )

    @staticmethod
    def _catmull_point(p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, t: float) -> Vector2:
        return 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                      + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)

    def resampled(self, spacing: float) -> "ClosedPath":
        """Return the same loop with evenly spaced points."""
        count = max(8, round(self.length / spacing))
        step = self.length / count
        result, segment = [], 0
        for k in range(count):
            target = k * step
            while segment + 1 < len(self) and self.distances[segment + 1] <= target:
                segment += 1
            size = self.segment_lengths[segment]
            t = (target - self.distances[segment]) / size if size else 0.0
            result.append(self.points[segment].lerp(self.points[(segment + 1) % len(self)], clamp(t, 0, 1)))
        return ClosedPath(result)

    def started_at(self, index: int) -> "ClosedPath":
        return ClosedPath(self.points[index:] + self.points[:index])

    def reversed(self) -> "ClosedPath":
        return ClosedPath(reversed(self.points))

    def offset(self, distance: float) -> list[Vector2]:
        return [p + n * distance for p, n in zip(self.points, self.normals)]


class SpatialGrid(Generic[T]):
    """Uniform bucket grid for fast 'what is near here' queries."""

    def __init__(self, cell_size: float) -> None:
        self._size = cell_size
        self._cells: dict[tuple[int, int], list[T]] = defaultdict(list)

    def insert(self, position: Vector2, item: T) -> None:
        self._cells[int(position.x // self._size), int(position.y // self._size)].append(item)

    def near(self, position: Vector2, radius: float) -> Iterator[T]:
        size = radius * 2
        return self.within(Rect(position.x - radius, position.y - radius, size, size))

    def within(self, rect: Rect) -> Iterator[T]:
        """Items in all cells touching the rectangle (a superset of the exact answer)."""
        for cx in range(int(rect.left // self._size), int(rect.right // self._size) + 1):
            for cy in range(int(rect.top // self._size), int(rect.bottom // self._size) + 1):
                yield from self._cells.get((cx, cy), ())
