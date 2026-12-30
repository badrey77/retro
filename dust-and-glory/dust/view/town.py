"""How Redwater looks: houses, walks, the saloon from inside, the church, the desert all around."""
from __future__ import annotations

import math
from random import Random

import pygame
from pygame import Surface, Vector3

from ..game.town import BAR, CEILING, CHURCH, CLOCK, DOOR_HIGH, DOOR_WIDE, FLOOR, FRONT, GALLERY, GALLERY_HIGH, HOUSES, ROOF, SALOON, WALK, WALK_HIGH, House
from ..ui import font
from .mesh import MeshBuilder
from .stage import HOME, Mesh, Stage, placed

SAND, ROAD, PLANK, PLANK_DARK, GLASS, CREAM = (214, 172, 112), (198, 152, 96), (150, 110, 74), (112, 78, 52), (58, 72, 84), (236, 222, 186)
ROCK, ROCK_LIGHT, CACTUS = (184, 98, 62), (212, 130, 84), (86, 120, 70)


def shaded(color, by: int) -> tuple:
    return tuple(max(0, min(255, c + by)) for c in color)


class Facade:
    """Builds in front of a house: out leads from the wall to the street, z along the street."""

    def __init__(self, m: MeshBuilder, side: int) -> None:
        self.m, self.side = m, side

    def box(self, out0: float, y0: float, z0: float, out1: float, y1: float, z1: float, color, glow: float = 0.0) -> None:
        a, b = sorted((self.side * (FRONT - out0), self.side * (FRONT - out1)))
        self.m.box((a, y0, min(z0, z1)), (b, y1, max(z0, z1)), color, 0, glow)


def _window(f: Facade, z: float, y: float, wide: float, high: float, trim, glass=GLASS) -> None:
    f.box(-0.02, y, z - wide / 2, 0.03, y + high, z + wide / 2, glass, 0.15)
    for a, b in ((-wide / 2 - 0.12, -wide / 2), (wide / 2, wide / 2 + 0.12), (-0.03, 0.03)):
        f.box(0, y, z + a, 0.09, y + high, z + b, trim)
    for a, b in ((-0.14, 0.0), (high, high + 0.16), (high / 2 - 0.03, high / 2 + 0.03)):
        f.box(0, y + a, z - wide / 2 - 0.14, 0.12, y + b, z + wide / 2 + 0.14, trim)


def _boards(f: Facade, r: Random, house: House, z0: float, z1: float, y0: float, y1: float) -> None:
    """The front, plank by plank."""
    y = y0
    while y < y1 - 0.01:
        top = min(y1, y + 0.42)
        f.box(-0.12, y, z0, 0.012 * r.randint(0, 2), top, z1, shaded(house.color, r.randint(-9, 9)))
        y = top


