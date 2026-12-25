"""The side road past the repair shop."""
from __future__ import annotations

from typing import TYPE_CHECKING

from pygame import Vector2

from .geometry import ClosedPath, SpatialGrid

if TYPE_CHECKING:
    from .track import TrackSample


class PitLane:
    """Runs beside a stretch of the circuit: it swings out, passes the boxes and swings back in."""

    HALF_WIDTH = 46.0
    RAMP = 340.0           # length over which it leaves or rejoins the road
    STRAIGHT = 600.0       # length of the part with the boxes
    GAP = 30.0             # grass between road and lane
    SHOP_DEPTH = 80.0
    SPEED_LIMIT = 290.0
    BOX_SPACING = 66.0

    def __init__(self, path: ClosedPath, start: int, side: int, road_half_width: float) -> None:
        self.start = start
        self.side = side                      # 1 is right of the road, -1 is left
        self._path = path
        self._spacing = path.length / len(path)
        self._road_half_width = road_half_width
        self.offset = road_half_width + self.GAP + self.HALF_WIDTH
        self.count = self.points_needed(path)
        self.offsets = [side * self.offset * self._swing(k * self._spacing) for k in range(self.count)]
        self.grid: SpatialGrid[int] = SpatialGrid(200)
        for k in range(self.count):
            self.grid.insert(self.point(k), k)

    @classmethod
    def points_needed(cls, path: ClosedPath) -> int:
        return int((2 * cls.RAMP + cls.STRAIGHT) / (path.length / len(path)))

    def _swing(self, along: float) -> float:
        """0 on the road, 1 fully out, with smooth ramps between."""
        t = max(0.0, min(1.0, along / self.RAMP, (2 * self.RAMP + self.STRAIGHT - along) / self.RAMP))
        return t * t * (3 - 2 * t)

    def point(self, k: int, extra: float = 0.0) -> Vector2:
        """The k-th point of the lane, moved outwards by extra."""
        i = (self.start + k) % len(self._path)
        return self._path.points[i] + self._path.normals[i] * (self.offsets[k] + self.side * extra)

    def position_of(self, index: int) -> int | None:
        """Translate an index on the circuit into one on the lane."""
        k = (index - self.start) % len(self._path)
        return k if k < self.count else None

    def lateral_at(self, index: int) -> float | None:
        k = self.position_of(index)
        return None if k is None else self.offsets[k]

    def contains(self, sample: "TrackSample") -> bool:
        """On the lane and clear of the road itself."""
        lateral = self.lateral_at(sample.index)
        return (lateral is not None and abs(sample.lateral) > self._road_half_width
                and abs(sample.lateral - lateral) <= self.HALF_WIDTH + 6)

    def distance_to_entry(self, distance: float) -> float:
        return (self._path.distances[self.start] - distance) % self._path.length

    def is_past_boxes(self, index: int) -> bool:
        k = self.position_of(index)
        return k is not None and k * self._spacing > self.RAMP + self.STRAIGHT

    def box_index(self, place: int) -> int:
        """Index on the lane of a car's own box."""
        return int((self.RAMP + 50 + place * self.BOX_SPACING) / self._spacing)

    @property
    def shop_range(self) -> range:
        return range(int((self.RAMP + 10) / self._spacing), int((self.RAMP + self.STRAIGHT - 10) / self._spacing))


class PitLanePlanner:
    """Finds the straightest stretch with enough free space beside it."""

    TIGHTEST_INSIDE = 1 / 520     # a lane on the inside of a sharper bend would fold up
    TIGHTEST_OUTSIDE = 1 / 260

    def __init__(self, path: ClosedPath, road_half_width: float) -> None:
        self._path = path
        self._half = road_half_width
        self._grid: SpatialGrid[int] = SpatialGrid(200)
        for i, point in enumerate(path.points):
            self._grid.insert(point, i)

    def plan(self) -> PitLane | None:
        count = PitLane.points_needed(self._path)
        candidates = []
        for start in range(0, len(self._path), 3):
            bends = [self._path.curvatures[(start + k) % len(self._path)] for k in range(count)]
            for side in (-1, 1):
                if all(-self.TIGHTEST_OUTSIDE < bend * side < self.TIGHTEST_INSIDE for bend in bends):
                    candidates.append((sum(map(abs, bends)), start, side))
        for _, start, side in sorted(candidates):
            lane = PitLane(self._path, start, side, self._half)
            if self._has_room(lane):
                return lane
        return None

    def _has_room(self, lane: PitLane) -> bool:
        """No other part of the circuit may come close to the lane or the shop."""
        shop_edge = lane.HALF_WIDTH + lane.SHOP_DEPTH
        checks = [(lane.point(k), self._half + lane.HALF_WIDTH + 25) for k in range(0, lane.count, 3)]
        checks += [(lane.point(k, shop_edge), self._half + 25) for k in lane.shop_range[::3]]
        return not any(spot.distance_to(self._path.points[i]) < needed
                       for spot, needed in checks
                       for i in self._grid.near(spot, needed) if self._is_elsewhere(lane, i))

    def _is_elsewhere(self, lane: PitLane, index: int) -> bool:
        """Not part of the stretch beside the lane, nor just before or after it."""
        n, nearby = len(self._path), 14
        return (index - lane.start + nearby) % n >= lane.count + 2 * nearby
