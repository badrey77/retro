"""Fort Grimm at night."""
from __future__ import annotations

import math
from array import array
from random import Random

from pygame import Vector3

from ..game.places import BLOCK_END, CELL_WALLS, GATE_WIDE, NORTH, TOWER, TOWERS, WALKWAY, WALL_HIGH, YARD
from .mesh import MeshBuilder
from .stage import HOME, Mesh, Stage, placed
from .town import PLANK, PLANK_DARK, _desert, shaded

STONE, STONE_DARK, BAR = (146, 138, 132), (104, 98, 98), (74, 78, 90)


def _stones(m: MeshBuilder, r: Random, low, high, long: float = 1.6, tall: float = 0.62) -> None:
    """A wall of blocks; it is as long as its longer side."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    along_x = x1 - x0 > z1 - z0
    a, b = (x0, x1) if along_x else (z0, z1)
    rows = max(1, round((y1 - y0) / tall))
    for k in range(rows):
        y, top = y0 + (y1 - y0) * k / rows, y0 + (y1 - y0) * (k + 1) / rows
        at = a - (long / 2 if k % 2 else 0)
        while at < b - 0.01:
            s, e = max(a, at) + 0.01, min(b, at + long) - 0.01
            if e > s:
                c = shaded(STONE, r.randint(-16, 10))
                m.box((s, y + 0.01, z0), (e, top - 0.01, z1), c) if along_x else m.box((x0, y + 0.01, s), (x1, top - 0.01, e), c)
            at += long
    m.box((x0 + 0.02, y0, z0 + 0.02), (x1 - 0.02, y1 - 0.02, z1 - 0.02), STONE_DARK)


class Prison:
    def __init__(self, stage: Stage) -> None:
        self._eye = Vector3(0, 1.6, 20)
        self._stage, r, near, far, beam = stage, Random(6), MeshBuilder(), MeshBuilder(), MeshBuilder()
        _desert(far, r)
        self._block(near, r)
        self._yard(near, r)
        n = 18
        for i in range(n):          # a cone of light, one unit long, along -y
            a, b = i * math.tau / n, (i + 1) * math.tau / n
            beam.face([(0.02 * math.cos(a), 0, 0.02 * math.sin(a)), (0.02 * math.cos(b), 0, 0.02 * math.sin(b)), (0.15 * math.cos(b), -1, 0.15 * math.sin(b)), (0.15 * math.cos(a), -1, 0.15 * math.sin(a))], (255, 240, 190), 0, 1)
        spot = MeshBuilder()
        spot.pool()
        self._near, self._far, self._beam, self._spot = Mesh(stage, near), Mesh(stage, far), Mesh(stage, beam), Mesh(stage, spot)
        self._near.place(HOME)
        self._far.place(HOME)

    def _block(self, m: MeshBuilder, r: Random) -> None:
        m.box((-5.1, -0.02, 7.9), (5.1, 0.009, 30.1), (96, 92, 92))
        for i in range(11):
            for k in range(5):
                m.box((-5 + k * 2 + 0.01, -0.02, 8 + i * 2 + 0.01), (-3 + k * 2 - 0.01, 0.012, 10 + i * 2 - 0.01), shaded((128, 122, 118), r.randint(-10, 10)))
        for x in (-5.3, 5.1):
            _stones(m, r, (x, 0, 8), (x + 0.2, 4, 30))
        _stones(m, r, (-5.3, 0, 30), (5.3, 4, 30.2))
        m.box((-5.3, 3.3, 8), (5.3, 4.0, 30.2), (92, 88, 90))
        for x0, x1, y0, y1 in ((-5.3, -0.9, 0, 4.8), (0.9, 5.3, 0, 4.8), (-0.9, 0.9, 2.5, 4.8)):
            _stones(m, r, (x0, y0, 7.8), (x1, y1, 8.0))
        for z in CELL_WALLS[1:]:
            for x0, x1 in ((-5.1, -2.0), (2.0, 5.1)):
                _stones(m, r, (x0, 0, z - 0.1), (x1, 3.3, z + 0.1), 1.0)
        for side in (-1, 1):
            for south, north in zip(CELL_WALLS, CELL_WALLS[1:]):
                x, middle = side * 2.0, (south + north) / 2
                for i in range(int((south - north) / 0.2)):
                    z = north + 0.1 + i * 0.2
                    if abs(z - middle) > 0.62:           # the doors stand open
                        m.cone((x, 0, z), (x, 2.7, z), 0.022, 0.022, BAR, 0, 5)
                for y in (0.05, 1.3, 2.66):
                    for a, b in ((north, middle - 0.62), (middle + 0.62, south)):
                        m.box((x - 0.03, y, a), (x + 0.03, y + 0.06, b), BAR)
                m.box((x - 0.08, 2.7, north), (x + 0.08, 3.3, south), STONE_DARK)
                for i in range(6):                        # an open door
                    m.cone((x + side * (0.1 + i * 0.2), 0.05, middle + 0.62), (x + side * (0.1 + i * 0.2), 2.6, middle + 0.62), 0.02, 0.02, BAR, 0, 5)
                bed = side * 4.55
                m.box((bed - 0.5, 0.35, north + 0.3), (bed + 0.5, 0.5, north + 2.3), PLANK_DARK)
                m.box((bed - 0.48, 0.5, north + 0.32), (bed + 0.48, 0.6, north + 2.28), (168, 158, 136))
                m.box((side * 5.05 - 0.06, 2.0, middle - 0.35), (side * 5.05 + 0.06, 2.6, middle + 0.35), (120, 144, 200), 0, 0.8)        # moonlight in the window
                for k in (-0.15, 0.1):
                    m.box((side * 5.0 - 0.08, 2.0, middle + k), (side * 5.0 + 0.08, 2.6, middle + k + 0.05), BAR)

    def _yard(self, m: MeshBuilder, r: Random) -> None:
        for i in range(20):
            m.face([(-YARD, 0.02, 8 - i * 2), (YARD, 0.02, 8 - i * 2), (YARD, 0.02, 6 - i * 2), (-YARD, 0.02, 6 - i * 2)], shaded((176, 150, 116), r.randint(-6, 6)))
        for x in (-YARD - 0.6, YARD):
            _stones(m, r, (x, 0, NORTH), (x + 0.6, WALL_HIGH, 8), 2.2, 0.8)
        _stones(m, r, (-YARD, 0, NORTH - 0.6), (-GATE_WIDE, WALL_HIGH, NORTH), 2.2, 0.8)
        _stones(m, r, (GATE_WIDE, 0, NORTH - 0.6), (YARD, WALL_HIGH, NORTH), 2.2, 0.8)
        _stones(m, r, (-GATE_WIDE, 4.4, NORTH - 0.6), (GATE_WIDE, WALL_HIGH, NORTH), 1.6)
        for x in (-YARD, 5.3):
            _stones(m, r, (x, 0, 7.6), (x + YARD - 5.3, WALL_HIGH, 8.0), 2.2, 0.8)
        for a, b in ((-9.0, -GATE_WIDE), (GATE_WIDE, 9.0)):          # where the guards walk
            m.box((a, WALKWAY - 0.2, NORTH), (b, WALKWAY, NORTH + 1.4), PLANK)
            for k in range(4):
                x = a + 0.1 + (b - a - 0.3) * k / 3
                m.box((x, 0, NORTH + 1.25), (x + 0.12, WALKWAY, NORTH + 1.37), PLANK_DARK)
            m.box((a, WALKWAY + 0.62, NORTH + 1.32), (b, WALKWAY + 0.70, NORTH + 1.38), PLANK_DARK)
        for x, z in TOWERS:
            for dx in (-1.25, 1.25):
                for dz in (-1.25, 1.25):
                    m.cone((x + dx * 1.2, 0, z + dz * 1.2), (x + dx, TOWER, z + dz), 0.13, 0.11, PLANK_DARK, 0, 5)
                    m.box((x + dx - 0.06, TOWER, z + dz - 0.06), (x + dx + 0.06, TOWER + 2.9, z + dz + 0.06), PLANK_DARK)
            m.box((x - 1.4, TOWER - 0.2, z - 1.4), (x + 1.4, TOWER, z + 1.4), PLANK)
            for k in range(3):
                y = TOWER + 0.08 + k * 0.25
                for low, high in (((x - 1.4, y, z + 1.3), (x + 1.4, y + 0.22, z + 1.4)), ((x - 1.4, y, z - 1.4), (x - 1.3, y + 0.22, z + 1.4)), ((x + 1.3, y, z - 1.4), (x + 1.4, y + 0.22, z + 1.4))):
                    m.box(low, high, shaded(PLANK, r.randint(-10, 10)))
            m.prism([(x - 1.8, TOWER + 2.9, z - 1.8), (x + 1.8, TOWER + 2.9, z - 1.8), (x + 1.8, TOWER + 2.9, z + 1.8), (x - 1.8, TOWER + 2.9, z + 1.8)], [(x - 0.05, TOWER + 4.1, z - 0.05), (x + 0.05, TOWER + 4.1, z - 0.05), (x + 0.05, TOWER + 4.1, z + 0.05), (x - 0.05, TOWER + 4.1, z + 0.05)], (92, 62, 54))

    def update(self, dt: float, eye: Vector3) -> None:
        self._eye = eye

    def inside(self, eye: Vector3) -> float:
        return 0.55 if eye.z > BLOCK_END else 0.0

    def draw(self, time: float, noon: float = 1.0) -> None:
        self._near.draw()
        self._far.draw()

    def draw_shadow(self) -> None:
        self._near.draw_shadow()

    def draw_air(self, time: float, lamps: list) -> None:
        """The searchlights sweep over the yard."""
        beams, spots = array("f"), array("f")
        for i, lamp in enumerate(lamps):
            start = lamp.place + Vector3(0, 0.42, 0.26)
            goal = Vector3((-3 if i else 3) + 7.5 * math.sin(time * 0.55 + i * 2.2), 0.05, -11 + 7 * math.sin(time * 0.38 + i))
            way = goal - start
            long = way.length()
            up = -way / long
            side = up.cross(Vector3(0, 0, 1)).normalize()
            along = max(0.0, min(long, (self._eye - start).dot(way / long)))
            gap = (self._eye - start - way / long * along).length() - 0.15 * along
            beams.extend(placed(start, up.cross(side) * long, up * long, side * long, (255, 240, 200), 0.13 * max(0.0, min(1.0, gap / 3))))
            wide = 0.15 * long
            spots.extend(placed(goal, (wide, 0, 0), (0, 0.05, 0), (0, 0, wide * 1.25), (255, 238, 190), 0.16))
        self._spot.draw_at(spots)
        self._beam.draw_at(beams)