def _house(m: MeshBuilder, r: Random, h: House) -> None:
    f, z0, z1 = Facade(m, h.side), h.north, h.south
    side = shaded(h.color, -26)
    x_in, x_out = h.side * (FRONT + 0.12), h.side * (FRONT + h.deep)
    if h.is_hollow:
        a, b = h.door - DOOR_WIDE / 2, h.door + DOOR_WIDE / 2
        for part in ((z0, a, 0, h.front), (b, z1, 0, h.front), (a, b, FLOOR + DOOR_HIGH, h.front)):
            _boards(f, r, h, *part)
        for z in (z0, z1 - 0.15):
            m.box((min(x_in, x_out), 0, z), (max(x_in, x_out), h.high, z + 0.15), side)
        m.box((x_out, 0, z0), (x_out + 0.15, h.high, z1), side)
        m.box((x_out, CEILING, z0), (x_in, h.high, z1), (92, 62, 44))
    else:
        _boards(f, r, h, z0, z1, 0, h.front)
        m.box((min(x_in, x_out), 0, z0), (max(x_in, x_out), h.high, z1), side)
        f.box(0, WALK_HIGH, h.door - 0.62, 0.05, WALK_HIGH + 2.35, h.door + 0.62, shaded(h.trim, -60))
        for y, high in ((0.25, 0.75), (1.2, 0.95)):
            f.box(0.03, WALK_HIGH + y, h.door - 0.42, 0.08, WALK_HIGH + y + high, h.door + 0.42, shaded(h.trim, -88))
        f.box(0.05, WALK_HIGH + 1.05, h.door + 0.42, 0.13, WALK_HIGH + 1.13, h.door + 0.52, (220, 180, 80))
    for z in (h.door - 0.72, h.door + 0.62):
        f.box(0, WALK_HIGH, z, 0.12, WALK_HIGH + DOOR_HIGH, z + 0.10, h.trim)
    f.box(0, WALK_HIGH + DOOR_HIGH, h.door - 0.85, 0.14, WALK_HIGH + DOOR_HIGH + 0.14, h.door + 0.85, h.trim)
    for z in h.windows:
        _window(f, z, WALK_HIGH + 0.75, 1.5, 1.45, h.trim)
    f.box(-0.02, h.front, z0 - 0.15, 0.30, h.front + 0.22, z1 + 0.15, h.trim)        # the cornice
    f.box(-0.02, h.front - 0.16, z0, 0.16, h.front, z1, shaded(h.trim, -30))
    for z in (z0 + 0.10, z1 - 0.10):
        f.box(-0.02, WALK_HIGH, z - 0.10, 0.07, h.front, z + 0.10, h.trim)
    # the walk, its posts and its roof
    count = round((z1 - z0) / 0.5)
    for i in range(count):
        a, b = z0 + (z1 - z0) * i / count, z0 + (z1 - z0) * (i + 1) / count
        f.box(0, 0.02, a + 0.012, FRONT - WALK, WALK_HIGH, b - 0.012, shaded(PLANK, r.randint(-14, 14)))
        f.box(0, ROOF - 0.10, a, FRONT - WALK + 0.15, ROOF, b, shaded(PLANK_DARK, r.randint(-10, 10)))
    posts = max(2, round((z1 - z0) / 3.4))
    for i in range(posts + 1):
        z = z0 + 0.12 + (z1 - z0 - 0.24) * i / posts
        if abs(z - h.door) > 0.9:
            f.box(FRONT - WALK - 0.17, WALK_HIGH, z - 0.07, FRONT - WALK - 0.03, ROOF - 0.1, z + 0.07, h.trim)
    f.box(FRONT - WALK - 0.12, ROOF - 0.32, z0, FRONT - WALK, ROOF - 0.10, z1, shaded(h.trim, -24))
    if h.has_balcony:
        for i in range(round((z1 - z0) / 0.42) + 1):
            z = min(z1 - 0.05, z0 + 0.05 + i * 0.42)
            f.box(FRONT - WALK - 0.02, ROOF, z - 0.025, FRONT - WALK + 0.03, ROOF + 0.86, z + 0.025, h.trim)
        f.box(FRONT - WALK - 0.05, ROOF + 0.86, z0, FRONT - WALK + 0.07, ROOF + 0.94, z1, h.trim)
        for z in (*h.windows, h.door):
            _window(f, z, ROOF + 0.7, 1.2, 1.5, h.trim)
    for i in range(2):          # steps
        f.box(FRONT - WALK, 0, h.door - 0.9, FRONT - WALK + 0.30 * (2 - i), 0.12 * (i + 1) - 0.01, h.door + 0.9, shaded(PLANK, -10))


