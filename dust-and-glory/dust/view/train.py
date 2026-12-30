"""The gold train, and the wagon on the road to the border."""
from __future__ import annotations

import math
from array import array
from random import Random

from pygame import Vector3

from ..game.places import BENCHES, CAR_FLOOR, CAR_ROOF, CAR_WIDE, CARS, DESERT, TENDER, TRAIN
from .mesh import MeshBuilder
from .plain import Plain
from .stage import HOME, Mesh, Stage, placed
from .things import _wheel
from .town import Board, shaded

BLACK, IRON, BRASS, RED, WOOD = (40, 40, 48), (74, 76, 88), (214, 168, 76), (168, 48, 40), (150, 104, 64)


def _under(m: MeshBuilder, start: float, end: float) -> None:
    """Frame, wheels are drawn on their own."""
    w = CAR_WIDE
    m.box((-w, 0.78, end), (w, CAR_FLOOR, start), (92, 62, 44))
    m.box((-0.7, 0.55, end + 0.6), (0.7, 0.80, start - 0.6), IRON)
    m.box((-0.12, 0.70, start - 0.1), (0.12, 0.92, start + 1.1), IRON)          # the coupling
    for z in (start - 0.12, end + 0.02):
        m.box((-w, 0.62, z), (w, 1.02, z + 0.10), IRON)


def _boxcar(m: MeshBuilder, r: Random, key: str, color, trim) -> None:
    start, end = CARS[key]
    w, f, top = CAR_WIDE, CAR_FLOOR, CAR_ROOF
    count = round((start - end) / 0.5)
    for i in range(count):
        z0, z1 = end + (start - end) * i / count, end + (start - end) * (i + 1) / count
        c = shaded(color, r.randint(-9, 9))
        m.box((-w, f, z0), (w, top - 0.12, z1), c)
        m.box((-w - 0.12, top - 0.12, z0), (w + 0.12, top, z1), shaded((96, 78, 66), r.randint(-8, 8)))
    for z in (end - 0.02, start - 0.10):
        for x in (-w - 0.02, w - 0.10):
            m.box((x, f, z), (x + 0.12, top - 0.1, z + 0.12), trim)
    for side in (-1, 1):
        m.box((side * w - 0.03, f, end), (side * w + 0.03, f + 0.14, start), trim)
        m.box((side * w - 0.03, top - 0.30, end), (side * w + 0.03, top - 0.12, start), trim)
    m.box((-0.35, top, end + 0.2), (0.35, top + 0.06, start - 0.2), shaded(WOOD, -20))       # a plank to walk on


def _coach(m: MeshBuilder, r: Random) -> None:
    start, end = CARS["coach"]
    w, f, top, color, trim = CAR_WIDE, CAR_FLOOR, CAR_ROOF, (58, 104, 84), (232, 204, 132)
    for side in (-1, 1):
        a, b = sorted((side * w, side * (w - 0.10)))
        m.box((a, f, end), (b, f + 1.0, start), color)
        m.box((a, top - 0.55, end), (b, top - 0.1, start), color)
        m.box((side * w - 0.025, f + 0.94, end), (side * w + 0.025, f + 1.04, start), trim)
        m.box((side * w - 0.025, top - 0.58, end), (side * w + 0.025, top - 0.50, start), trim)
        for i in range(15):
            z = end + i * (start - end - 0.12) / 14
            m.box((a, f + 1.0, z), (b, top - 0.5, z + 0.12), color)
    for i in range(28):
        z = end + i * 0.5
        m.box((-w - 0.14, top - 0.14, z), (w + 0.14, top, z + 0.5), shaded((108, 84, 70), r.randint(-8, 8)))
        m.box((-w + 0.1, f, z), (w - 0.1, f + 0.02, z + 0.49), shaded((132, 92, 60), r.randint(-10, 10)))
    m.box((-0.24, f + 0.02, end), (0.24, f + 0.035, start), (150, 44, 46))                # the carpet
    m.box((-0.35, top, end + 0.2), (0.35, top + 0.06, start - 0.2), shaded(WOOD, -20))
    for z in (start - 0.1, end):
        for x0, x1, y0, y1 in ((-w, -0.5, f, top - 0.1), (0.5, w, f, top - 0.1), (-0.5, 0.5, f + 2.2, top - 0.1)):
            m.box((x0, y0, z), (x1, y1, z + 0.1), color)
        for x in (-0.58, 0.50):
            m.box((x, f, z - 0.03), (x + 0.08, f + 2.2, z + 0.13), trim)
        m.box((-0.58, f + 2.2, z - 0.03), (0.58, f + 2.3, z + 0.13), trim)
    for x, z in BENCHES:
        m.box((x - 0.42, f, z - 0.08), (x + 0.42, f + 1.05, z + 0.08), (146, 52, 48))
        m.box((x - 0.44, f + 1.0, z - 0.10), (x + 0.44, f + 1.08, z + 0.10), trim)
        m.box((x - 0.42, f, z - 0.55), (x + 0.42, f + 0.46, z - 0.08), (126, 44, 42))


