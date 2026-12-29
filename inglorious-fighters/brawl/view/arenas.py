"""All places except the temple, and the way to get one of them."""
from __future__ import annotations

import math
from array import array
from functools import partial
from random import Random

import pygame
from pygame import Surface, Vector3

from ..places import BEACH, GARDEN, HALL, HARBOUR, ROOFTOP, TEMPLE, Place
from ..ui import font
from .arena import GROUND, Arena, Spot, Temple, Weather, at, shaded
from .light import Light
from .mesh import MeshBuilder
from .stage import Mesh, Stage, placed

WHITE, BLACK = (240, 240, 238), (30, 30, 38)


class Sign:
    """Writing that hangs somewhere around the ring and faces it."""

    def __init__(self, stage: Stage, text: str, color, back=None, angle: float = 0.0, distance: float = 15.0, y: float = 3.0, height: float = 1.0, turn: float = 0.0, flicker: float = 0.0) -> None:
        face = font(96, True).render(text, True, color)
        image = Surface((face.get_width() + 60, face.get_height() + 24), pygame.SRCALPHA)
        if back:
            image.fill(back)
            pygame.draw.rect(image, color, image.get_rect().inflate(-10, -10), 5)
        image.blit(face, (30, 12))
        self._texture, self._stage, self._flicker = stage.texture(image), stage, flicker
        x, z = at(angle, distance)
        way = angle + turn
        self._across = Vector3(-math.sin(way), 0, math.cos(way)) * height * image.get_width() / image.get_height()
        self._up = Vector3(0, height, 0)
        self._corner = Vector3(x, y, z) - self._across / 2

    def draw(self, time: float) -> None:
        dim = self._flicker and math.sin(time * 23) * math.sin(time * 3.1 + self._flicker) > 0.62
        self._stage.draw_picture(self._texture, self._corner, self._across, self._up, 0.35 if dim else 1.0)


class WithSigns(Arena):
    signs: list = []

    def draw_moving(self, time: float) -> None:
        self.stage.translucent()
        for sign in self.signs:
            sign.draw(time)
        self.stage.opaque()


def ground(m: MeshBuilder, r: Random, color, reach: float, rings: int = 4, sides: int = 20, y: float = GROUND, spread: int = 6) -> None:
    """Flat, in patches of slightly different colours."""
    edges = [reach * (i / rings) ** 0.8 for i in range(rings + 1)]
    for i in range(sides):
        a, b = i * math.tau / sides, (i + 1) * math.tau / sides
        for inner, outer in zip(edges, edges[1:]):
            m.face([(d * math.cos(w), y, d * math.sin(w)) for d, w in ((inner, a), (outer, a), (outer, b), (inner, b))], shaded(color, r.randint(-spread, spread)))


# --- the roof of a high building, at night ---