def _saloon(m: MeshBuilder, r: Random) -> None:
    """Wallpaper, bar, gallery, stairs."""
    h, back = SALOON, -FRONT - SALOON.deep
    for i in range(16):
        x = back + i * 1.0
        for k in range(7):
            m.box((x + 0.01, FLOOR - 0.05, h.north + k * 2 + 0.01), (x + 0.99, FLOOR, h.north + k * 2 + 1.99), shaded((138, 92, 58), r.randint(-12, 12)))
    for z, way in ((h.north + 0.16, 1), (h.south - 0.16, -1)):
        for i in range(16):
            m.box((back + i, FLOOR, z - 0.02), (back + i + 1, FLOOR + 1.1, z + 0.02), shaded((96, 58, 40), r.randint(-6, 6)))
            m.box((back + i, FLOOR + 1.1, z - 0.015), (back + i + 1, CEILING, z + 0.015), (142, 52, 50) if i % 2 else (154, 62, 56))
        m.box((back, FLOOR + 1.08, z - 0.05), (-FRONT, FLOOR + 1.18, z + 0.05), (200, 160, 96))
    for k in range(14):
        z = h.north + k
        m.box((back + 0.15, FLOOR, z), (back + 0.19, CEILING, z + 1), (142, 52, 50) if k % 2 else (154, 62, 56))
    for z in (-15.8, -24.2):
        m.box((-FRONT - 0.17, FLOOR + 0.75, z - 0.7), (-FRONT - 0.13, FLOOR + 2.2, z + 0.7), (236, 222, 176), 0, 0.9)
    (x0, x1), (z0, z1) = BAR
    m.box((x0, FLOOR, z0), (x1, FLOOR + 1.0, z1), (104, 58, 38))
    m.box((x0 - 0.08, FLOOR + 1.0, z0 - 0.06), (x1 + 0.08, FLOOR + 1.12, z1 + 0.10), (164, 98, 56))
    m.box((x0, FLOOR + 0.18, z1 + 0.06), (x1, FLOOR + 0.24, z1 + 0.12), (222, 178, 84))
    for i in range(9):
        x = x0 + 0.5 + i * 0.93
        m.box((x, FLOOR + 0.3, z1), (x + 0.6, FLOOR + 0.88, z1 + 0.03), (84, 46, 32))
    m.box((x0 + 1.4, FLOOR + 0.9, h.north + 0.17), (x1 - 1.0, 2.12, h.north + 0.55), (92, 52, 36))
    m.box((x0 + 1.4, 2.5, h.north + 0.17), (x1 - 1.0, 3.7, h.north + 0.22), (150, 178, 190), 0, 0.35)      # the mirror
    for a, b in ((x0 + 1.3, x0 + 1.45), (x1 - 1.05, x1 - 0.9)):
        m.box((a, 2.1, h.north + 0.17), (b, 3.85, h.north + 0.30), (212, 168, 84))
    m.box((x0 + 1.3, 3.7, h.north + 0.17), (x1 - 0.9, 3.85, h.north + 0.30), (212, 168, 84))
    # the gallery
    m.box((back + 0.15, GALLERY_HIGH - 0.2, h.north + 0.15), (GALLERY, GALLERY_HIGH, h.south - 0.15), (112, 72, 46))
    for k in range(32):
        z = h.north + 0.35 + k * 0.43
        m.box((GALLERY - 0.06, GALLERY_HIGH, z - 0.025), (GALLERY - 0.01, GALLERY_HIGH + 0.86, z + 0.025), (206, 164, 96))
    m.box((GALLERY - 0.10, GALLERY_HIGH + 0.86, h.north + 0.2), (GALLERY + 0.02, GALLERY_HIGH + 0.95, h.south - 0.2), (124, 70, 42))
    for z in (-14.4, -20.0, -25.6):
        m.cone((GALLERY - 0.15, FLOOR, z), (GALLERY - 0.15, GALLERY_HIGH, z), 0.10, 0.10, (124, 70, 42), 0, 8)
    for z in (-15.6, -18.2, -21.8, -24.4):       # doors on both floors
        for y in (FLOOR, GALLERY_HIGH):
            m.box((back + 0.18, y, z - 0.5), (back + 0.24, y + 2.1, z + 0.5), (84, 50, 36))
            m.box((back + 0.18, y + 2.1, z - 0.6), (back + 0.28, y + 2.2, z + 0.6), (206, 164, 96))
    for i in range(12):
        y = FLOOR + (GALLERY_HIGH - FLOOR) * (i + 1) / 12
        m.box((GALLERY + 3.6 - i * 0.3, y - 0.24, h.south - 1.35), (GALLERY + 3.9 - i * 0.3, y, h.south - 0.2), shaded((124, 76, 48), -8 * (i % 2)))


