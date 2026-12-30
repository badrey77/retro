"""Those in front of the drummer: the band from behind, and everybody who came to hear it."""
from __future__ import annotations

import math

import numpy as np

from .mesh import MeshBuilder
from .stage import Mesh, Stage, placed, rod, turned

FLOOR = -0.45        # the drums stand on a riser
PIT = -1.70


class Figure:
    """Somebody on stage, made of rods and balls. Without a heading they face the crowd."""

    def __init__(self, place, heading: float, role: str, coat, legs, hair, phase: float) -> None:
        self.place, self.heading, self.role = place, heading, role
        self.coat, self.legs, self.hair, self.phase = coat, legs, hair, phase

    def add(self, rods: list, balls: list, boxes: list, beat: float, energy: float, is_active: bool) -> None:
        turn = self.heading + 0.16 * math.sin(beat * math.pi / 8 + self.phase)
        s, c = math.sin(turn), math.cos(turn)
        x0, y0, z0 = self.place
        x0 += 0.12 * math.sin(beat * math.pi / 4 + self.phase)

        def at(right: float, up: float, ahead: float) -> tuple[float, float, float]:
            return x0 + right * c + ahead * s, y0 + up, z0 + right * s - ahead * c

        nod = 0.5 - 0.5 * math.cos(beat * math.tau)
        power = (0.4 + 0.6 * energy) * (1.0 if is_active else 0.45)
        dip = 0.05 * nod * power
        lean = 0.10 * power * nod + (0.06 if self.role != "singer" else 0.0)
        hip, chest, neck = at(0, 0.94 - dip, 0), at(0, 1.30 - dip, lean * 0.7), at(0, 1.50 - dip, lean)
        for side in (-1, 1):
            foot = at(side * 0.20, 0.05, 0.10 * side)
            knee = at(side * 0.17, 0.50 - dip * 0.6, 0.06 + 0.10 * nod * power)
            rods += [rod(at(side * 0.09, 0.94 - dip, 0), knee, 0.082, self.legs), rod(knee, foot, 0.062, self.legs)]
            balls += [placed(knee, 0.066, self.legs), turned(foot, (s, 0, -c), (0.055, 0.14, 0.055), (22, 22, 26))]
        rods += [rod(hip, chest, 0.145, self.coat), rod(chest, neck, 0.105, self.coat)]
        balls += [placed(hip, 0.148, self.legs), placed(chest, (0.20, 0.16, 0.17), self.coat), placed(neck, 0.075, (216, 160, 126))]
        head = at(0, 1.67 - dip - 0.03 * nod * power, lean + 0.02 + 0.05 * nod * power)
        balls += [placed(head, (0.095, 0.125, 0.105), (216, 160, 126)), placed(at(0, 1.70 - dip - 0.03 * nod * power, lean - 0.015), (0.115, 0.125, 0.12), self.hair),
                  placed(at(0, 1.56 - dip, lean - 0.06 - 0.03 * nod), (0.10, 0.15, 0.07), self.hair)]
        shoulders = {side: at(side * 0.20, 1.43 - dip, lean * 0.9) for side in (-1, 1)}
        hands = self._hands(at, beat, dip, power, is_active, rods, balls, boxes)
        for side in (-1, 1):
            shoulder, hand = shoulders[side], hands[side]
            middle = [(a + b) / 2 for a, b in zip(shoulder, hand)]
            out = at(side * 0.5, 0.75, -0.25)
            way = [o - m for o, m in zip(out, middle)]
            long = math.sqrt(sum(w * w for w in way)) or 1
            span = math.dist(shoulder, hand)
            bend = math.sqrt(max(0.0, 0.29 ** 2 - (span / 2) ** 2))
            elbow = tuple(m + w / long * bend for m, w in zip(middle, way))
            rods += [rod(shoulder, elbow, 0.052, self.coat), rod(elbow, hand, 0.040, (216, 160, 126))]
            balls += [placed(shoulder, 0.068, self.coat), placed(elbow, 0.051, self.coat), placed(hand, 0.048, (216, 160, 126))]

    def _hands(self, at, beat, dip, power, is_active, rods, balls, boxes) -> dict:
        if self.role == "singer":
            stand = at(0.03, 0.0, 0.34)
            mouth = at(0.02, 1.60 - dip, 0.24)
            rods += [rod(stand, mouth, 0.012, (150, 154, 164)), rod(stand, (stand[0], stand[1] + 0.03, stand[2]), 0.14, (40, 40, 46))]
            balls.append(placed(mouth, 0.038, (60, 60, 68)))
            up = max(0.0, math.sin(beat * math.pi / 8)) * power
            return {-1: at(-0.02, 1.42 - dip, 0.26), 1: at(0.30 + 0.12 * up, 1.25 + 0.65 * up, 0.24)}
        if self.role == "keys":
            boxes.append(self._slab(at, (0.0, 0.92, 0.42), (0.60, 0.05, 0.16), (30, 30, 36)))
            boxes.append(self._slab(at, (0.0, 0.972, 0.40), (0.56, 0.006, 0.09), (236, 234, 226)))
            for side in (-1, 1):
                rods.append(rod(at(side * 0.45, 0, 0.42), at(-side * 0.35, 0.92, 0.42), 0.016, (120, 124, 134)))
            return {side: at(side * (0.24 + 0.08 * math.sin(beat * math.pi + side)), 1.0 + 0.03 * math.sin(beat * math.tau + side), 0.36) for side in (-1, 1)}
        # a guitar or a bass: the neck points to their left
        long = 0.80 if self.role == "bass" else 0.66
        body, rise = at(0.10, 0.98 - dip, 0.20), 0.30 + 0.10 * power * math.sin(beat * math.pi / 4)
        head = at(0.10 - long, 0.98 - dip + long * rise, 0.26)
        ahead = at(0, 0, 1)[0] - at(0, 0, 0)[0], 0.12, at(0, 0, 1)[2] - at(0, 0, 0)[2]
        color = (214, 44, 48) if self.role == "guitar" else (40, 92, 190)
        balls += [turned(body, ahead, (0.19, 0.035, 0.16), color), turned(at(0.24, 0.93 - dip, 0.19), ahead, (0.17, 0.035, 0.17), color)]
        rods += [rod(body, head, 0.021, (120, 80, 48)), rod(at(0.24, 0.93 - dip, 0.16), at(-0.17, 1.44 - dip, 0.02), 0.016, (30, 26, 26))]
        balls.append(turned(head, ahead, (0.05, 0.02, 0.05), color))
        slide = 0.62 + 0.18 * math.sin(beat * math.pi / 4 + self.phase)
        strum = 0.07 * math.sin(beat * math.tau * 2) * (1 if is_active else 0)
        return {-1: tuple(b + (h - b) * slide for b, h in zip(body, head)), 1: at(0.17, 1.02 - dip + strum, 0.25)}

    def _slab(self, at, centre, half, color) -> tuple:
        zero = at(0, 0, 0)
        r, f = (tuple(a - b for a, b in zip(at(*way), zero)) for way in ((1, 0, 0), (0, 0, 1)))
        x, y, z = (2 * h for h in half)
        return (*(v * x for v in r), 0, y, 0, *(v * z for v in f), *at(*centre), *(c / 255 for c in color), 1.0)