def _engine(m: MeshBuilder) -> None:
    f = CAR_FLOOR
    m.box((-1.5, f, -22.0), (1.5, TENDER - 0.35, -16.0), (54, 60, 74))
    m.box((-1.5, TENDER - 0.35, -22.0), (1.5, TENDER, -16.0), (150, 104, 64))              # planks over the coal
    for i in range(12):
        m.box((-1.5, TENDER, -22 + i * 0.5), (1.5, TENDER + 0.012, -22 + i * 0.5 + 0.47), shaded(WOOD, (i * 7) % 20 - 10))
    for side in (-1, 1):
        m.box((side * 1.5 - 0.03, f + 0.3, -21.8), (side * 1.5 + 0.03, TENDER - 0.55, -16.2), RED)
    m.box((-1.5, f, -25.6), (1.5, 3.9, -23.0), RED)          # the cab
    m.box((-1.75, 3.9, -26.0), (1.75, 4.05, -22.6), BLACK)
    for side in (-1, 1):
        m.box((side * 1.5 - 0.02, 2.5, -25.0), (side * 1.5 + 0.02, 3.4, -23.6), (52, 62, 72), 0, 0.2)
    m.cone((0, 2.2, -25.6), (0, 2.2, -34.2), 0.98, 0.94, BLACK, 0, 16)
    m.cone((0, 2.2, -34.2), (0, 2.2, -34.8), 0.96, 0.86, IRON, 0, 16)
    for z in (-27.0, -29.6, -32.0, -34.0):
        m.cone((0, 2.2, z), (0, 2.2, z - 0.10), 1.01, 1.01, BRASS, 0, 16)
    m.cone((0, 3.0, -33.4), (0, 4.3, -33.4), 0.24, 0.26, BLACK, 0, 10)
    m.cone((0, 4.3, -33.4), (0, 4.95, -33.4), 0.28, 0.58, BLACK, 0, 12)
    m.cone((0, 4.95, -33.4), (0, 5.1, -33.4), 0.58, 0.44, IRON, 0, 12)
    m.cone((0, 3.0, -30.8), (0, 3.6, -30.8), 0.38, 0.34, BRASS, 0, 12)
    m.blob((0, 3.6, -30.8), 0.34, BRASS)
    m.cone((0, 3.0, -28.2), (0, 3.45, -28.2), 0.22, 0.26, BRASS, 0, 10)
    m.box((-0.25, 3.0, -34.7), (0.25, 3.5, -34.3), BLACK)
    m.cone((0, 3.25, -34.7), (0, 3.25, -34.82), 0.20, 0.20, (255, 236, 180), 0, 12, 1)
    m.box((-1.4, 0.95, -34.6), (1.4, 1.15, -25.6), RED)
    m.prism([(-1.4, 0.18, -34.6), (1.4, 0.18, -34.6), (0.12, 0.18, -36.6), (-0.12, 0.18, -36.6)], [(-1.3, 1.1, -34.6), (1.3, 1.1, -34.6), (0.1, 0.5, -36.0), (-0.1, 0.5, -36.0)], RED)     # the cow catcher
    for side in (-1, 1):
        m.box((side * 1.15 - 0.2, 0.7, -34.0), (side * 1.15 + 0.2, 1.15, -32.8), IRON)