def _church(m: MeshBuilder) -> None:
    x, z = CHURCH
    white, trim = (232, 226, 210), (150, 144, 132)
    m.box((x - 4, 0, z - 8), (x + 4, 5.5, z + 2.5), white)
    m.prism([(x - 4.4, 5.5, z - 8.3), (x + 4.4, 5.5, z - 8.3), (x + 4.4, 5.5, z + 2.8), (x - 4.4, 5.5, z + 2.8)], [(x - 0.02, 9, z - 8.3), (x + 0.02, 9, z - 8.3), (x + 0.02, 9, z + 2.8), (x - 0.02, 9, z + 2.8)], (128, 66, 52))
    m.box((x - 1.7, 0, z + 1.6), (x + 1.7, 12.2, z + 4), white)
    m.box((x - 1.9, 8.6, z + 1.4), (x + 1.9, 8.85, z + 4.2), trim)
    m.box((x - 1.9, 12.2, z + 1.4), (x + 1.9, 12.45, z + 4.2), trim)
    m.prism([(x - 1.8, 12.45, z + 1.5), (x + 1.8, 12.45, z + 1.5), (x + 1.8, 12.45, z + 4.1), (x - 1.8, 12.45, z + 4.1)], [(x - 0.03, 17, z + 2.77), (x + 0.03, 17, z + 2.77), (x + 0.03, 17, z + 2.83), (x - 0.03, 17, z + 2.83)], (128, 66, 52))
    m.box((x - 0.05, 17, z + 2.75), (x + 0.05, 18.2, z + 2.85), trim)
    m.box((x - 0.35, 17.6, z + 2.75), (x + 0.35, 17.7, z + 2.85), trim)
    m.box((x - 0.8, 0, z + 3.98), (x + 0.8, 2.7, z + 4.06), (112, 66, 44))
    m.cone((CLOCK[0], CLOCK[1], CLOCK[2] - 0.05), (CLOCK[0], CLOCK[1], CLOCK[2] + 0.02), 1.32, 1.32, (74, 58, 44), 0, 28)
    m.cone((CLOCK[0], CLOCK[1], CLOCK[2]), (CLOCK[0], CLOCK[1], CLOCK[2] + 0.04), 1.18, 1.18, (246, 240, 220), 0, 28, 0.25)
    for i in range(12):
        a, s = i * math.tau / 12, 0.055 if i % 3 else 0.09
        m.box((CLOCK[0] + math.sin(a) * 1.0 - s, CLOCK[1] + math.cos(a) * 1.0 - s, CLOCK[2] + 0.04), (CLOCK[0] + math.sin(a) * 1.0 + s, CLOCK[1] + math.cos(a) * 1.0 + s, CLOCK[2] + 0.07), (40, 32, 30))


def _cactus(m: MeshBuilder, r: Random, x: float, z: float, high: float) -> None:
    m.cone((x, 0, z), (x, high, z), 0.17 * high ** 0.5, 0.14 * high ** 0.5, CACTUS, 0, 8)
    m.blob((x, high, z), 0.15 * high ** 0.5, CACTUS)
    for side in (-1, 1):
        y, reach = high * r.uniform(0.35, 0.6), 0.42 * high ** 0.5
        m.cone((x, y, z), (x + side * reach, y + 0.08, z), 0.09, 0.09, CACTUS, 0, 6)
        m.cone((x + side * reach, y, z), (x + side * reach, y + high * r.uniform(0.2, 0.34), z), 0.10, 0.08, CACTUS, 0, 6)


