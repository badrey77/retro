"""The shape of the land. It follows the roads closely and turns into hills, cliffs or beaches further away."""
from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random

from ..color import mix
from .landscapes import Landscape
from .road import Road, ease


@dataclass(frozen=True)
class Probe:
    """What a point of the land has to do with the closest road."""
    edge: float          # distance from the edge of the road
    side: int            # of the road, 1 is right
    road: Road
    distance: float      # along the road
    height: float


class Terrain:
    CELL = 700.0
    STEP = 6                     # only every sixth point of a road is looked at
    REACH = 2900.0               # further away there is no land

    def __init__(self, road: Road) -> None:
        """The land around one road. The roads it meets at its two forks shape it too."""
        self._cells: dict[tuple[int, int], list[tuple]] = {}
        self._around: dict[tuple[int, int], list[tuple]] = {}
        self._add(road, 0, road.length)
        if road.parent:
            self._add(road.parent, road.parent.length - 9000, road.parent.length)
            self._add(road.sibling, 0, 12000)
        for branch in road.branches:
            self._add(branch, 0, 12000)
        rng = Random("terrain")
        self._waves = []
        for length in (2900, 1900, 1150, 640):
            angle, rate = rng.uniform(0, math.tau), math.tau / length
            self._waves.append((math.cos(angle) * rate, math.sin(angle) * rate, rng.uniform(0, math.tau), length / 6590))

    def _add(self, road: Road, start: float, end: float) -> None:
        for i in range(int(start / road.SPACING) // self.STEP * self.STEP, min(len(road.points), int(end / road.SPACING) + 1), self.STEP):
            p, h, d = road.points[i], road.headings[i], i * road.SPACING
            hills, sea, terrace = self._character(road, d)
            self._cells.setdefault(self._cell(p.x, p.z), []).append(
                (p.x, p.z, p.y, math.cos(h), math.sin(h), road.slopes[i], road.half_width(d), road, d, hills, sea, terrace))

    @staticmethod
    def _character(road: Road, distance: float) -> tuple[float, float, float]:
        own, before, t = road.blend(distance)
        sea = own.has_sea * t
        if sea and road.forks:
            sea *= 1 - ease((distance - road.length + 5600) / 3600)    # inland before the fork
        return before.hills + (own.hills - before.hills) * t, sea, own.terrace * t

    def _cell(self, x: float, z: float) -> tuple[int, int]:
        return int(x // self.CELL), int(z // self.CELL)

    def _nearby(self, x: float, z: float) -> list[tuple]:
        cell = self._cell(x, z)
        if cell not in self._around:
            found: list[tuple] = []
            for ring in (1, 2, 4, 6):
                found = [node for i in range(-ring, ring + 1) for j in range(-ring, ring + 1)
                         for node in self._cells.get((cell[0] + i, cell[1] + j), ())]
                if found:
                    break
            self._around[cell] = found
        return self._around[cell]

    def probe(self, x: float, z: float) -> Probe | None:
        nodes = self._nearby(x, z)
        if not nodes:
            return None
        squares = [(x - n[0]) ** 2 + (z - n[1]) ** 2 for n in nodes]
        least = min(squares)
        if least > self.REACH ** 2:
            return None
        nx, nz, ny, c, s, slope, half, road, distance, *_ = nodes[squares.index(least)]
        along, aside = (x - nx) * c + (z - nz) * s, (z - nz) * c - (x - nx) * s
        gap = abs(aside) if abs(along) < self.STEP * Road.SPACING else math.sqrt(least)
        edge, side = gap - half, 1 if aside > 0 else -1
        reach, total = (math.sqrt(least) + 420) ** 2, 0.0
        mean = hills = sea = terrace = low = 0.0
        for square, node in zip(squares, nodes):
            if square < reach:
                weight = 1 / (square + 9000) ** 2
                total += weight
                mean += node[2] * weight
                hills += node[9] * weight
                if node[10]:
                    sea += node[10] * weight
                    low += node[7].low * node[10] * weight
                terrace += node[11] * weight
        close = ny + slope * max(-120.0, min(120.0, along))
        level = close + (mean / total - close) * ease((edge - 60) / 400)
        return Probe(edge, side, road, distance + along,
                     self._shaped(x, z, level, edge, side, hills / total, sea / total, terrace / total, low / sea if sea else 0.0))

    def _shaped(self, x: float, z: float, level: float, edge: float, side: int, hills: float, sea: float, terrace: float, low: float) -> float:
        wave = 0.5 + sum(size * math.sin(x * a + z * b + shift) for a, b, shift, size in self._waves) * 0.62
        inland = level + hills * max(0.0, wave) * ease((edge - 130) / 1500) + 9 * wave * ease((edge - 60) / 200)
        if terrace > 1:
            steps, up = divmod((inland - level) / terrace, 1.0)
            table = level + (steps + ease((up - 0.62) / 0.3)) * terrace
            inland += (table - inland) * ease((edge - 150) / 300)
        if side < 0 and sea > 0:
            shore = level + (low - 34 - level) * ease((edge - 70) / 430)
            return inland + (shore - inland) * sea
        return inland

    GRID = 170.0                 # the hills are drawn as facets of this size

    def facet_height(self, x: float, z: float) -> float | None:
        """The height of the hills as they are drawn."""
        i, j = int(x // self.GRID), int(z // self.GRID)
        a, b = x / self.GRID - i, z / self.GRID - j
        corners = [self.probe((i + di) * self.GRID, (j + dj) * self.GRID) for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))]
        if None in corners:
            return None
        h00, h10, h11, h01 = (corner.height for corner in corners)
        if a > b:
            return h00 + (h10 - h00) * a + (h11 - h10) * b
        return h00 + (h11 - h01) * a + (h01 - h00) * b

    def color(self, spot: Probe):
        own, before, t = spot.road.blend(spot.distance)

        def of(land: Landscape):
            if land.has_sea and spot.side < 0 and spot.road.landscape is land:
                above = spot.height - spot.road.low
                if above < -4:
                    return land.plain
                return mix(land.verge, (252, 252, 246) if land.air.night < 0.5 else land.verge, ease((9 - above) / 6))
            above = spot.height - spot.road.place(spot.distance).y
            color = mix(land.verge, land.ground, ease((spot.edge - 40) / 160))
            color = mix(color, land.heights, ease((above - 130) / 260))
            return mix(color, land.summit, ease((above - 560) / 200))

        return mix(of(before), of(own), t) if t < 1 else of(own)