class Train:
    """The set of the raid: a train that stands still in a country that runs."""

    def __init__(self, stage: Stage) -> None:
        self._stage, r, m = stage, Random(8), MeshBuilder()
        self._plain, self.gone = Plain(stage, True), 0.0
        for start, end in CARS.values():
            _under(m, start, end)
        _boxcar(m, r, "caboose", (164, 58, 46), (236, 206, 140))
        _boxcar(m, r, "gold", (72, 78, 94), (214, 168, 76))
        _coach(m, r)
        _engine(m)
        m.box((-0.8, CAR_ROOF, 34.5), (0.8, CAR_ROOF + 0.55, 37.5), (164, 58, 46))
        m.box((-0.95, CAR_ROOF + 0.55, 34.3), (0.95, CAR_ROOF + 0.65, 37.7), (96, 78, 66))
        start, end = CARS["flat"]
        for i in range(24):
            m.box((-1.5, CAR_FLOOR, end + i * 0.5), (1.5, CAR_FLOOR + 0.02, end + i * 0.5 + 0.48), shaded(WOOD, r.randint(-14, 14)))
        for i in range(6):
            for x in (-1.5, 1.44):
                m.box((x, CAR_FLOOR, end + 0.3 + i * 2.25), (x + 0.06, CAR_FLOOR + 0.55, end + 0.36 + i * 2.25), IRON)
        self._cars = Mesh(stage, m)
        self._cars.place(HOME)
        self._wheels = []
        for radius, places in ((0.42, [(x, z) for key, (a, b) in CARS.items() if key != "engine" for z in (a - 1.2, a - 2.4, b + 2.4, b + 1.2) for x in (-0.92, 0.92)] + [(x, z) for z in (-32.6, -33.9) for x in (-0.92, 0.92)]),
                               (0.78, [(x, z) for z in (-26.4, -28.2, -30.0) for x in (-1.02, 1.02)])):
            w = MeshBuilder()
            w.cone((-0.06, 0, 0), (0.06, 0, 0), radius, radius, IRON if radius < 0.5 else RED, 0, 16)
            for i in range(6):
                a = i * math.tau / 6
                w.box((-0.075, math.cos(a) * radius * 0.6 - 0.04, math.sin(a) * radius * 0.6 - 0.04), (0.075, math.cos(a) * radius * 0.6 + 0.04, math.sin(a) * radius * 0.6 + 0.04), BRASS)
            self._wheels.append((Mesh(stage, w), radius, places))
        rod, puff = MeshBuilder(), MeshBuilder()
        rod.box((-0.05, -0.06, -2.0), (0.05, 0.06, 2.0), (178, 180, 188))
        puff.blob((0, 0, 0), 1, (255, 255, 255), 1, 0.35, 1, 0.8)
        self._rod, self._puff = Mesh(stage, rod), Mesh(stage, puff)
        gold, red = (240, 206, 120), (40, 30, 34)
        self._boards = [Board(stage, text, Vector3(side * (CAR_WIDE + 0.05), y, middle + wide / 2 * side), Vector3(0, 0, -wide * side), high, gold, (*back, 255))
                        for text, middle, wide, high, y, back in (("FORT GRIMM & WESTERN", 21.0, 7.0, 0.42, 3.36, (40, 74, 60)), ("NATIONAL GOLD", -8.0, 6.0, 0.80, 2.2, (46, 50, 62)), ("No. 7", 36.0, 2.6, 0.70, 2.2, (118, 40, 32))) for side in (-1, 1)]

    def update(self, dt: float, eye: Vector3) -> None:
        self.gone += TRAIN.speed * dt

    def inside(self, eye: Vector3) -> float:
        return 0.55 if 14 < eye.z < 28 and eye.y < CAR_ROOF else 0.0

    def draw(self, time: float, noon: float = 1.0) -> None:
        self._plain.place(self.gone)
        self._plain.draw()
        self._cars.draw()
        for mesh, radius, places in self._wheels:
            a = -self.gone / radius
            c, s = math.cos(a), math.sin(a)
            mesh.draw_at(array("f", [v for x, z in places for v in placed((x, 0.44 + radius - 0.02, z), (1, 0, 0), (0, c, s), (0, -s, c))]))
        a = -self.gone / 0.78
        self._rod.draw_at(array("f", [v for side in (-1, 1) for v in placed((side * 1.14, 1.2 + 0.36 * math.cos(a), -28.2 + 0.36 * math.sin(a)))]))
        for board in self._boards:
            board.draw(self._stage)

    def draw_shadow(self) -> None:
        self._plain.draw_shadow()
        self._cars.draw_shadow()

    def draw_air(self, time: float, lamps: list) -> None:
        """Smoke over the whole train."""
        data = array("f")
        for i in range(26):
            t = (time * 0.62 + i / 26 * 3.4) % 3.4 / 3.4
            size = 0.5 + 2.3 * t
            gray = 235 - 60 * (i % 3) / 2
            data.extend(placed((0.4 * math.sin(i * 2.1) + 2.2 * t, 5.6 + 5.2 * t ** 0.7 + 0.3 * math.sin(i), -33.4 + 58 * t), (size, 0, 0), (0, size, 0), (0, 0, size), (gray, gray, gray), 0.62 * (1 - t)))
        self._puff.draw_at(data)