def _desert(m: MeshBuilder, r: Random, is_free=lambda x, z: True) -> None:
    rings, sides = (0, 14, 30, 55, 95, 170, 420), 30
    for inner, outer in zip(rings, rings[1:]):
        for i in range(sides):
            a, b = i * math.tau / sides, (i + 1) * math.tau / sides
            m.face([(d * math.cos(w), -0.02, d * math.sin(w)) for d, w in ((inner, a), (outer, a), (outer, b), (inner, b))], shaded(SAND, r.randint(-6, 6)))
    for i in range(64):
        z = 64 - i * 2
        m.face([(-5.6 + r.uniform(-0.2, 0.2), 0.0, z), (5.6 + r.uniform(-0.2, 0.2), 0.0, z), (5.6, 0.0, z - 2.02), (-5.6, 0.0, z - 2.02)], shaded(ROAD, r.randint(-4, 4)))
        for x in (-1.6, 1.4):
            m.face([(x + 0.10 * math.sin(z * 0.2), 0.006, z), (x + 0.24 + 0.10 * math.sin(z * 0.2), 0.006, z), (x + 0.24 + 0.10 * math.sin((z - 2) * 0.2), 0.006, z - 2), (x + 0.10 * math.sin((z - 2) * 0.2), 0.006, z - 2)], shaded(ROAD, -20))
    for _ in range(90):
        x, z = r.uniform(-5.2, 5.2), r.uniform(-50, 50)
        m.blob((x, 0.0, z), r.uniform(0.03, 0.09), shaded(ROAD, r.randint(-34, -10)), detail=0, squash=0.6)
    for i in range(17):          # table mountains
        a, far = i * math.tau / 17 + r.uniform(-0.1, 0.1), r.uniform(150, 330)
        x, z, wide, high = far * math.cos(a), far * math.sin(a), r.uniform(16, 42), r.uniform(18, 52)
        n = 9
        edge = [(math.cos(k * math.tau / n) * r.uniform(0.8, 1.15), math.sin(k * math.tau / n) * r.uniform(0.6, 1.0)) for k in range(n)]
        levels = (0, 1.55), (0.34, 1.08), (0.36, 0.95), (0.80, 0.90), (1.0, 0.86)
        for k, ((y0, s0), (y1, s1)) in enumerate(zip(levels, levels[1:])):
            m.prism([(x + ex * wide * s0, y0 * high, z + ez * wide * s0) for ex, ez in edge], [(x + ex * wide * s1, y1 * high, z + ez * wide * s1) for ex, ez in edge], ROCK_LIGHT if k in (0, 3) else ROCK)
    for _ in range(46):
        a, far = r.uniform(0, math.tau), r.uniform(26, 110)
        x, z = far * math.cos(a), far * math.sin(a)
        if is_free(x, z) and (abs(x) > 25 or (abs(x) > 8 and not -30 < z < 30)):
            if r.random() < 0.55:
                _cactus(m, r, x, z, r.uniform(1.6, 4.2))
            else:
                m.blob((x, 0, z), r.uniform(0.4, 1.5), shaded(ROCK, r.randint(-10, 20)), detail=0, squash=0.7)


