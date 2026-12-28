"""Procedural circuit shapes. Add a new style by subclassing TrackGenerator."""
from __future__ import annotations

from abc import ABC, abstractmethod
from random import Random

from pygame import Vector2

from ..config import TrackConfig
from .geometry import ClosedPath


class TrackGenerationError(RuntimeError):
    pass


class TrackValidator:
    """Decides whether a centreline is drivable."""

    def __init__(self, config: TrackConfig) -> None:
        self._config = config

    def is_valid(self, path: ClosedPath) -> bool:
        return (path.length >= self._config.min_length
                and self._corners_are_wide_enough(path)
                and self._sections_are_separated(path))

    def _corners_are_wide_enough(self, path: ClosedPath) -> bool:
        return max(map(abs, path.curvatures)) <= 1.05 / self._config.min_radius

    def _sections_are_separated(self, path: ClosedPath) -> bool:
        """Distant parts of the lap must not touch; this also rules out self-intersection."""
        clearance_sq = (self._config.road_width + self._config.min_gap) ** 2
        n, stride = len(path), 3
        skip = int(self._config.min_radius * 3.2 / self._config.spacing)
        for i in range(0, n, stride):
            here = path.points[i]
            for j in range(i + skip, min(n, n + i - skip), stride):
                if here.distance_squared_to(path.points[j]) < clearance_sq:
                    return False
        return True


class TrackGenerator(ABC):
    """Template: propose shapes until one passes validation, calming down after repeated failures."""

    ATTEMPTS_PER_LEVEL = 25
    LEVELS = 5

    def __init__(self, config: TrackConfig) -> None:
        self.config = config
        self._validator = TrackValidator(config)

    def generate(self, rng: Random) -> ClosedPath:
        for level in range(self.LEVELS):
            wildness = self.config.wildness * (1 - level / self.LEVELS)
            for _ in range(self.ATTEMPTS_PER_LEVEL):
                path = self._smooth(ClosedPath.catmull_rom(self._control_points(rng, wildness)))
                if self._validator.is_valid(path):
                    return self._place_start(path if rng.random() < 0.5 else path.reversed())
        raise TrackGenerationError("No drivable circuit found; relax the TrackConfig limits")

    @abstractmethod
    def _control_points(self, rng: Random, wildness: float) -> list[Vector2]:
        """Return the corner points of a loop."""

    def _smooth(self, path: ClosedPath) -> ClosedPath:
        """Round off corners cheaply on a coarse copy, then finish the details at full resolution."""
        spacing = self.config.spacing
        coarse = self._relax_corners(path, spacing * 2, reach=5, passes=60)
        return self._relax_corners(ClosedPath.catmull_rom(coarse.points, steps=4), spacing, reach=5, passes=40)

    def _relax_corners(self, path: ClosedPath, spacing: float, reach: int, passes: int) -> ClosedPath:
        """Flatten only the places that are tighter than the allowed radius."""
        limit = 1 / (self.config.min_radius * 1.05)   # aim a little wider than the validator demands
        path = path.resampled(spacing)
        for _ in range(passes):
            n = len(path)
            tight = {(i + d) % n for i, k in enumerate(path.curvatures) if abs(k) > limit
                     for d in range(-reach, reach + 1)}
            if not tight:
                break
            points = path.points
            path = ClosedPath(
                p.lerp((points[i - reach] + points[(i + reach) % n]) / 2, 0.5) if i in tight else p
                for i, p in enumerate(points)
            ).resampled(spacing)
        return path

    @staticmethod
    def _place_start(path: ClosedPath) -> ClosedPath:
        """Rotate the loop so the line sits on the straightest stretch, with room for the grid."""
        n, behind, ahead = len(path), 34, 16
        bend = [abs(k) for k in path.curvatures]
        best = min(range(n), key=lambda i: sum(bend[(i + d) % n] for d in range(-behind, ahead)))
        return path.started_at(best)


class HullTrackGenerator(TrackGenerator):
    """Convex hull of random points whose sides are then bent inwards and outwards."""

    def _control_points(self, rng: Random, wildness: float) -> list[Vector2]:
        width, height = self.config.area
        scatter = [Vector2(rng.uniform(0, width), rng.uniform(0, height))
                   for _ in range(self.config.control_points)]
        hull = self._convex_hull(scatter)
        controls: list[Vector2] = []
        for i, corner in enumerate(hull):
            following = hull[(i + 1) % len(hull)]
            controls.append(corner)
            side = following - corner
            if side.length() > self.config.min_radius * 3:
                push = rng.uniform(-0.35, 1.0) * wildness   # positive values point into the hull
                bend_at = rng.uniform(0.35, 0.65)
                controls.append(corner + side * bend_at + Vector2(-side.y, side.x) * push)
        return self._spread(controls)

    def _spread(self, points: list[Vector2]) -> list[Vector2]:
        """Push crowded control points apart so corners get room."""
        gap = self.config.min_radius * 2
        for _ in range(4):
            for i, a in enumerate(points):
                for b in points[i + 1:]:
                    delta = b - a
                    distance = delta.length()
                    if 0 < distance < gap:
                        shift = delta * ((gap - distance) / distance / 2)
                        a -= shift
                        b += shift
        return points

    @staticmethod
    def _convex_hull(points: list[Vector2]) -> list[Vector2]:
        """Andrew's monotone chain."""
        ordered = sorted(points, key=lambda p: (p.x, p.y))

        def half(sequence) -> list[Vector2]:
            chain: list[Vector2] = []
            for p in sequence:
                while len(chain) > 1 and (chain[-1] - chain[-2]).cross(p - chain[-2]) <= 0:
                    chain.pop()
                chain.append(p)
            return chain[:-1]

        return half(ordered) + half(reversed(ordered))