class Rooftop(WithSigns):
    light = Light(((8, 10, 30), (36, 28, 74), (126, 62, 112)), (58, 38, 78), 0.60, (0.62, 0.72, 1.06), (-0.40, 0.72, 0.46), (30.0, 260.0), 0.25, 0.7, 0.8)
    TILES = (92, 96, 112), (82, 86, 102)
    BORDER, CIRCLE, SIDE, FOOT = (236, 190, 52), (236, 72, 148), (70, 72, 86), (52, 54, 66)
    NEON = (255, 70, 150), (60, 220, 255), (255, 190, 60), (130, 255, 140), (190, 110, 255)

    def build(self, near: MeshBuilder, far: MeshBuilder) -> None:
        r = Random(4)
        half = 12.6
        near.box((-half, GROUND - 0.4, -half), (half, GROUND, half), (62, 64, 78))
        for quarter in range(4):
            wall = Spot(near, quarter * math.pi / 2, half)
            wall.box((-0.35, 0, -half), (0, 0.75, half), (84, 84, 100))
            wall.box((-0.42, 0.75, -half), (0.07, 0.86, half), (110, 108, 124))
            wall.box((-0.44, 0.88, -half + 0.5), (-0.40, 0.93, half - 0.5), self.NEON[quarter], glow=1)      # a line of light
        for angle, turn in ((0.62, 0.2), (2.45, -0.1), (3.9, 0.3), (5.3, 0.0)):
            unit = Spot(near, angle, 13.2, turn=turn)
            unit.box((-0.9, 0, -1.2), (0.9, 1.2, 1.2), (132, 136, 148))
            unit.box((-0.94, 0.25, -0.95), (-0.88, 0.95, 0.95), (60, 62, 74))
            unit.cone((0, 1.2, 0), (0, 1.34, 0), 0.62, 0.62, (74, 76, 88), 10)
        tower = Spot(near, 1.15, 14.6)      # the water tank
        for x in (-0.9, 0.9):
            for z in (-0.9, 0.9):
                tower.cone((x, 0, z), (x * 0.8, 2.6, z * 0.8), 0.09, 0.09, (72, 66, 70), 5)
        tower.cone((0, 2.6, 0), (0, 4.9, 0), 1.35, 1.30, (126, 88, 68), 12)
        tower.cone((0, 4.9, 0), (0, 5.7, 0), 1.48, 0.05, (72, 70, 82), 12)
        hut = Spot(near, 4.55, 14.8)        # the way down
        hut.box((-1.4, 0, -1.7), (1.4, 2.7, 1.7), (104, 100, 116))
        hut.box((-1.46, 0, -0.5), (-1.40, 2.0, 0.5), (56, 72, 96))
        hut.box((-1.62, 2.12, -0.4), (-1.40, 2.26, 0.4), (255, 220, 150), glow=1)
        mast = Spot(near, 2.0, 14.4)
        mast.cone((0, 0, 0), (0, 7.5, 0), 0.10, 0.03, (150, 150, 162), 5)
        mast.blob((0, 7.55, 0), 0.13, (255, 60, 60), 0, glow=1)
        for i in range(4):      # strings of lamps from corner to corner
            a, b = (Vector3(11.8 * math.cos((i + k + 0.5) * math.pi / 2) * 1.35, GROUND + 3.4, 11.8 * math.sin((i + k + 0.5) * math.pi / 2) * 1.35) for k in (0, 1))
            near.cone((a.x, GROUND, a.z), a, 0.07, 0.06, (90, 90, 104), 0, 5)
            last = a
            for n in range(1, 15):
                t = n / 14
                p = a.lerp(b, t) - Vector3(0, 1.1 * 4 * t * (1 - t), 0)
                near.cone(last, p, 0.012, 0.012, BLACK, 0, 3)
                if n < 14:
                    near.blob(p - Vector3(0, 0.09, 0), 0.085, self.NEON[n % 5] if n % 2 else (255, 226, 170), 0, 1, 0)
                last = p
        self._city(far, r)

    def _city(self, m: MeshBuilder, r: Random) -> None:
        for distance, count, low, high in ((30, 13, -16, 4), (54, 18, -10, 22), (92, 24, 0, 44), (150, 30, 6, 60)):
            for i in range(count):
                angle = (i + r.uniform(-0.25, 0.25)) * math.tau / count
                wide = distance * math.tau / count * r.uniform(0.30, 0.42)
                top = r.uniform(low, high)
                house = Spot(m, angle, distance, 0)
                tone = shaded((44, 44, 70), r.randint(-10, 12))
                house.box((0, -70, -wide), (wide * 1.6, top, wide), tone)
                if r.random() < 0.4:
                    house.box((wide * 0.4, top, -wide * 0.5), (wide * 1.2, top + wide * 0.4, wide * 0.5), shaded(tone, 8))
                if r.random() < 0.3:
                    house.cone((wide * 0.8, top, 0), (wide * 0.8, top + wide * 1.2, 0), 0.3, 0.05, tone, 4)
                    house.blob((wide * 0.8, top + wide * 1.2, 0), 0.35, (255, 70, 70), 0, glow=1)
                columns = 5 if distance < 60 else 4
                step = 2 * wide / columns
                rise = step * 0.9
                light = r.choice(((255, 214, 140), (255, 236, 196), (170, 214, 255)))
                for c in range(columns):
                    for n in range(int(min(12, (top + 26) / rise))):
                        if r.random() < 0.42:
                            z, y = -wide + (c + 0.22) * step, top - (n + 0.85) * rise
                            house.front(z, y, z + step * 0.56, y + rise * 0.5, -0.06, shaded(light, r.randint(-60, 0)), 0.9)
                if r.random() < 0.35:
                    house.box((-0.2, top - rise * 0.10, -wide), (0, top + 0.12 * rise, wide), r.choice(self.NEON), glow=0.9)

    def furnish(self) -> None:
        sign = partial(Sign, self.stage)
        self.signs = [sign("OPEN ALL NIGHT", (255, 80, 160), (30, 14, 40, 235), -1.32, 27, 2.5, 3.4), sign("NOODLES", (90, 226, 255), (14, 24, 44, 235), -1.95, 26, 0.6, 3.2, flicker=1.0),
                      sign("HOTEL", (255, 200, 80), (40, 22, 20, 235), 1.72, 27, 3.0, 3.6), sign("KARAOKE", (150, 255, 150), (14, 36, 28, 235), 0.10, 27, 2.0, 3.2, flicker=2.4),
                      sign("LOST & FOUND TEETH", (200, 130, 255), (30, 18, 46, 235), 3.1, 27, 2.0, 2.8)]


# --- a full hall on a Saturday evening ---