def _around(m: MeshBuilder, r: Random) -> None:
    x, z = 14.0, 38.0        # the water tower
    for dx in (-1.2, 1.2):
        for dz in (-1.2, 1.2):
            m.cone((x + dx * 1.25, 0, z + dz * 1.25), (x + dx, 6, z + dz), 0.11, 0.10, PLANK_DARK, 0, 5)
    m.box((x - 1.7, 5.9, z - 1.7), (x + 1.7, 6.1, z + 1.7), PLANK_DARK)
    m.cone((x, 6.1, z), (x, 9.0, z), 1.75, 1.70, PLANK, 0, 14)
    m.cone((x, 9.0, z), (x, 10.2, z), 1.95, 0.05, (106, 72, 58), 0, 14)
    for y in (6.6, 8.4):
        m.cone((x, y, z), (x, y + 0.12, z), 1.79, 1.79, (72, 66, 64), 0, 14)
    for i in range(9):         # telegraph
        z = 52 - i * 13
        if not -30 < z < 28:
            m.cone((-7.2, 0, z), (-7.2, 6.2, z), 0.10, 0.08, PLANK_DARK, 0, 6)
            m.box((-8.0, 5.6, z - 0.05), (-6.4, 5.72, z + 0.05), PLANK_DARK)
    for side, z0, z1 in ((-1, 16, 13), (-1, 2, -1), (-1, -10, -13), (1, 15, 12), (1, -1, -4), (1, -12, -15)):       # fences at the back of the alleys
        x = side * 13.0
        for k in range(7):
            z = z1 + (z0 - z1) * (k + 0.5) / 7
            m.box((x - 0.04, 0, z - 0.19), (x + 0.04, 1.9 + r.uniform(-0.12, 0.12), z + 0.19), shaded(PLANK, r.randint(-20, 6)))
    for x, z in ((-6.4, 34.5), (6.6, 31.6)):      # where horses are tied
        for dz in (-1, 1):
            m.cone((x, 0, z + dz), (x, 1.05, z + dz), 0.07, 0.07, PLANK_DARK, 0, 6)
        m.cone((x, 0.95, z - 1.2), (x, 0.95, z + 1.2), 0.055, 0.055, PLANK_DARK, 0, 6)
    for i in range(6):      # graves beside the church
        x, z = 7.5 + (i % 3) * 1.7, -50 - (i // 3) * 2.4
        m.box((x - 0.05, 0, z - 0.05), (x + 0.05, 1.0, z + 0.05), (150, 140, 124))
        m.box((x - 0.28, 0.62, z - 0.05), (x + 0.28, 0.72, z + 0.05), (150, 140, 124))


class Board:
    """A painted sign on a house."""

    def __init__(self, stage: Stage, text: str, corner: Vector3, across: Vector3, high: float, color, back) -> None:
        face = pygame.font.SysFont("rockwell,georgia,bookantiqua,dejavuserif", 88, True).render(text, True, color)
        image = Surface((round(120 * across.length() / high), 120), pygame.SRCALPHA)
        image.fill(back)
        pygame.draw.rect(image, color, image.get_rect().inflate(-12, -12), 4)
        room = image.get_width() - 56
        if face.get_width() > room:
            face = pygame.transform.smoothscale(face, (room, round(face.get_height() * max(0.72, room / face.get_width()))))
        image.blit(face, face.get_rect(center=image.get_rect().center))
        self._texture, self._corner, self._across, self._up = stage.texture(image), corner, across, Vector3(0, high, 0)

    def draw(self, stage: Stage) -> None:
        stage.draw_picture(self._texture, self._corner, self._across, self._up)


class Town:
    def __init__(self, stage: Stage) -> None:
        self._stage = stage
        near, far, leaf, hand, weed = (MeshBuilder() for _ in range(5))
        r = Random(5)
        for house in HOUSES:
            _house(near, r, house)
        _saloon(near, r)
        _around(near, r)
        _church(near)
        _desert(far, r)
        self._near, self._far = Mesh(stage, near), Mesh(stage, far)
        self._near.place(HOME)
        self._far.place(HOME)
        leaf.box((0.02, 0.55, -0.03), (0.92, 1.75, 0.03), (128, 74, 44))          # half of the swinging doors; the hinge is at 0
        for k in range(6):
            leaf.box((0.10, 0.66 + k * 0.17, -0.045), (0.84, 0.75 + k * 0.17, 0.045), (164, 100, 60))
        self._leaf = Mesh(stage, leaf)
        hand.box((-0.045, -0.12, 0), (0.045, 1.0, 0.03), (40, 32, 30), narrower=0.012)
        self._hand = Mesh(stage, hand)
        for k in range(9):
            a = k * math.tau / 9
            weed.cone((math.cos(a) * 0.9, math.sin(a) * 0.9, -0.5), (math.cos(a + 2.2) * 0.9, math.sin(a + 2.2) * 0.9, 0.5), 0.035, 0.035, (150, 118, 70), 0, 4)
            weed.cone((-0.6, math.cos(a) * 0.8, math.sin(a) * 0.8), (0.6, math.cos(a + 1.7) * 0.8, math.sin(a + 1.7) * 0.8), 0.035, 0.035, (170, 134, 82), 0, 4)
        self._weed = Mesh(stage, weed)
        self._boards = []
        for h in HOUSES:
            wide, high = min(h.south - h.north - 1.6, len(h.sign) * 0.52 + 1.4), 0.95
            x, y = h.side * (FRONT - 0.12), h.front - 1.25
            start = h.middle + wide / 2 * (1 if h.side < 0 else -1)
            self._boards.append(Board(stage, h.sign, Vector3(x, y, start), Vector3(0, 0, -wide if h.side < 0 else wide), high, h.trim, (*shaded(h.color, -58), 255)))
        self.door = self._swing = 0.0         # how far the doors of the saloon are open, and how fast they move

    def update(self, dt: float, eye: Vector3) -> None:
        is_there = abs(eye.z - SALOON.door) < 1.6 and abs(eye.x + FRONT) < 1.7
        goal = 1.75 if is_there else 0.0
        self._swing += ((goal - self.door) * (150 if is_there else 46) - self._swing * (16 if is_there else 2.6)) * dt
        self.door += self._swing * dt

    def inside(self, eye: Vector3) -> float:
        """1 where lamps burn."""
        return max(0.0, min(1.0, (-7.0 - eye.x) / 2.5)) if -27 < eye.z < -13 else 0.0

    def draw_air(self, time: float, lamps: list) -> None: ...

    def draw(self, time: float, noon: float = 1.0) -> None:
        """noon: 0 is one minute before twelve."""
        self._near.draw()
        self._far.draw()
        self._place_doors()
        self._leaf.draw()
        for angle, long in ((-math.tau / 60 * (1 - noon), 0.98), (-math.tau / 720 * (1 - noon), 0.62)):
            s, c = math.sin(angle), math.cos(angle)
            self._hand.draw_at(_array(placed((CLOCK[0], CLOCK[1], CLOCK[2] + 0.08), (c, -s, 0), (s * long, c * long, 0), (0, 0, 1))))
        weeds = []
        for i, (z, pace, start) in enumerate(((13.0, 1.5, 0), (-35.0, 1.9, 9), (-9.0, 1.3, 21), (36.0, 1.7, 5))):
            x = (time * pace + start) % 44 - 22
            if abs(x) < 7.4 or abs(z) > 30:
                a, y = -x / 0.42, 0.36 + 0.22 * abs(math.sin(time * 2.1 + i))
                weeds += placed((x, y, z + math.sin(time * 0.5 + i)), (0.36 * math.cos(a), 0.36 * math.sin(a), 0), (-0.36 * math.sin(a), 0.36 * math.cos(a), 0), (0, 0, 0.36))
        self._weed.draw_at(_array(weeds))
        for board in self._boards:
            board.draw(self._stage)

    def _place_doors(self) -> None:
        data = []
        for side in (-1, 1):       # closed they lie along z; open they point into the saloon
            z, a = SALOON.door + side * DOOR_WIDE / 2, self.door
            way = Vector3(-math.sin(a), 0, -side * math.cos(a))
            data += placed((-FRONT, FLOOR, z), way, (0, 1, 0), way.cross(Vector3(0, 1, 0)))
        self._leaf.place(_array(data))

    def draw_shadow(self) -> None:
        self._near.draw_shadow()
        self._place_doors()
        self._leaf.draw_shadow()


def _array(values):
    from array import array
    return array("f", values)
