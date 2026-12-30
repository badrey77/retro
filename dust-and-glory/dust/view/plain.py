"""The open country, which runs away under a train or a wagon."""
from __future__ import annotations

import math
from array import array
from random import Random

from pygame import Vector3

from .mesh import MeshBuilder
from .stage import Mesh, Stage, placed
from .town import CACTUS, PLANK_DARK, ROAD, ROCK, ROCK_LIGHT, SAND, _cactus, shaded


class Plain:
    """Everything repeats itself after some length; so a few things make an endless country."""
    LONG = 260.0

    def __init__(self, stage: Stage, has_rails: bool) -> None:
        r = Random(11)
        self._has_rails = has_rails
        ground, strip, mesa, pole = (MeshBuilder() for _ in range(4))
        for i in range(32):
            a, b = i * math.tau / 32, (i + 1) * math.tau / 32
            ground.face([(0, -0.05, 0), (460 * math.cos(a), -0.05, 460 * math.sin(a)), (460 * math.cos(b), -0.05, 460 * math.sin(b))], SAND)
        for z in range(-20, 20):         # forty metres of patches and stones
            for x in range(-6, 6):
                if r.random() < 0.55:
                    w = r.uniform(1.5, 4.0)
                    m = (x * 7 + r.uniform(0, 5), z + r.uniform(0, 1))
                    strip.face([(m[0] - w, 0.004, m[1]), (m[0], 0.004, m[1] - w * 0.5), (m[0] + w, 0.004, m[1]), (m[0], 0.004, m[1] + w * 0.5)], shaded(SAND, r.choice((-14, -9, 9))))
        for _ in range(60):
            x = r.uniform(2.6, 34) * r.choice((-1, 1))
            strip.blob((x, 0, r.uniform(-20, 20)), r.uniform(0.05, 0.22), shaded(ROCK, r.randint(-10, 30)), detail=0, squash=0.6)
        if has_rails:
            strip.prism([(-2.6, 0, -20), (2.6, 0, -20), (2.6, 0, 20), (-2.6, 0, 20)], [(-1.8, 0.24, -20), (1.8, 0.24, -20), (1.8, 0.24, 20), (-1.8, 0.24, 20)], (150, 126, 100))
            for i in range(50):
                z = -20 + i * 0.8
                strip.box((-1.35, 0.22, z), (1.35, 0.32, z + 0.26), shaded(PLANK_DARK, r.randint(-12, 12)))
            for x in (-0.75, 0.75):
                strip.box((x - 0.05, 0.32, -20), (x + 0.05, 0.46, 20), (150, 150, 158))
        else:
            for i in range(20):
                strip.face([(-3.4 + r.uniform(-0.2, 0.2), 0.008, -20 + i * 2), (3.4 + r.uniform(-0.2, 0.2), 0.008, -20 + i * 2), (3.4, 0.008, -18 + i * 2), (-3.4, 0.008, -18 + i * 2)], shaded(ROAD, r.randint(-5, 5)))
            for x in (-1.1, 0.9):
                strip.box((x, 0.0, -20), (x + 0.22, 0.014, 20), shaded(ROAD, -24))
        edge = [(math.cos(k * math.tau / 9) * r.uniform(0.8, 1.15), math.sin(k * math.tau / 9) * r.uniform(0.7, 1.0)) for k in range(9)]
        levels = (0, 1.6), (0.34, 1.08), (0.36, 0.95), (0.80, 0.90), (1.0, 0.86)
        for k, ((y0, s0), (y1, s1)) in enumerate(zip(levels, levels[1:])):
            mesa.prism([(x * s0, y0, z * s0) for x, z in edge], [(x * s1, y1, z * s1) for x, z in edge], ROCK_LIGHT if k in (0, 3) else ROCK)
        pole.cone((0, 0, 0), (0, 6.4, 0), 0.11, 0.08, PLANK_DARK, 0, 6)
        pole.box((-0.9, 5.8, -0.06), (0.9, 5.92, 0.06), PLANK_DARK)
        for x in (-0.75, 0.75):
            pole.cone((x, 5.92, 0), (x, 6.08, 0), 0.05, 0.04, (170, 200, 210), 0, 6)
        plants = []
        for _ in range(3):
            m = MeshBuilder()
            _cactus(m, r, 0, 0, r.uniform(2.0, 3.8))
            plants.append(Mesh(stage, m))
        self._ground, self._strip, self._mesa, self._pole, self._plants = Mesh(stage, ground), Mesh(stage, strip), Mesh(stage, mesa), Mesh(stage, pole), plants
        self._cacti = [(r.uniform(9, 80) * r.choice((-1, 1)), r.uniform(0, self.LONG), r.randrange(3), r.uniform(0.8, 1.3)) for _ in range(54)]
        self._mesas = [(r.uniform(130, 300) * (1 if i % 2 else -1), i * 900 / 22 + r.uniform(-15, 15), r.uniform(18, 46), r.uniform(20, 58)) for i in range(22)]

    def place(self, gone: float) -> None:
        """gone: metres since the start."""
        self._ground.place(array("f", placed((0, 0, 0))))
        shift = gone % 40
        self._strip.place(array("f", [v for k in range(-3, 4) for v in placed((0, 0, k * 40 + shift))]))
        data = [array("f") for _ in self._plants]
        for x, z, kind, size in self._cacti:
            data[kind].extend(placed((x, 0, (z + gone) % self.LONG - self.LONG / 2), (size, 0, 0), (0, size, 0), (0, 0, size)))
        for mesh, values in zip(self._plants, data):
            mesh.place(values)
        self._mesa.place(array("f", [v for x, z, wide, high in self._mesas for v in placed((x, 0, (z + gone) % 900 - 450), (wide, 0, 0), (0, high, 0), (0, 0, wide))]))
        side = -9.5 if self._has_rails else 10.5
        self._pole.place(array("f", [v for k in range(8) for v in placed((side, 0, (k * 32.5 + gone) % self.LONG - self.LONG / 2))]))

    def draw(self) -> None:
        for mesh in (self._ground, self._strip, self._mesa, self._pole, *self._plants):
            mesh.draw()

    def draw_shadow(self) -> None:
        for mesh in (self._pole, *self._plants):
            mesh.draw_shadow()
