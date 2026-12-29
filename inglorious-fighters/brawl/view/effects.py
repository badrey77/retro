"""Sparks, flashes and dust."""
from __future__ import annotations

import math
from array import array
from random import Random

from pygame import Vector3

from ..fight import FallEvent, HitEvent, StepEvent
from .mesh import MeshBuilder
from .stage import Eye, Mesh, Stage, placed

HIT, HEAVY, GUARDED, COUNTER = (255, 226, 120), (255, 168, 70), (130, 200, 255), (255, 96, 80)


class Effects:
    """Everything is a list of [age, life, ...], in seconds."""

    def __init__(self, stage: Stage) -> None:
        self._stage, self._random = stage, Random(1)
        star, bit, puff = MeshBuilder(), MeshBuilder(), MeshBuilder()
        points = 9
        for size, color in ((1.0, (255, 255, 255)), (0.55, (255, 255, 255))):
            for i in range(points):
                a, w = i * math.tau / points, math.pi / points
                star.face([(0.004 if size < 1 else 0, 0, 0), (0, 0.42 * size * math.cos(a - w), 0.42 * size * math.sin(a - w)), (0, size * (1 if i % 2 else 0.72) * math.cos(a), size * (1 if i % 2 else 0.72) * math.sin(a)),
                           (0, 0.42 * size * math.cos(a + w), 0.42 * size * math.sin(a + w))], color, 1 if size == 1 else 0, 1, inside=(-1, 0, 0))
        bit.box((-0.5, -0.5, -0.5), (0.5, 0.5, 0.5), (255, 255, 255), 1, 1)
        puff.blob((0, 0, 0), 1, (255, 255, 255), 1, 0.4, 1, 0.7)
        self._star, self._bit, self._puff = Mesh(stage, star), Mesh(stage, bit), Mesh(stage, puff)
        self.clear()

    def clear(self) -> None:
        self._stars, self._bits, self._puffs = [], [], []

    def show(self, event) -> None:
        r = self._random
        if isinstance(event, HitEvent):
            color = GUARDED if event.is_guarded else COUNTER if event.is_counter else HEAVY if event.is_heavy else HIT
            size = 0.16 if event.is_guarded else 0.36 if event.is_heavy else 0.24
            self._stars.append([0.0, 0.13 if event.is_guarded else 0.17, event.place, size * (1.25 if event.is_counter else 1), color, r.uniform(0, math.tau)])
            for _ in range(5 if event.is_guarded else 14 if event.is_heavy else 8):
                speed = event.way * r.uniform(0.2, 2.8) + Vector3(r.uniform(-1.6, 1.6), r.uniform(0.0, 3.2), r.uniform(-1.6, 1.6))
                self._bits.append([0.0, r.uniform(0.2, 0.45), Vector3(event.place), speed, color])
        elif isinstance(event, FallEvent):
            for i in range(12):
                a = i * math.tau / 12
                self._puffs.append([0.0, r.uniform(0.45, 0.7), event.place + Vector3(math.cos(a) * 0.35, 0.05, math.sin(a) * 0.35), Vector3(math.cos(a), 0.35, math.sin(a)) * r.uniform(0.7, 1.4), 0.15])
        elif isinstance(event, StepEvent):
            self._puffs.append([0.0, 0.3, event.place + Vector3(0, 0.03, 0), Vector3(r.uniform(-0.3, 0.3), 0.2, r.uniform(-0.3, 0.3)), 0.06])

    def update(self, dt: float) -> None:
        for group in (self._stars, self._bits, self._puffs):
            for thing in group:
                thing[0] += dt
            group[:] = [thing for thing in group if thing[0] < thing[1]]
        for bit in self._bits:
            bit[3].y -= 9 * dt
            bit[2] += bit[3] * dt
        for puff in self._puffs:
            puff[2] += puff[3] * dt
            puff[3] *= max(0.0, 1 - 4 * dt)

    def draw(self, eye: Eye) -> None:
        stars, bits, puffs = array("f"), array("f"), array("f")
        for age, life, place, size, color, turn in self._stars:
            t = age / life
            grown = size * (0.45 + 0.75 * t ** 0.5)
            up = eye.up * math.cos(turn) + eye.right * math.sin(turn)
            right = eye.right * math.cos(turn) - eye.up * math.sin(turn)
            stars.extend(placed(place - eye.forward * 0.30, -eye.forward * grown, up * grown, right * grown, color, 1 - t * t))
        for age, life, place, _, color in self._bits:
            s = 0.034 * (1 - age / life)
            bits.extend(placed(place, (s, 0, 0), (0, s, 0), (0, 0, s), color))
        for age, life, place, _, size in self._puffs:
            t = age / life
            s = size * (0.6 + 1.1 * t)
            puffs.extend(placed(place, (s, 0, 0), (0, s, 0), (0, 0, s), (232, 214, 190), 0.55 * (1 - t)))
        self._bit.draw_at(bits)
        self._stage.translucent()
        self._puff.draw_at(puffs)
        self._star.draw_at(stars)
        self._stage.opaque()