class Hall(WithSigns):
    light = Light(((14, 12, 20), (18, 15, 24), (22, 18, 28)), (24, 18, 26), 0.50, (1.16, 1.06, 0.92), (-0.16, 0.95, 0.26), (16.0, 60.0), 0.0, 0.0)
    TILES = (152, 160, 180), (143, 151, 172)
    BORDER, CIRCLE, SIDE, FOOT = (196, 44, 52), (44, 84, 176), (36, 58, 128), (26, 30, 44)
    SHIRTS = (196, 60, 58), (62, 104, 180), (226, 190, 84), (88, 150, 96), (232, 230, 224), (120, 78, 150), (70, 72, 88), (222, 130, 66)
    SKINS = (236, 190, 156), (206, 152, 114), (148, 98, 70), (110, 74, 54)
    GROUPS = 7
    WALL = 19.5

    def build(self, near: MeshBuilder, far: MeshBuilder) -> None:
        r, w = Random(6), self.WALL
        for i in range(12):
            for k in range(12):
                x, z = -12 + i * 2, -12 + k * 2
                near.face([(x, GROUND, z), (x + 2, GROUND, z), (x + 2, GROUND, z + 2), (x, GROUND, z + 2)], shaded((122, 82, 54), r.randint(-9, 9)))
        far.face([(-w, 10.5, -w), (w, 10.5, -w), (w, 10.5, w), (-w, 10.5, w)], (38, 34, 46), inside=(0, 20, 0))
        for quarter in range(4):
            side = Spot(far, quarter * math.pi / 2, 0)
            side.front(-w, 0, w, 11.3, w, (70, 50, 60))
            for n in range(9):
                z = -w + (n + 0.5) * w * 2 / 9
                side.box((w - 0.3, 0, z - 0.25), (w, 11.3, z + 0.25), (88, 62, 70))
            for row in range(6):          # steps for the crowd
                side.box((11.0 + row * 1.15, 0, -11 - row * 1.15), (12.15 + row * 1.15, 0.05 + row * 0.42, 11 + row * 1.15), shaded((74, 62, 76), row * 3))
            side.box((10.5, 0, -10.5), (10.6, 0.95, 10.5), (52, 54, 74))       # barriers
            side.box((10.44, 0.95, -10.5), (10.66, 1.02, 10.5), (180, 184, 196))
        for k in (-1, 1):           # the frame with the lamps
            for span in (((-6, k * 4.2), (6, k * 4.2)), ((k * 4.2, -6), (k * 4.2, 6))):
                (x0, z0), (x1, z1) = span
                for y in (7.4, 7.9):
                    far.cone((x0, y, z0), (x1, y, z1), 0.05, 0.05, (120, 122, 136), 0, 4)
                for n in range(12):
                    t, u = n / 12, (n + 1) / 12
                    far.cone((x0 + (x1 - x0) * t, 7.4 if n % 2 else 7.9, z0 + (z1 - z0) * t), (x0 + (x1 - x0) * u, 7.9 if n % 2 else 7.4, z0 + (z1 - z0) * u), 0.025, 0.025, (104, 106, 120), 0, 4)
            for q in (-1, 1):
                far.cone((k * 4.2, 7.35, q * 4.2), (k * 4.0, 6.95, q * 4.0), 0.20, 0.34, BLACK, 0, 9)
                far.blob((k * 3.98, 6.93, q * 3.98), 0.26, (255, 246, 220), 0, 1, 1, 0.4)

    def furnish(self) -> None:
        r = Random(9)
        groups, arms = [MeshBuilder() for _ in range(self.GROUPS)], [MeshBuilder() for _ in range(self.GROUPS)]
        for quarter in range(4):
            for row in range(6):
                half = 10.4 + row * 1.15
                count = int(half * 2 / 0.92)
                for n in range(count):
                    if r.random() < 0.10:
                        continue
                    who = r.randrange(self.GROUPS)
                    seat = Spot(groups[who], quarter * math.pi / 2, 11.5 + row * 1.15, GROUND + 0.05 + row * 0.42)
                    self._guest(seat, Spot(arms[who], quarter * math.pi / 2, 11.5 + row * 1.15, GROUND + 0.05 + row * 0.42), r, -half + (n + 0.5) * 0.92 + r.uniform(-0.12, 0.12))
        self._groups, self._arms = [Mesh(self.stage, m) for m in groups], [Mesh(self.stage, m) for m in arms]
        self._joy, self._last = 0.0, 0.0
        cone = MeshBuilder()
        cone.cone((0, 0, 0), (0, 1, 0), 1.0, 0.10, (255, 244, 214), 0, 20, 1)
        self._beam = Mesh(self.stage, cone)
        sign = partial(Sign, self.stage)
        self.signs = [sign("SATURDAY FIGHTS", (255, 226, 120), (150, 28, 40, 255), -math.pi / 2, 19.0, 4.6, 2.1), sign("MAY THE WORST ONE WIN", (240, 240, 240), (34, 54, 120, 255), math.pi / 2, 19.0, 4.6, 1.8),
                      sign("PIES 2 FOR 1", (60, 34, 24), (244, 204, 110, 255), 0, 19.0, 4.6, 1.9), sign("NO REFUNDS", (255, 255, 255), (176, 40, 44, 255), math.pi, 19.0, 4.6, 1.9)]

    def _guest(self, s: Spot, arms: Spot, r: Random, z: float) -> None:
        shirt, skin, big = r.choice(self.SHIRTS), r.choice(self.SKINS), r.uniform(0.9, 1.12)
        shirt = shaded(shirt, r.randint(-14, 14))
        s.box((-0.13, 0.45 * big, z - 0.23 * big), (0.15, 1.18 * big, z + 0.23 * big), shirt, narrower=0.03)
        s.box((-0.13, 0, z - 0.20), (0.13, 0.46 * big, z + 0.20), shaded((52, 54, 72), r.randint(-12, 12)))
        s.blob((-0.01, 1.35 * big, z), 0.145, skin, 1, 1.15)
        hair = r.random()
        if hair < 0.75:
            s.blob((0.035, 1.41 * big, z), 0.150, r.choice(((44, 34, 32), (92, 58, 36), (206, 168, 96), (150, 150, 156))), 0, 1.0)
        elif hair < 0.9:
            s.box((-0.17, 1.42 * big, z - 0.14), (0.14, 1.53 * big, z + 0.14), r.choice(self.SHIRTS))
        for side in (-1, 1):
            high = r.random() < 0.5
            hand = (-0.12, (1.72 if high else 1.0) * big, z + side * (0.30 if high else 0.10))
            arms.cone((0, 1.08 * big, z + side * 0.24 * big), hand, 0.06, 0.05, shirt, 4)
            arms.blob(hand, 0.07, skin, 0)

    def excite(self, strength: float) -> None:
        self._joy = min(1.8, max(self._joy, strength))

    def draw_moving(self, time: float) -> None:
        dt, self._last = min(0.1, max(0.0, time - self._last)), time
        self._joy *= math.exp(-0.9 * dt)
        for i, (body, arms) in enumerate(zip(self._groups, self._arms)):
            wave = abs(math.sin(time * (2.0 + 0.23 * i) * (1 + 0.9 * min(1, self._joy)) + i * 1.9))
            high = wave * (0.03 + 0.16 * self._joy)
            body.draw_at(array("f", placed((0, high, 0))))
            arms.draw_at(array("f", placed((0, high * 1.7 - 0.04, 0))))
        super().draw_moving(time)
        self.stage.translucent()
        beams = array("f")
        for k in (-1, 1):
            for q in (-1, 1):
                top, foot = Vector3(k * 3.98, 6.9, q * 3.98), Vector3(k * 0.6 + 0.7 * math.sin(time * 0.3 + k), 0, q * 0.6 + 0.7 * math.cos(time * 0.27 + q))
                beams.extend(placed(foot, (2.5, 0, 0), tuple(top - foot), (0, 0, 2.5), opacity=0.035))
        self._beam.draw_at(beams)
        self.stage.opaque()


# --- a harbour in the far north, a winter evening ---