class Wagon:
    """The flight: on the back of a wagon, with the road running away."""

    def __init__(self, stage: Stage) -> None:
        self._stage, self._plain, self.gone, m, wheel = stage, Plain(stage, False), 0.0, MeshBuilder(), MeshBuilder()
        r = Random(4)
        for i in range(8):
            x = -1.3 + i * 0.325
            m.box((x + 0.005, 0.80, -2.4), (x + 0.32, 0.95, 1.4), shaded(WOOD, r.randint(-14, 14)))
        m.box((-1.3, 0.95, 1.3), (1.3, 1.35, 1.4), shaded(WOOD, -16))
        for x in (-1.36, 1.26):
            for y in (0.98, 1.24):
                m.box((x, y, -2.4), (x + 0.10, y + 0.22, 1.4), shaded(WOOD, -8))
        _wheel(wheel, 0, 0, 0.6)
        self._body, self._wheel = Mesh(stage, m), Mesh(stage, wheel)
        self._body.place(HOME)

    def update(self, dt: float, eye: Vector3) -> None:
        self.gone += DESERT.speed * dt

    def inside(self, eye: Vector3) -> float:
        return 0.0

    def draw(self, time: float, noon: float = 1.0) -> None:
        self._plain.place(self.gone)
        self._plain.draw()
        self._body.draw()
        a = -self.gone / 0.6
        c, s, data = math.cos(a), math.sin(a), array("f")
        for x in (-1.5, 1.5):
            for z in (0.7, -1.8):
                up, right = Vector3(0, c, s), Vector3(0, -s, c)
                data.extend(placed(Vector3(x, 0.6, z) - up * 0.6, (1, 0, 0), up, right))
        self._wheel.draw_at(data)

    def draw_shadow(self) -> None:
        self._plain.draw_shadow()
        self._body.draw_shadow()
        self._wheel.draw_shadow()

    def draw_air(self, time: float, lamps: list) -> None: ...
