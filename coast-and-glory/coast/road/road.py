"""An open road through real hills. Curves and slopes are given section by section."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import cached_property
from typing import TYPE_CHECKING, Callable

from pygame import Vector3

from .landscapes import Air, Landscape

if TYPE_CHECKING:
    from .stages import Stage


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


@dataclass(frozen=True)
class Section:
    length: float
    turn: float = 0.0     # degrees, to the right
    climb: float = 0.0

    EASE = 0.3    # share of a bend in which it tightens, and in which it opens again

    def curvature(self, t: float) -> float:
        peak = math.radians(self.turn) / (self.length * (1 - self.EASE))
        return peak * min(1.0, t / self.EASE, (1 - t) / self.EASE)


@dataclass(frozen=True)
class Solid:
    """Something beside the road that a car can hit."""
    distance: float
    lateral: float
    radius: float
    height: float


@dataclass(eq=False, repr=False)
class Road:
    """Places on it are given as distance along it and lateral offset from its middle, positive to the right."""

    sections: tuple[Section, ...]
    start: Vector3
    heading: float
    stage: "Stage"
    parent: "Road | None" = None
    offset: float = 0.0                       # of its middle at the start, seen from the parent
    grow: "Callable[[Road], tuple[Road, ...]] | None" = None    # makes the roads behind the fork, if there is one
    goal: float | None = None                 # distance of the finish
    _solids: dict[int, list[Solid]] = field(default_factory=dict)

    SPACING = 20.0
    HALF = 130.0                              # half the width of a normal road
    WIDENING, WIDE = 2200.0, 900.0            # lengths before a fork

    def __post_init__(self) -> None:
        self.points: list[Vector3] = []
        self.headings: list[float] = []
        self.curvatures: list[float] = []
        self.slopes: list[float] = []
        place, heading = Vector3(self.start), self.heading
        for section in self.sections:
            count, base = round(section.length / self.SPACING), place.y
            for i in range(count):
                bend = section.curvature((i + 0.5) / count)
                self.points.append(Vector3(place))
                self.headings.append(heading)
                self.curvatures.append(bend)
                middle = heading + bend * self.SPACING / 2
                place += Vector3(math.cos(middle), 0, math.sin(middle)) * self.SPACING
                place.y = base + section.climb * ease((i + 1) / count)
                heading += bend * self.SPACING
        self.points.append(Vector3(place))
        self.headings.append(heading)
        self.curvatures.append(0.0)
        self.slopes = [(b.y - a.y) / self.SPACING for a, b in zip(self.points, self.points[1:])] + [0.0]
        self.length = (len(self.points) - 1) * self.SPACING

    def __repr__(self) -> str:
        return f"Road({self.landscape.name})"

    @property
    def landscape(self) -> Landscape:
        return self.stage.landscape

    @property
    def forks(self) -> bool:
        """Whether it widens and splits at the end."""
        return self.grow is not None

    @cached_property
    def branches(self) -> tuple["Road", ...]:
        """Left and right, made when somebody first looks that far."""
        return self.grow(self) if self.grow else ()

    @cached_property
    def direction(self) -> float:
        """The heading of the stage as a whole."""
        return self.heading + math.copysign(math.radians(58), self.offset) if self.parent else self.heading

    @cached_property
    def air(self) -> Air:
        """The light of the landscape, with the sun where it belongs for somebody who drives here."""
        return self.landscape.air.turned(self.direction)

    @cached_property
    def low(self) -> float:
        """Height of the sea, or of the plain far away. It lies below every road that can be seen from this one."""
        if self.landscape.has_sea:
            return self.start.y - 32
        seen = [*self.points, *(self.parent.points[-150:] if self.parent else ()), *(p for road in self.branches for p in road.points[:500])]
        return min(point.y for point in seen) - 60

    @cached_property
    def sibling(self) -> "Road | None":
        """The other road behind the same fork."""
        return self.parent.branches[self.offset < 0] if self.parent else None

    @property
    def inner_side(self) -> int:
        """The side on which the sibling lies."""
        return 1 if self.offset < 0 else -1

    def gap(self, distance: float) -> float:
        """Between the edges of this road and its sibling."""
        return max(0.0, self.place(distance).distance_to(self.sibling.place(distance)) - 2 * self.HALF)

    def room(self, distance: float) -> float:
        """From the edge to the line in the middle between the siblings, straight across this road."""
        apart = self.place(distance).distance_to(self.sibling.place(distance))
        angle = (self.heading_at(distance) - self.sibling.heading_at(distance)) / 2
        return max(0.0, apart / 2 / max(0.3, math.cos(angle)) - self.HALF)

    BLENDING = 2600.0                         # length in which one landscape turns into the next

    def blend(self, distance: float) -> tuple[Landscape, Landscape, float]:
        """The landscape, the one before it, and how much of the new one can be seen already."""
        if self.parent is None:
            return self.landscape, self.landscape, 1.0
        return self.landscape, self.parent.landscape, ease(distance / self.BLENDING)

    @cached_property
    def begins_at(self) -> float:
        """Distance from the start of the journey."""
        return self.parent.begins_at + self.parent.length if self.parent else 0.0

    @property
    def stop(self) -> float:
        """Distance of the place for the outing. At an ending that is the finish."""
        return self.goal or self.length * 0.70

    def half_width(self, distance: float) -> float:
        if not self.forks:
            return self.HALF
        return self.HALF * (1 + ease((distance - self.length + self.WIDENING + self.WIDE) / self.WIDENING))

    def add_solid(self, solid: Solid) -> None:
        self._solids.setdefault(int(solid.distance // 200), []).append(solid)

    def clear_solids(self) -> None:
        self._solids.clear()

    def solids_near(self, distance: float) -> list[Solid]:
        cell = int(distance // 200)
        return [solid for i in (cell, cell + 1) for solid in self._solids.get(i, ())]

    def _between(self, values: list[float], distance: float) -> float:
        at = max(0.0, min(self.length, distance)) / self.SPACING
        i = min(int(at), len(values) - 2)
        return values[i] + (values[i + 1] - values[i]) * (at - i)

    def heading_at(self, distance: float) -> float:
        return self._between(self.headings, distance)

    def curvature_at(self, distance: float) -> float:
        return self._between(self.curvatures, distance)

    def slope_at(self, distance: float) -> float:
        return self._between(self.slopes, distance)

    def place(self, distance: float, lateral: float = 0.0, above: float = 0.0) -> Vector3:
        """A point in space. Beyond its ends the road counts as straight."""
        at = distance / self.SPACING
        i = max(0, min(int(at), len(self.points) - 2))
        a, heading = self.points[i], self.heading_at(distance)
        spot = a + (self.points[i + 1] - a) * (at - i)
        return Vector3(spot.x - math.sin(heading) * lateral, spot.y + above, spot.z + math.cos(heading) * lateral)

    def axes(self, distance: float, turned: float = 0.0) -> tuple[Vector3, Vector3, Vector3]:
        """Forward, up and right of something that stands on the road, turned by an angle."""
        heading, slope = self.heading_at(distance), self.slope_at(distance)
        flat, side = Vector3(math.cos(heading), 0, math.sin(heading)), Vector3(-math.sin(heading), 0, math.cos(heading))
        along = (flat + Vector3(0, slope, 0)).normalize()
        up = side.cross(along)
        c, s = math.cos(turned), math.sin(turned)
        return along * c + side * s, up, side * c - along * s


@dataclass(frozen=True)
class Spot:
    """A place on the network of roads."""
    road: Road
    distance: float
    lateral: float = 0.0

    def moved(self, along: float, aside: float = 0.0) -> "Spot":
        """Past a fork the side decides on which road it goes on."""
        road, distance, lateral = self.road, self.distance + along, self.lateral + aside
        while distance > road.length and road.forks:
            branch = road.branches[lateral >= 0]
            distance, lateral, road = distance - road.length, lateral - branch.offset, branch
        while distance < 0 and road.parent:
            distance, lateral, road = distance + road.parent.length, lateral + road.offset, road.parent
        return Spot(road, distance, lateral)

    @property
    def travelled(self) -> float:
        return self.road.begins_at + self.distance

    @property
    def place(self) -> Vector3:
        return self.road.place(self.distance, self.lateral)

    @property
    def edge(self) -> float:
        """How far beyond the edge of the road; negative on it."""
        return abs(self.lateral) - self.road.half_width(self.distance)

    def to(self, other: "Spot") -> tuple[float, float] | None:
        """How far ahead and how far to the right the other one is, or None on another branch."""
        lateral, road = other.lateral, other.road
        if road is not self.road:
            if road.parent is self.road:
                lateral += road.offset
            elif self.road.parent is road:
                lateral -= self.road.offset
            else:
                return None
        return other.travelled - self.travelled, lateral - self.lateral