class Harbour(Arena):
    light = Light(((14, 26, 62), (46, 92, 134), (164, 186, 206)), (142, 168, 192), 0.62, (0.86, 0.92, 1.08), (-0.55, 0.52, 0.50), (34.0, 330.0), 0.25, 0.35, 0.7, 0.75)
    TILES = (150, 164, 180), (138, 152, 170)
    BORDER, CIRCLE, SIDE, FOOT = (238, 192, 48), (214, 76, 56), (92, 102, 118), (222, 232, 242)
    SNOW, ICE = (222, 232, 244), (150, 190, 212)

    def _border(self, m: MeshBuilder, inner: float) -> None:
        """Black and yellow, as on a loading ramp."""
        super()._border(m, inner)
        n = 16
        step = 2 * self.ring / n
        for quarter in range(4):
            side = Spot(m, quarter * math.pi / 2, 0, 0.002)
            for i in range(n):
                z = -self.ring + i * step
                m.face([side(inner, 0, z), side(self.ring, 0, z + step * 0.3), side(self.ring, 0, min(self.ring, z + step * 0.8)), side(inner, 0, z + step * 0.5)], (40, 42, 50))

    def build(self, near: MeshBuilder, far: MeshBuilder) -> None:
        r = Random(14)
        ground(near, r, self.SNOW, 17, spread=5)
        far.disc(self.ICE, centre=(0, GROUND - 0.6, 0), radius=600, sides=32)
        for _ in range(46):             # floes
            x, z = at(r.uniform(0, math.tau), r.uniform(20, 120))
            size, turn = r.uniform(2, 8), r.uniform(0, 1)
            far.face([(x + size * r.uniform(0.7, 1.1) * math.cos(turn + k * math.tau / 6), GROUND - 0.55, z + size * r.uniform(0.7, 1.1) * math.sin(turn + k * math.tau / 6)) for k in range(6)], shaded((206, 226, 238), r.randint(-10, 10)))
        self._ship(far, -1.62)
        self._crane(far, 0.45)
        colors = (178, 64, 52), (52, 104, 146), (216, 156, 56), (76, 128, 104), (130, 84, 128)
        for angle, boxes in ((2.5, ((0, 0), (2.6, 0), (1.3, 1))), (3.05, ((0, 0), (2.6, 0), (0, 1), (2.6, 1), (1.2, 2))), (5.55, ((0, 0), (-2.6, 0), (0, 1))), (1.45, ((0, 0), (2.7, 0)))):
            for z, level in boxes:
                stack = Spot(near, angle, 13.4)
                color, y = r.choice(colors), level * 2.4
                stack.box((0, y, z - 1.22), (5.8, y + 2.36, z + 1.22), color)
                for n in range(7):
                    stack.box((-0.06, y + 0.1, z - 1.12 + n * 0.34), (0, y + 2.26, z - 0.98 + n * 0.34), shaded(color, -22))
                stack.box((-0.05, y + 2.36, z - 1.27), (5.85, y + 2.50, z + 1.27), self.SNOW, narrower=0.10)
        for angle in (0.95, 2.05, 3.75, 5.0):
            lamp = Spot(near, angle, 11.8)
            lamp.cone((0, 0, 0), (0, 4.6, 0), 0.10, 0.07, (70, 78, 92), 6)
            lamp.box((-0.9, 4.55, -0.09), (0.05, 4.66, 0.09), (70, 78, 92))
            lamp.box((-0.95, 4.42, -0.16), (-0.45, 4.55, 0.16), (255, 226, 160), glow=1)
        for i in range(12):
            angle = r.uniform(0, math.tau)
            heap = Spot(near, angle, r.uniform(12.2, 16.2))
            heap.blob((0, 0, 0), r.uniform(0.5, 1.2), shaded(self.SNOW, r.randint(-6, 6)), 1, 0.5)
        for angle in (4.1, 4.5, 5.0, 5.35):
            post = Spot(near, angle, 16.0)
            post.cone((0, 0, 0), (0, 0.55, 0), 0.24, 0.20, (52, 56, 68), 8)
            post.cone((0, 0.55, 0), (0, 0.70, 0), 0.32, 0.30, self.SNOW, 8)
        self._peaks(far, r, ((420, 92, 15, (84, 104, 134)), (240, 40, 16, (96, 118, 146))), 0.55)

    @staticmethod
    def _ship(m: MeshBuilder, angle: float) -> None:
        """An icebreaker, frozen in."""
        s = Spot(m, angle, 34, GROUND - 0.6)
        red, dark, white = (186, 56, 46), (46, 50, 64), (232, 234, 236)

        def ring(y: float, half: float, wide: float, bow: float) -> list:
            return [s(x, y, z) for x, z in ((-wide, -half), (-wide, half * 0.66), (0, half + bow), (wide, half * 0.66), (wide, -half))]

        m.prism(ring(-1, 15, 3.0, -1.0), ring(1.6, 16, 4.0, 1.5), dark)
        m.prism(ring(1.6, 16, 4.0, 1.5), ring(5.2, 17, 4.6, 5.0), red)
        s.box((-4.3, 5.2, -14), (4.3, 5.6, 9), (120, 128, 138))
        s.box((-3.6, 5.6, -11), (3.6, 8.6, 1), white)
        s.box((-3.2, 8.6, -9), (3.2, 11.2, -1), white)
        s.box((-3.8, 11.2, -8), (3.8, 13.4, -2), white)
        s.box((-3.86, 11.9, -7.4), (-3.78, 12.9, -2.6), (255, 220, 140), glow=0.8)
        for n in range(9):
            for y in (6.9, 9.6):
                if y < 9 or 1 < n < 8:
                    s.front(-10.4 + n * 1.25, y, -9.8 + n * 1.25, y + 0.62, -3.66 if y < 9 else -3.26, (255, 214, 130), 0.9)
        s.cone((0, 11.2, -9.4), (0, 15.8, -10.0), 1.5, 1.3, (232, 176, 52), 10)
        s.cone((0, 14.4, -9.8), (0, 15.2, -9.92), 1.44, 1.42, dark, 10)
        s.cone((0, 13.4, -5), (0, 20, -5), 0.22, 0.08, white, 5)
        s.blob((0, 20, -5), 0.3, (255, 70, 60), 0, glow=1)
        s.cone((0, 5.4, 6), (0, 13, 12), 0.35, 0.18, (232, 176, 52), 5)

    @staticmethod
    def _crane(m: MeshBuilder, angle: float) -> None:
        s, yellow = Spot(m, angle, 27, GROUND), (222, 146, 48)
        for x in (-3, 3):
            for z in (-4, 4):
                s.cone((x, -1, z), (x * 0.6, 15, z * 0.5), 0.40, 0.30, yellow, 4)
        s.box((-2.4, 15, -2.6), (2.4, 18.4, 2.6), yellow)
        s.box((-2.46, 16, 0.4), (-2.40, 17.8, 2.2), (170, 214, 236), glow=0.4)
        s.cone((0, 18, 0), (-15, 29, 0), 0.6, 0.25, yellow, 4)
        s.cone((0, 18, 0), (6, 22, 0), 0.6, 0.5, yellow, 4)
        s.box((4.6, 19.5, -1.2), (7.2, 22, 1.2), (70, 74, 88))
        s.cone((-15, 29, 0), (6, 22, 0), 0.06, 0.06, BLACK, 3)
        s.cone((-15, 29, 0), (-15, 13, 0), 0.05, 0.05, BLACK, 3)
        s.box((-15.5, 12, -0.5), (-14.5, 13, 0.5), (70, 74, 88))

    def furnish(self) -> None:
        self.weather = Weather(self.stage, ((255, 255, 255), (232, 242, 255)), 210, 0.026, 0.85, 0.7, 0.6)