BAND = (Figure((-0.35, FLOOR, -4.7), 0.0, "singer", (28, 28, 36), (30, 34, 60), (232, 190, 96), 0.0),
        Figure((-2.75, FLOOR, -3.7), 0.35, "guitar", (122, 24, 34), (26, 26, 32), (36, 24, 20), 1.0),
        Figure((2.75, FLOOR, -3.9), -0.35, "bass", (222, 220, 212), (34, 40, 66), (128, 52, 24), 2.2),
        Figure((4.30, FLOOR, -2.7), -1.25, "keys", (46, 58, 66), (24, 24, 28), (20, 18, 22), 3.1))


class Crowd:
    COUNT = 620

    def __init__(self, stage: Stage) -> None:
        rng, n = np.random.default_rng(12), self.COUNT
        body, head, arm = MeshBuilder(), MeshBuilder(), MeshBuilder()
        white = (255, 255, 255)
        body.lathe([(0.16, 0.0, white), (0.23, 1.15, white), (0.20, 1.36, white), (0.07, 1.46, white)], 8, 1.0, shine=0.05)
        head.ball(white, 1.0, shine=0.1, detail=5)
        arm.lathe([(0.055, 0.0, white), (0.035, 0.62, white), (0.05, 0.66, white), (0.0, 0.76, white)], 6, 1.0, shine=0.05)
        self._body, self._head, self._arm = (Mesh(stage, m) for m in (body, head, arm))
        light = MeshBuilder()
        light.ball((700, 700, 700), 1.0, 1.0, detail=4)
        self._light = Mesh(stage, light)
        z = -8.1 - 19 * rng.random(n) ** 1.25
        self.x, self.z = rng.uniform(-1, 1, n) * (3.4 - z * 0.52), z
        self.size, self.phase = rng.uniform(0.90, 1.10, n), rng.normal(0, 0.055, n)
        self.mood, self.lean = rng.random(n), rng.uniform(-0.25, 0.25, (n, 2))
        shade = rng.uniform(0.10, 0.42, (n, 1))
        self.coat = np.hstack((shade * rng.uniform(0.6, 1.3, (n, 3)), np.ones((n, 1))))
        self.skin = np.hstack((np.array([[0.72, 0.52, 0.42]]) * rng.uniform(0.45, 1.15, (n, 1)), np.ones((n, 1))))

    def draw(self, beat: float, joy: float) -> None:
        """joy: from 0, nobody moves, to 1, everybody jumps."""
        n = self.COUNT
        moves = np.clip((joy * 1.35 - self.mood) * 4, 0, 1)
        hop = np.abs(np.sin((beat + self.phase) * math.pi)) * moves * (0.05 + 0.20 * joy)
        sway = 0.06 * np.sin((beat / 2 + self.phase) * math.pi) * (0.3 + joy)
        rows = np.zeros((n, 16), "f4")
        rows[:, 0] = rows[:, 4] = rows[:, 8] = self.size
        rows[:, 9], rows[:, 10], rows[:, 11] = self.x, PIT + hop, self.z
        rows[:, 3], rows[:, 12:] = sway, self.coat
        self._body.draw(rows)
        heads = rows.copy()
        heads[:, :9] = 0
        heads[:, 0] = heads[:, 8] = 0.105
        heads[:, 4] = 0.135
        heads[:, 9] += sway * 1.6
        heads[:, 10] += 1.60 * self.size
        heads[:, 12:] = self.skin
        self._head.draw(heads)
        raised = np.clip((joy * 1.15 - self.mood) * 5, 0, 1)
        for side in (-1, 1):
            up = raised > (0.05 if side == 1 else 0.6)
            clap = 0.22 * np.sin((beat + self.phase) * math.pi * 2) * side
            way = np.stack((side * 0.12 + self.lean[:, 0] + clap, np.full(n, 1.0), 0.10 + self.lean[:, 1]), 1)
            way /= np.linalg.norm(way, axis=1, keepdims=True)
            arms = np.zeros((n, 16), "f4")
            arms[:, 0:3] = np.cross(way, (0, 0, 1))
            arms[:, 3:6] = way * (0.6 + 0.4 * raised[:, None])
            arms[:, 6:9] = np.cross(arms[:, 0:3], way)
            arms[:, 9], arms[:, 10], arms[:, 11] = self.x + sway + side * 0.20, PIT + hop + 1.36 * self.size, self.z
            arms[:, 12:] = self.skin
            self._arm.draw(arms[up])

    def draw_lights(self, beat: float, share: float) -> None:
        """Telephones held up."""
        chosen = np.flatnonzero((self.mood * 7.3) % 1 < share)
        self._light.draw([placed((self.x[i] + 0.2 + 0.10 * math.sin(beat * math.pi / 2 + self.phase[i] * 9), PIT + 2.1 * self.size[i], self.z[i]), 0.030, (190, 215, 255), 0.8) for i in chosen])
