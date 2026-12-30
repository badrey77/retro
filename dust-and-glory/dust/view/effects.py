"""Flashes, smoke, splinters, dust and hats in the air."""
from __future__ import annotations

import math
from array import array
from random import Random

from pygame import Vector3

from ..game import BlastEvent, BreakEvent, CatchEvent, EnemyShotEvent, HitEvent, Person, ShotEvent, ThudEvent
from .figure import Figures
from .mesh import MeshBuilder
from .stage import Eye, Mesh, Stage, placed

DUST, SMOKE = (226, 192, 140), (220, 214, 206)
SHARDS = {"wood": (164, 112, 66), "glass": (170, 220, 190), "hay": (226, 190, 96), "melon": (226, 70, 66), "iron": (255, 220, 130), "gold": (255, 210, 84), "dust": DUST, "person": (214, 190, 156)}


class Effects:
    """Everything is a list of [age, life, ...], in seconds."""

    def __init__(self, stage: Stage, figures: Figures) -> None:
        self._stage, self._figures, self._random = stage, figures, Random(1)
        star, bit, puff = MeshBuilder(), MeshBuilder(), MeshBuilder()
        n = 9
        for size, color in ((1.0, (255, 190, 80)), (0.6, (255, 246, 200))):
            for i in range(n):
                a, w = i * math.tau / n, math.pi / n
                long = size * (1 if i % 2 else 0.66)
                star.face([(0.01 if size < 1 else 0, 0, 0), (0, 0.36 * size * math.cos(a - w), 0.36 * size * math.sin(a - w)), (0, long * math.cos(a), long * math.sin(a)), (0, 0.36 * size * math.cos(a + w), 0.36 * size * math.sin(a + w))], color, 0, 1, inside=(-1, 0, 0))
        bit.box((-0.5, -0.5, -0.5), (0.5, 0.5, 0.5), (255, 255, 255), 1, 0.45)
        puff.blob((0, 0, 0), 1, (255, 255, 255), 1, 0.45, 1, 0.8)
        self._star, self._bit, self._puff = Mesh(stage, star), Mesh(stage, bit), Mesh(stage, puff)
        self._stars, self._bits, self._puffs, self._hats = [], [], [], []

    def _around(self, size: float) -> Vector3:
        r = self._random
        return Vector3(r.uniform(-size, size), r.uniform(-size, size), r.uniform(-size, size))

    def _burst(self, place: Vector3, color, count: int, speed: float, size: float, way: Vector3 = Vector3()) -> None:
        r = self._random
        for _ in range(count):
            self._bits.append([0.0, r.uniform(0.35, 0.9), Vector3(place), way * r.uniform(0.3, 1.5) + self._around(speed) + Vector3(0, speed * 0.7, 0), color, size * r.uniform(0.5, 1.3)])

    def _smoke(self, place: Vector3, count: int, size: float, color, speed: float = 0.5, life: float = 0.8) -> None:
        for _ in range(count):
            self._puffs.append([0.0, life * self._random.uniform(0.7, 1.3), place + self._around(size * 0.5), self._around(speed) + Vector3(0, speed * 0.8, 0), size, color])

    def show(self, event, muzzle: Vector3 | None = None) -> None:
        r = self._random
        if isinstance(event, ShotEvent):
            if muzzle and not event.is_extra:
                self._stars.append([0.0, 0.05, muzzle, 0.17, r.uniform(0, 6)])
                self._smoke(muzzle, 2, 0.035, SMOKE, 0.25, 0.6)
            if event.stuff and event.stuff != "person":
                back = (event.start - event.end).normalize()
                self._burst(event.end, SHARDS[event.stuff], 6, 1.2, 0.035, back)
                self._smoke(event.end, 2, 0.10, DUST if event.stuff != "wood" else (190, 160, 124), 0.4, 0.5)
        elif isinstance(event, EnemyShotEvent):
            self._stars.append([0.0, 0.10, event.place, 0.42, r.uniform(0, 6)])
            self._smoke(event.place, 4, 0.14, SMOKE, 0.5, 0.9)
        elif isinstance(event, CatchEvent):
            stuff = {"ball": "iron", "switch": "iron", "rock": "dust"}.get(event.key, "wood")
            self._burst(event.place, SHARDS[stuff], 18, 2.2, 0.08 if event.key == "rock" else 0.05)
            self._smoke(event.place, 5, 0.22, DUST, 0.9, 0.7)
        elif isinstance(event, HitEvent):
            if event.person.role.under and event.person.health < event.person.role.health:
                self._burst(event.place, (224, 228, 238), 26, 2.0, 0.13)          # the sheet
            if event.part == Person.HAT or event.part == Person.HEAD and event.person.has_hat and self._figures.cap(event.person.outfit):
                event.person.has_hat = False
                body = event.person.body
                self._hats.append([0.0, 2.4, Vector3(next(b.place for b in body.bones if b.part == "head")), Vector3(r.uniform(-1, 1), 4.2, r.uniform(-1, 1)) - event.person.way * 1.6, event.person.outfit, Vector3(event.person.way)])
            if event.part == Person.HAND:
                self._burst(event.place, (255, 226, 130), 12, 1.8, 0.03)
                self._stars.append([0.0, 0.12, event.place, 0.26, 0.0])
            elif event.part != Person.HAT:
                self._smoke(event.place, 4, 0.10, DUST, 0.7, 0.5)
        elif isinstance(event, BreakEvent):
            size = event.prop.kind.size[1]
            self._burst(event.prop.middle, SHARDS[event.prop.kind.stuff], 26 if size > 0.5 else 14, 1.9 if size > 0.5 else 1.5, 0.09 if size > 0.5 else 0.045)
        elif isinstance(event, BlastEvent):
            if event.reach > 0:
                self._stars.append([0.0, 0.22, event.place + Vector3(0, 0.8, 0), 3.0, 1.0])
                self._smoke(event.place + Vector3(0, 0.8, 0), 14, 0.9, (92, 80, 74), 2.2, 1.5)
                self._smoke(event.place + Vector3(0, 0.8, 0), 9, 0.7, (255, 160, 70), 2.6, 0.5)
                self._burst(event.place + Vector3(0, 0.5, 0), SHARDS["wood"], 40, 5.0, 0.12)
            else:
                self._smoke(event.place, 12, 0.35, DUST, 1.6, 0.9)
                self._burst(event.place, SHARDS["glass"], 34, 2.6, 0.06)
        elif isinstance(event, ThudEvent):
            for i in range(9):
                a = i * math.tau / 9
                self._puffs.append([0.0, r.uniform(0.5, 0.9), event.place + Vector3(math.cos(a) * 0.4, 0.08, math.sin(a) * 0.4), Vector3(math.cos(a), 0.3, math.sin(a)) * r.uniform(0.5, 1.1), 0.18, DUST])

    def follow(self, people, missiles, fires: list[Vector3]) -> None:
        """Called every frame: torches, fuses, burning houses, and the dust under hooves."""
        r = self._random
        for person in people:
            if person.role.how == "torch" and person.state.name == "COMES":
                tip = person.body.joints["right hand"] + Vector3(0, 0.55, 0)
                self._puffs.append([0.0, 0.32, tip + self._around(0.04), Vector3(0, 1.2, 0), 0.11, r.choice(((255, 196, 84), (255, 130, 46)))])
            elif person.role.how == "charge" and person.state.name in ("COMES", "SHOT") and r.random() < 0.45:
                self._puffs.append([0.0, 0.9, person.place + Vector3(r.uniform(-0.4, 0.4), 0.15, 0.8), Vector3(0, 0.6, 0.4), 0.42, DUST])
            elif person.role.how == "drive" and person.is_danger and r.random() < 0.5:
                self._puffs.append([0.0, 1.1, person.place + Vector3(0, 3.5, 0.6), Vector3(0, 1.8, -0.6), 0.28, (150, 146, 150)])
        for missile in missiles:
            if missile.key == "dynamite":
                self._bits.append([0.0, 0.3, Vector3(missile.place), self._around(1.4), (255, 220, 120), 0.03])
                self._puffs.append([0.0, 0.45, Vector3(missile.place), Vector3(0, 0.4, 0), 0.05, SMOKE])
            elif missile.key == "ball":
                self._puffs.append([0.0, 0.5, Vector3(missile.place), Vector3(), 0.09, SMOKE])
        for place in fires:
            if r.random() < 0.7:
                self._puffs.append([0.0, 0.8, place + Vector3(r.uniform(-0.5, 0.5), r.uniform(-0.3, 1.4), r.uniform(-1.4, 1.4)), Vector3(0, 2.4, 0), 0.42, r.choice(((255, 178, 66), (255, 112, 40), (240, 80, 34)))])
            if r.random() < 0.25:
                self._puffs.append([0.0, 2.2, place + Vector3(0, 2.4, r.uniform(-1.2, 1.2)), Vector3(0.4, 2.6, 0), 0.7, (74, 66, 64)])

    def update(self, dt: float) -> None:
        for group in (self._stars, self._bits, self._puffs, self._hats):
            for thing in group:
                thing[0] += dt
            group[:] = [thing for thing in group if thing[0] < thing[1]]
        for thing in (*self._bits, *self._hats):
            thing[3].y -= 9.8 * dt
            thing[2] += thing[3] * dt
            if thing[2].y < 0.03 and thing[3].y < 0:
                thing[2].y, thing[3] = 0.03, Vector3(thing[3].x * 0.4, -thing[3].y * 0.25, thing[3].z * 0.4)
        for puff in self._puffs:
            puff[2] += puff[3] * dt
            puff[3] *= max(0.0, 1 - 3 * dt)

    def draw(self, eye: Eye) -> None:
        stars, bits, puffs = array("f"), array("f"), array("f")
        for age, life, place, size, turn in self._stars:
            t = age / life
            grown = size * (0.7 + 0.5 * t)
            up, right = eye.up * math.cos(turn) + eye.right * math.sin(turn), eye.right * math.cos(turn) - eye.up * math.sin(turn)
            stars.extend(placed(place, -eye.forward * grown, up * grown, right * grown, (255, 255, 255), 1 - t * t))
        for age, life, place, speed, color, size in self._bits:
            s = size * (1 - (age / life) ** 3)
            a = age * 9 + size * 90
            c, d = math.cos(a) * s, math.sin(a) * s
            bits.extend(placed(place, (c, d, 0), (-d, c, 0), (0, 0, s * 0.5), color))
        for age, life, place, _, size, color in self._puffs:
            t = age / life
            s = size * (0.6 + 1.3 * t)
            puffs.extend(placed(place, (s, 0, 0), (0, s, 0), (0, 0, s), color, 0.60 * (1 - t)))
        self._bit.draw_at(bits)
        caps: dict[str, array] = {}
        for age, _, place, _, outfit, way in self._hats:
            a = age * 11 if place.y > 0.05 else 0.0
            up = Vector3(math.sin(a) * way.x, math.cos(a), math.sin(a) * way.z)
            side = way.cross(Vector3(0, 1, 0))
            caps.setdefault(outfit, array("f")).extend(placed(place - up * 0.2, side.cross(up) * -1, up, side))
        for outfit, data in caps.items():
            mesh = self._figures.cap(outfit)
            if mesh:
                mesh.draw_at(data)
        self._stage.translucent()
        self._puff.draw_at(puffs)
        self._star.draw_at(stars)
        self._stage.opaque()
