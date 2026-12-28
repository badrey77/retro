"""The circuit as the rest of the game sees it."""
from __future__ import annotations

import math
from dataclasses import dataclass

from pygame import Rect, Vector2

from ..config import CarSpec, TrackConfig
from .geometry import ClosedPath, SpatialGrid, clamp
from .pit import PitLane
from .scenery import Tree
from .theme import Surface, Theme


@dataclass(frozen=True)
class TrackSample:
    """Where something is, relative to the centreline."""
    index: int
    distance: float   # along the lap, from the start line
    lateral: float    # signed sideways offset, positive to the right
    tangent: Vector2


@dataclass(frozen=True)
class GridSlot:
    position: Vector2
    heading: float


class RacingLine:
    """A shorter, straighter lap inside the road, and how fast a given car can drive it."""

    def __init__(self, path: ClosedPath, usable_half_width: float, grip: float) -> None:
        self.points = self._relax(path, usable_half_width)
        self._path = ClosedPath(self.points)
        self._grip = grip
        self._profiles: dict[CarSpec, list[float]] = {}

    def speeds_for(self, spec: CarSpec) -> list[float]:
        """Fastest sensible speed at each point; worked out once per kind of car."""
        if spec not in self._profiles:
            self._profiles[spec] = self._speed_profile(self._path, spec, self._grip)
        return self._profiles[spec]

    def lap_time(self, spec: CarSpec) -> float:
        """Duration of a perfect flying lap."""
        return sum(size / speed for size, speed in zip(self._path.segment_lengths, self.speeds_for(spec)))

    @staticmethod
    def _relax(path: ClosedPath, limit: float) -> list[Vector2]:
        n = len(path)
        offsets = [0.0] * n
        points = list(path.points)
        for reach in (12, 8, 5, 3):
            for _ in range(50):
                for i in range(n):
                    middle = (points[i - reach] + points[(i + reach) % n]) / 2
                    wanted = (middle - path.points[i]).dot(path.normals[i])
                    offsets[i] = clamp(offsets[i] + (wanted - offsets[i]) * 0.5, -limit, limit)
                    points[i] = path.points[i] + path.normals[i] * offsets[i]
        return points

    @staticmethod
    def _speed_profile(line: ClosedPath, spec: CarSpec, grip: float) -> list[float]:
        n = len(line)
        lateral = spec.grip * grip * 0.86
        speeds = [min(spec.max_speed, math.sqrt(lateral / max(abs(k), 1e-6))) for k in line.curvatures]
        for i in range(2 * n - 1, -1, -1):   # two passes so braking zones wrap over the line
            i %= n
            reachable = math.sqrt(speeds[(i + 1) % n] ** 2 + 2 * spec.braking * 0.7 * line.segment_lengths[i])
            speeds[i] = min(speeds[i], reachable)
        return speeds


class Track:
    def __init__(self, seed: str, path: ClosedPath, theme: Theme, config: TrackConfig, spec: CarSpec,
                 pit_lane: PitLane | None = None) -> None:
        self.seed = seed
        self.title = seed    # tells circuits apart in records, also those with the same seed
        self.path = path
        self.theme = theme
        self.config = config
        self.half_width = config.road_width / 2
        self.pit_lane = pit_lane
        self.racing_line = RacingLine(path, self.half_width - spec.width * 1.6, theme.road.grip)
        self.bounds = self._compute_bounds()
        self.trees: list[Tree] = []
        self.tree_grid: SpatialGrid[Tree] = SpatialGrid(200)
        self.point_grid: SpatialGrid[int] = SpatialGrid(200)
        for i, point in enumerate(path.points):
            self.point_grid.insert(point, i)

    @property
    def length(self) -> float:
        return self.path.length

    def _compute_bounds(self) -> Rect:
        xs, ys = [p.x for p in self.path.points], [p.y for p in self.path.points]
        margin = self.config.margin
        return Rect(min(xs) - margin, min(ys) - margin,
                    max(xs) - min(xs) + 2 * margin, max(ys) - min(ys) + 2 * margin)

    def add_trees(self, trees: list[Tree]) -> None:
        self.trees.extend(trees)
        for tree in trees:
            self.tree_grid.insert(tree.position, tree)

    def nearest_index(self, position: Vector2) -> int:
        points = self.path.points

        def distance(i: int) -> float:
            return position.distance_squared_to(points[i])

        nearby = min(self.point_grid.near(position, 200), key=distance, default=None)
        # A hit further away than the searched radius might not be the true nearest point.
        if nearby is None or distance(nearby) > 200 ** 2:
            return min(range(len(points)), key=distance)
        return nearby

    def sample(self, position: Vector2) -> TrackSample:
        i = self.nearest_index(position)
        offset = position - self.path.points[i]
        tangent = self.path.tangents[i]
        distance = (self.path.distances[i] + offset.dot(tangent)) % self.length
        return TrackSample(i, distance, offset.dot(self.path.normals[i]), tangent)

    def distance_to_road(self, position: Vector2) -> float:
        """Distance to the road edge; negative on the road."""
        return position.distance_to(self.path.points[self.nearest_index(position)]) - self.half_width

    def surface_at(self, sample: TrackSample) -> Surface:
        on_road = abs(sample.lateral) <= self.half_width + 8 or self.is_in_pit(sample)
        return self.theme.road if on_road else self.theme.offroad

    def is_in_pit(self, sample: TrackSample) -> bool:
        return self.pit_lane is not None and self.pit_lane.contains(sample)

    def pose_at(self, distance: float, lateral: float = 0.0) -> GridSlot:
        i = int(distance % self.length / self.length * len(self.path)) % len(self.path)
        tangent = self.path.tangents[i]
        return GridSlot(self.path.points[i] + self.path.normals[i] * lateral, math.atan2(tangent.y, tangent.x))

    def grid_slot(self, place: int) -> GridSlot:
        side = -1 if place % 2 == 0 else 1
        return self.pose_at(-50.0 - place * 46.0, side * self.half_width * 0.42)