# --- a beach in the south, around noon ---

class Beach(Arena):
    light = Light(((30, 104, 206), (96, 172, 232), (206, 234, 244)), (190, 224, 238), 0.58, (1.16, 1.10, 0.94), (-0.42, 0.80, 0.42), (60.0, 520.0), 0.9, 1.0)
    TILES = (206, 162, 108), (194, 148, 96)
    BORDER, CIRCLE, SIDE, FOOT = (246, 240, 226), (232, 92, 72), (150, 108, 70), (120, 86, 58)
    SAND, SEA = (240, 218, 168), (36, 168, 190)
    TILES_ACROSS = 14

    def tile(self, i: int, k: int) -> tuple:
        """Planks along one side."""
        return shaded(self.TILES[k % 2], (i * 7 + k * 5) % 13 - 6)

    def build(self, near: MeshBuilder, far: MeshBuilder) -> None:
        r = Random(21)
        ground(near, r, self.SAND, 19, 5, spread=5)
        far.disc(self.SEA, centre=(0, GROUND - 0.75, 0), radius=850, sides=40)
        far.face([(-300, GROUND - 0.01, 8.0), (300, GROUND - 0.01, 8.0), (300, GROUND + 6, 90), (-300, GROUND + 6, 90)], shaded(self.SAND, -8))      # the land behind
        for radius, color in ((40, (92, 206, 208)), (27, (150, 226, 214)), (21.5, (206, 236, 216))):
            far.disc(color, centre=(0, GROUND - 0.70 + (40 - radius) * 0.002, 0), radius=radius, sides=36)
        for angle, distance in ((0.35, 12.6), (0.85, 15.5), (1.30, 12.9), (1.95, 15.4), (2.45, 12.4), (2.9, 15.0), (3.55, 13.4), (5.95, 14.6)):
            self._palm(near, r, angle, distance)
        for x, z in ((r.uniform(-90, 90), r.uniform(26, 80)) for _ in range(34)):
            self._palm(far, r, math.atan2(z, x), math.hypot(x, z), GROUND + (z - 8) * 0.073)
        self._hut(near, 1.62, 15.6)
        self._hut(near, 0.60, 18.0)
        for angle, color in ((2.15, (232, 84, 72)), (3.2, (250, 200, 70)), (5.75, (70, 160, 214))):
            shade = Spot(near, angle, 11.6)
            shade.cone((0, 0, 0), (0.15, 2.3, 0), 0.04, 0.04, WHITE, 5)
            for i in range(8):
                a, b = i * math.tau / 8, (i + 1) * math.tau / 8
                near.face([shade(0.15, 2.5, 0), shade(0.15 + 1.35 * math.cos(a), 2.0, 1.35 * math.sin(a)), shade(0.15 + 1.35 * math.cos(b), 2.0, 1.35 * math.sin(b))], color if i % 2 else WHITE)
            shade.box((-0.4, 0.02, 0.9), (1.5, 0.06, 1.7), shaded(color, 20))
        for n, color in enumerate(((240, 96, 90), (70, 190, 200), (250, 206, 84))):
            board = Spot(near, 1.30 + n * 0.055, 14.2)
            near.prism([board(0, y, z) for y, z in ((0, -0.16), (0.7, -0.27), (1.6, -0.25), (2.3, 0), (1.6, 0.25), (0.7, 0.27), (0, 0.16))], [board(0.06, y, z) for y, z in ((0, -0.16), (0.7, -0.27), (1.6, -0.25), (2.3, 0), (1.6, 0.25), (0.7, 0.27), (0, 0.16))], color)
        for _ in range(16):
            stone = Spot(near, r.uniform(3.3, 6.1), r.uniform(15.5, 19.5))
            stone.blob((0, 0, 0), r.uniform(0.25, 0.8), shaded((150, 142, 136), r.randint(-14, 14)), 0, 0.7)
        hills = (180, 26, -2.05, 5), (240, 44, -1.35, 6), (300, 34, -0.75, 5)
        for distance, high, angle, count in hills:          # islands
            for i in range(count):
                x, z = at(angle + i * 0.09, distance)
                far.blob((x, GROUND - 6, z), high * (1 - abs(i - count / 2) / count) * r.uniform(0.7, 1.0), shaded((86, 142, 96), r.randint(-10, 10)), squash=0.8)

    @staticmethod
    def _palm(m: MeshBuilder, r: Random, angle: float, distance: float, y: float = GROUND) -> None:
        s = Spot(m, angle, distance, y, r.uniform(0, math.tau))
        high, bend = r.uniform(3.8, 5.6), r.uniform(0.5, 1.5)
        last = (0, -0.2, 0)
        for i in range(1, 6):
            t = i / 5
            now = (bend * t * t, high * t, 0)
            s.cone(last, now, 0.20 - 0.09 * t + 0.03, 0.18 - 0.09 * t, shaded((156, 118, 80), 10 if i % 2 else -4), 6)
            last = now
        x, top, _ = last
        for i in range(8):
            a = (i + r.uniform(-0.2, 0.2)) * math.tau / 8
            long, c, sn = r.uniform(1.7, 2.3), math.cos(a), math.sin(a)
            green = shaded((74, 150, 74), r.randint(-16, 16))
            spine = [(x + long * t * c, top + 0.55 * t - 1.35 * t * t, long * t * sn) for t in (0, 0.35, 0.7, 1.0)]
            for (p, q), w0, w1 in zip(zip(spine, spine[1:]), (0.08, 0.34, 0.26), (0.34, 0.26, 0.02)):
                for side in (-1, 1):
                    m.face([s(*p), s(*q), s(q[0] - sn * w1 * side, q[1] - w1 * 0.7, q[2] + c * w1 * side), s(p[0] - sn * w0 * side, p[1] - w0 * 0.7, p[2] + c * w0 * side)], shaded(green, 8 * side))
        for i in range(3):
            s.blob((x + 0.16 * math.cos(i * 2.1), top - 0.14, 0.16 * math.sin(i * 2.1)), 0.12, (112, 76, 48), 0)

    @staticmethod
    def _hut(m: MeshBuilder, angle: float, distance: float) -> None:
        s, wood, straw = Spot(m, angle, distance), (150, 104, 66), (214, 178, 104)
        s.box((-1.3, 0, -2.0), (1.3, 1.05, 2.0), wood)
        s.box((-1.5, 1.05, -2.15), (1.4, 1.17, 2.15), (228, 196, 140))
        for x in (-1.2, 1.2):
            for z in (-1.9, 1.9):
                s.cone((x, 0, z), (x, 2.6, z), 0.07, 0.07, shaded(wood, -20), 5)
        for n in range(3):
            y, w = 2.45 + n * 0.42, 1.0 - n * 0.27
            m.prism([s(-2.1 * w, y, -2.8 * w), s(2.1 * w, y, -2.8 * w), s(2.1 * w, y, 2.8 * w), s(-2.1 * w, y, 2.8 * w)],
                    [s(-1.4 * w, y + 0.55, -2.0 * w), s(1.4 * w, y + 0.55, -2.0 * w), s(1.4 * w, y + 0.55, 2.0 * w), s(-1.4 * w, y + 0.55, 2.0 * w)], shaded(straw, -8 * n))
        for n, color in enumerate(((224, 74, 66), (250, 206, 84), (92, 184, 120), (240, 140, 60))):
            s.cone((-0.9, 1.17, -1.2 + n * 0.7), (-0.9, 1.45, -1.2 + n * 0.7), 0.07, 0.05, color, 6)

    def furnish(self) -> None:
        foam = MeshBuilder()
        for i in range(30):         # waves, seen from the ring
            a, b = math.pi + i * math.pi / 30, math.pi + (i + 1) * math.pi / 30
            foam.face([(math.cos(w) * d, 0, math.sin(w) * d) for d, w in ((1, a), (1.018, a), (1.018, b), (1, b))], (250, 254, 252), 0, 0.4)
        self._foam = Mesh(self.stage, foam)
        boat = MeshBuilder()
        boat.prism([(-1.6, 0, -0.45), (1.2, 0, -0.45), (2.2, 0, 0), (1.2, 0, 0.45), (-1.6, 0, 0.45)], [(-1.9, 0.9, -0.75), (1.5, 0.9, -0.75), (3.0, 1.1, 0), (1.5, 0.9, 0.75), (-1.9, 0.9, 0.75)], (226, 84, 66))
        boat.cone((0.2, 0.8, 0), (0.2, 6.2, 0), 0.06, 0.04, (120, 86, 58))
        for side in (-1, 1):
            boat.face([(0.1, 1.3, 0.02 * side), (-2.4, 1.4, 0.02 * side), (0.1, 6.0, 0.02 * side)], WHITE, inside=(0, 2, -side))
            boat.face([(0.35, 1.4, 0.02 * side), (2.7, 1.3, 0.02 * side), (0.35, 5.2, 0.02 * side)], (250, 206, 84), inside=(0, 2, -side))
        self._boat = Mesh(self.stage, boat)

    def draw_moving(self, time: float) -> None:
        self.stage.translucent()
        waves = array("f")
        for i in range(4):
            t = (time * 0.055 + i / 4) % 1
            d = 40 - 20.0 * t
            waves.extend(placed((0, GROUND - 0.58 + 0.02 * i, 0), (d, 0, 0), (0, 1, 0), (0, 0, d), opacity=0.75 * math.sin(math.pi * t)))
        self._foam.draw_at(waves)
        self.stage.opaque()
        boats = array("f")
        for start, distance, size in ((-1.9, 62, 1.6), (-1.1, 95, 2.0)):
            x, z = at(start + 0.004 * time % 1.2, distance)
            roll = math.sin(time * 1.1 + start) * 0.06
            boats.extend(placed((x, GROUND - 0.9, z), (size, size * roll * 0.5, 0), (0, size, size * roll), (0, -size * roll, size)))
        self._boat.draw_at(boats)


