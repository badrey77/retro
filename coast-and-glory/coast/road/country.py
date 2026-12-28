"""The land beside a road, with everything that stands on it."""
from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass
from random import Random

from pygame import Vector3

from .landscapes import PlantKind, Planting
from .road import Road, Solid
from .terrain import Terrain


@dataclass(frozen=True)
class Plant:
    kind: PlantKind
    place: Vector3
    size: float
    turn: float
    color: tuple[int, int, int]
    road: Road
    distance: float
    side: int


@dataclass(frozen=True)
class Billboard:
    text: str
    colors: tuple[tuple[int, int, int], tuple[int, int, int]]
    road: Road
    distance: float
    lateral: float


class Chapter:
    """One road with the land around it and everything that stands there. It is built bit by bit, while the game goes on."""

    SOLID_WITHIN = 330.0    # from the edge of the road; no car gets further
    TREE_LINE = 560.0       # above the road
    CLEAR = 20.0            # of the road
    SPLIT = 420.0           # behind the fork, where the barrier stands
    VIEW = 900.0            # before the board of the outing, nothing hides it
    LANDMARK_AFTER, LANDMARK_SIDE, LANDMARK_ASIDE = 1250.0, 1, 200.0    # behind the finish, and from the edge of the road
    SHARP = 1 / 1250        # bends with arrows on the outside

    def __init__(self, road: Road) -> None:
        self.road = road
        self.terrain: Terrain | None = None
        self.plants: list[Plant] = []
        self.billboards: list[Billboard] = []

    def build(self) -> Iterator[None]:
        road = self.road
        road.clear_solids()
        if road.forks:
            road.branches
            yield
        self.terrain = Terrain(road)
        yield
        rng = Random(road.landscape.name)
        for planting in road.landscape.plants:
            yield from self._scatter(planting, rng)
        self._advertise(rng)
        if not road.goal:
            road.add_solid(Solid(road.stop, self.stop_lateral, 44, 90))
        if road.parent:
            road.add_solid(Solid(self.SPLIT, road.inner_side * (Road.HALF + road.gap(self.SPLIT) / 2), 13, 30))

    def _scatter(self, planting: Planting, rng: Random) -> Iterator[None]:
        road = self.road
        count = int(planting.per_1000 * road.length / 1000)
        for i in range(count):
            side = planting.side or (-1 if i % 2 else 1)
            distance = (i // 2 * 2 + 1) / count * road.length if planting.in_row else rng.uniform(0, road.length)
            beyond = planting.belt[0] + (planting.belt[1] - planting.belt[0]) * rng.random() ** 1.6
            self._plant(planting.kind, distance, side, beyond, rng.uniform(*planting.size), rng.choice(planting.colors), rng)
            if i % 3 == 0:
                yield

    def _plant(self, kind: PlantKind, distance: float, side: int, beyond: float, size: float, color, rng: Random) -> None:
        road = self.road
        lateral = side * (road.half_width(distance) + beyond)
        spot = road.place(distance, lateral)
        probe = self.terrain.probe(spot.x, spot.z)
        if probe is None or probe.edge < (12 if kind is PlantKind.LAMP else self.CLEAR + size * max(0.2, kind.solid)):
            return
        if probe.height < road.low + 9 or beyond < 60 and self.has_arrows(distance, side):
            return
        height = probe.height
        if probe.edge > 300:
            height = self.terrain.facet_height(spot.x, spot.z)
            if height is None or height - probe.road.place(probe.distance).y > self.TREE_LINE:
                return
        if road.goal:
            if side == self.LANDMARK_SIDE and beyond < 440 and -900 < distance - road.goal - self.LANDMARK_AFTER < 260:
                return
        elif beyond < 260 and not kind.is_flat and -self.VIEW < distance - road.stop < 80 and side == self.open_side(road.stop):
            return
        turn = rng.uniform(0, math.tau)
        if kind.faces_road:
            turn = road.heading_at(distance) + (math.pi / 2 if side < 0 else -math.pi / 2)
        elif kind is PlantKind.HEDGE:
            turn = road.heading_at(distance)
        self.plants.append(Plant(kind, Vector3(spot.x, height - (0.5 if kind.is_flat else 2), spot.z), size, turn, color, road, distance, side))
        if kind.solid and beyond < self.SOLID_WITHIN and probe.road is road:
            road.add_solid(Solid(distance, lateral, size * kind.solid, size * 2))

    def has_arrows(self, distance: float, side: int) -> bool:
        bend = self.road.curvature_at(distance)
        return abs(bend) > self.SHARP and bend * side < 0

    def open_side(self, distance: float) -> int:
        """Where a board can best be seen: not towards the sea, and on the outside of the next bend."""
        return 1 if self.road.landscape.has_sea or self.road.curvature_at(distance + 500) < 0 else -1

    @property
    def stop_lateral(self) -> float:
        return self.open_side(self.road.stop) * (self.road.half_width(self.road.stop) + 92)

    @property
    def landmark(self) -> Vector3:
        """Where the great sight of an ending stands."""
        distance = self.road.goal + self.LANDMARK_AFTER
        place = self.road.place(distance, self.LANDMARK_SIDE * (Road.HALF + self.LANDMARK_ASIDE))
        probe = self.terrain.probe(place.x, place.z)
        return Vector3(place.x, max(probe.height, self.road.place(distance).y - 10), place.z)

    def _advertise(self, rng: Random) -> None:
        road, adverts = self.road, self.road.stage.adverts
        last = road.goal or road.length - 4200
        for i, (text, colors) in enumerate(adverts):
            distance = 3800 + (last - 5400) * i / len(adverts) + rng.uniform(0, 1400)
            if abs(distance - road.stop) < 500:
                distance += 1000
            side = self.open_side(distance)
            lateral = side * (road.half_width(distance) + 86)
            self.billboards.append(Billboard(text, colors, road, distance, lateral))
            road.add_solid(Solid(distance, lateral, 34, 60))