# --- behind a tea house, a misty morning ---

class Garden(Arena):
    light = Light(((92, 146, 150), (176, 208, 184), (246, 236, 196)), (206, 220, 188), 0.58, (1.08, 1.02, 0.82), (-0.50, 0.62, 0.58), (13.0, 75.0), 0.3, 0.8)
    TILES = (170, 172, 160), (158, 162, 150)
    BORDER, CIRCLE, SIDE, FOOT = (70, 96, 74), (150, 58, 50), (128, 130, 120), (92, 104, 86)
    WOOD, ROOF, PLASTER = (88, 54, 42), (66, 74, 84), (232, 224, 204)

    def tile(self, i: int, k: int) -> tuple:
        return shaded(self.TILES[(i + k) % 2], (i * 11 + k * 17) % 15 - 7)

    def build(self, near: MeshBuilder, far: MeshBuilder) -> None:
        r = Random(31)
        ground(near, r, (112, 142, 84), 30, 6, spread=7)
        far.disc((104, 134, 84), centre=(0, GROUND - 0.05, 0), radius=160, sides=24)
        self._tea_house(near, -math.pi / 2)
        self._moon_gate(near, 0.12)
        self._moon_gate(near, math.pi + 0.12)
        self._pond(near, r, 1.45)
        for ring_, count, mesh in ((13.8, 46, near), (16.8, 70, near), (21, 90, far), (27, 90, far)):
            for i in range(count):
                angle = (i + r.uniform(-0.4, 0.4)) * math.tau / count
                if any(abs((angle - a + math.pi) % math.tau - math.pi) < w for a, w in ((-math.pi / 2, 0.52), (0.12, 0.16), (math.pi + 0.12, 0.16), (1.45, 0.36 if ring_ < 15 else 0))):
                    continue
                self._bamboo(mesh, r, angle, ring_ + r.uniform(-1.2, 1.2), mesh is near)
        for angle in (0.72, 2.25, 3.85, 5.45):
            self._stone_lamp(near, angle)
        for i in range(26):
            stone = Spot(near, r.uniform(0, math.tau), r.uniform(9.2, 13))
            stone.blob((0, -0.02, 0), r.uniform(0.12, 0.34), shaded((142, 146, 136), r.randint(-14, 10)), 0, 0.6)

    def _bamboo(self, m: MeshBuilder, r: Random, angle: float, distance: float, is_near: bool) -> None:
        s = Spot(m, angle, distance)
        high, lean, z = r.uniform(5.5, 9.5), r.uniform(-0.7, 0.7), r.uniform(-0.5, 0.5)
        green = shaded(r.choice(((112, 158, 74), (92, 142, 70), (144, 172, 88))), r.randint(-12, 10))
        joints = 5 if is_near else 2
        for i in range(joints):
            t, u = i / joints, (i + 1) / joints
            s.cone((0, high * t, lean * t * t), (0, high * u - 0.03, lean * u * u), 0.062 - 0.030 * t, 0.058 - 0.030 * u + 0.004, shaded(green, 7 if i % 2 else 0), 5)
        for _ in range(7 if is_near else 4):
            t = r.uniform(0.45, 1.0)
            y, side, a = high * t, lean * t * t, r.uniform(0, math.tau)
            c, sn, long = math.cos(a), math.sin(a), r.uniform(0.5, 1.0) * (1 if is_near else 1.6)
            m.face([s(0, y, side), s(long * 0.5 * c - 0.13 * sn, y + 0.08, side + long * 0.5 * sn + 0.13 * c), s(long * c, y - 0.22, side + long * sn), s(long * 0.5 * c + 0.13 * sn, y + 0.02, side + long * 0.5 * sn - 0.13 * c)], shaded(green, r.randint(-4, 22)))

    def _tea_house(self, m: MeshBuilder, angle: float) -> None:
        s, wood = Spot(m, angle, 14.2), self.WOOD
        s.box((0, 0, -6.2), (6, 0.45, 6.2), (138, 134, 126))
        s.box((1.4, 0.45, -5.2), (5.6, 3.5, 5.2), self.PLASTER)
        for n in range(7):
            z = -5.4 + n * 1.8
            s.box((0.25, 0.45, z - 0.11), (0.47, 3.5, z + 0.11), wood)
            s.box((1.32, 0.45, z - 0.08), (1.40, 3.5, z + 0.08), wood)
        for n in range(6):          # paper windows, lit from inside
            z = -4.5 + n * 1.8
            if n in (2, 3):
                s.front(z - 0.75, 0.45, z + 0.75, 2.9, 1.37, (120, 70, 48))
                s.front(z - 0.62, 1.0, z + 0.62, 2.75, 1.35, (255, 226, 164), 0.75)
            else:
                s.front(z - 0.70, 1.25, z + 0.70, 2.75, 1.36, (255, 226, 164), 0.75)
            for k in range(1, 4):
                s.box((1.30, 1.2, z - 0.70 + k * 0.35 - 0.02), (1.345, 2.78, z - 0.70 + k * 0.35 + 0.02), wood)
            s.box((1.30, 1.95, z - 0.70), (1.345, 1.99, z + 0.70), wood)
        s.box((0.15, 3.3, -5.8), (0.55, 3.55, 5.8), wood)
        for y, w, up in ((3.5, 1.0, 1.25), (4.9, 0.62, 1.15)):       # two roofs with raised corners
            low = [(-0.9, y + 0.28, -7.2 * w), (7.0, y + 0.28, -7.2 * w), (7.0, y + 0.28, 7.2 * w), (-0.9, y + 0.28, 7.2 * w)]
            low = [(3 + (x - 3) * (1 if w == 1 else 0.72), yy, z) for x, yy, z in low]
            top = [(3 + (x - 3) * 0.30, y + up, z * 0.62) for x, _, z in low]
            m.prism([s(*p) for p in low], [s(*p) for p in top], self.ROOF)
            eave = [(3 + (x - 3) * 1.01, y + 0.17, z * 1.004) for x, _, z in low]
            m.prism([s(*p) for p in eave], [s(*p) for p in low], shaded(wood, 26))
            for x, yy, z in low:
                s.cone((x, yy, z), (3 + (x - 3) * 1.09, yy + 0.42, z * 1.045), 0.12, 0.03, self.ROOF, 5)
        s.box((1.7, 4.4, -3.4), (4.3, 5.0, 3.4), self.PLASTER)
        s.box((2.7, 6.0, -2.9), (3.3, 6.3, 2.9), shaded(self.ROOF, -14))

    def _moon_gate(self, m: MeshBuilder, angle: float) -> None:
        """A wall with a round opening."""
        s, n, hole, y = Spot(m, angle, 14.0), 20, 1.35, 1.42
        for i in range(n):
            a, b = i * math.tau / n, (i + 1) * math.tau / n

            def out(w: float) -> tuple[float, float]:
                c, sn = math.cos(w), math.sin(w)
                k = min(2.9 / max(1e-6, abs(c)), (1.75 if sn > 0 else y) / max(1e-6, abs(sn)))
                return y + sn * k, c * k

            face = [(y + hole * math.sin(a), hole * math.cos(a)), out(a), out(b), (y + hole * math.sin(b), hole * math.cos(b))]
            m.prism([s(-0.18, *p) for p in face], [s(0.18, *p) for p in face], self.PLASTER)
            edge = [(y + d * math.sin(w), d * math.cos(w)) for d, w in ((hole - 0.06, a), (hole + 0.12, a), (hole + 0.12, b), (hole - 0.06, b))]
            m.prism([s(-0.24, *p) for p in edge], [s(0.24, *p) for p in edge], (110, 116, 116))
        m.prism([s(-0.55, 3.15, -3.2), s(0.55, 3.15, -3.2), s(0.55, 3.15, 3.2), s(-0.55, 3.15, 3.2)], [s(-0.08, 3.6, -3.0), s(0.08, 3.6, -3.0), s(0.08, 3.6, 3.0), s(-0.08, 3.6, 3.0)], self.ROOF)

    def _pond(self, m: MeshBuilder, r: Random, angle: float) -> None:
        s = Spot(m, angle, 13.2)
        shore = [((2.6 + 0.4 * math.sin(3 * a)) * math.cos(a), (4.4 + 0.5 * math.cos(2 * a)) * math.sin(a)) for a in (i * math.tau / 18 for i in range(18))]
        m.face([s(x, 0.02, z) for x, z in shore], (74, 122, 122))
        for x, z in shore:
            s.blob((x, 0.02, z), r.uniform(0.24, 0.42), shaded((146, 150, 142), r.randint(-16, 10)), 0, 0.65)
        for _ in range(12):
            s.m.disc(shaded((86, 146, 80), r.randint(-10, 14)), sides=7, centre=s(r.uniform(-1.7, 1.7), 0.035, r.uniform(-3.2, 3.2)), radius=r.uniform(0.16, 0.30))
        for x, z in ((-0.9, 1.4), (0.8, -1.8), (0.4, 2.4)):
            for i in range(6):
                a = i * math.tau / 6
                s.cone((x, 0.06, z), (x + 0.14 * math.cos(a), 0.22, z + 0.14 * math.sin(a)), 0.05, 0.01, (246, 170, 196), 4)
        red = (178, 54, 46)           # a small bridge
        last = None
        for i in range(9):
            t = i / 8
            now = -3.4 + 6.8 * t, 0.15 + 0.9 * math.sin(math.pi * t)
            if last:
                m.prism([s(last[0], last[1], -0.6), s(now[0], now[1], -0.6), s(now[0], now[1], 0.6), s(last[0], last[1], 0.6)],
                        [s(last[0], last[1] + 0.1, -0.6), s(now[0], now[1] + 0.1, -0.6), s(now[0], now[1] + 0.1, 0.6), s(last[0], last[1] + 0.1, 0.6)], red)
                for z in (-0.6, 0.6):
                    s.cone((last[0], last[1] + 0.75, z), (now[0], now[1] + 0.75, z), 0.05, 0.05, red, 4)
            for z in (-0.6, 0.6):
                s.cone((now[0], now[1], z), (now[0], now[1] + 0.8, z), 0.05, 0.05, red, 4)
            last = now

    @staticmethod
    def _stone_lamp(m: MeshBuilder, angle: float) -> None:
        s, stone = Spot(m, angle, 9.7), (150, 154, 144)
        s.box((-0.30, 0, -0.30), (0.30, 0.18, 0.30), shaded(stone, -16), narrower=0.05)
        s.cone((0, 0.16, 0), (0, 0.80, 0), 0.13, 0.11, stone, 6)
        s.box((-0.27, 0.80, -0.27), (0.27, 0.92, 0.27), shaded(stone, -10))
        s.box((-0.17, 0.92, -0.17), (0.17, 1.22, 0.17), (255, 222, 150), glow=0.9)
        s.cone((0, 1.22, 0), (0, 1.56, 0), 0.44, 0.05, shaded(stone, -22), 6)

    def furnish(self) -> None:
        self.weather = Weather(self.stage, ((168, 190, 96), (206, 196, 104), (128, 164, 84)), 54, 0.045, 0.36, 0.35)
        lamp = MeshBuilder()
        lamp.blob((0, -0.32, 0), 0.24, (255, 112, 78), 0, 0.85, 1, 1.1)
        lamp.cone((0, -0.60, 0), (0, -0.55, 0), 0.10, 0.10, (70, 44, 36), 0, 8)
        lamp.cone((0, -0.09, 0), (0, -0.03, 0), 0.10, 0.10, (70, 44, 36), 0, 8)
        lamp.cone((0, -0.90, 0), (0, -0.60, 0), 0.03, 0.02, (236, 190, 80), 0, 4)
        self._lamp = Mesh(self.stage, lamp)
        self._lamps = []
        house = Spot(lamp, -math.pi / 2, 14.2)
        self._lamps += [house(0.35, 3.3, -4.5 + n * 1.8) for n in range(6)]
        for angle in (0.12, math.pi + 0.12):
            gate = Spot(lamp, angle, 14.0)
            self._lamps += [gate(-0.45, 3.1, z) for z in (-2.2, 2.2)]

    def draw_moving(self, time: float) -> None:
        data = array("f")
        for i, place in enumerate(self._lamps):
            swing = 0.10 * math.sin(time * 1.4 + i)
            data.extend(placed(place, (1, swing, 0), (-swing, 1, swing), (0, -swing, 1)))
        self._lamp.draw_at(data)


KINDS = {TEMPLE: Temple, ROOFTOP: Rooftop, HALL: Hall, HARBOUR: Harbour, BEACH: Beach, GARDEN: Garden}


def arena_of(stage: Stage, place: Place) -> Arena:
    """Built once, then kept."""
    if place not in stage.arenas:
        stage.arenas[place] = KINDS[place](stage, place)
    return stage.arenas[place]
