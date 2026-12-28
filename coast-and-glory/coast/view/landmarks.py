"""The great sight that waits behind the finish of every ending."""
from __future__ import annotations

import math
from collections.abc import Callable

from pygame import Vector3

from ..road import Chapter
from .mesh import MeshBuilder
from .stage import Mesh, Stage, flatten, placed

LIGHT, GOLD, STEEL = (255, 236, 170), (250, 200, 80), (150, 156, 172)
Shapes = tuple[MeshBuilder, MeshBuilder]    # what stands still, and what moves


def _flame(m: MeshBuilder, x: float, y: float, z: float, s: float) -> None:
    """Many tongues, the bright ones low and outside. A negative size burns downwards."""
    for count, reach, tall, thick, color in ((1, 0.0, 1.0, 0.20, (255, 110, 40)), (6, 0.16, 0.72, 0.14, (255, 120, 40)), (7, 0.24, 0.46, 0.11, (255, 176, 60)), (8, 0.28, 0.26, 0.09, (255, 236, 150))):
        for i in range(count):
            a = i * math.tau / count + count
            c, d, high = math.cos(a) * reach * abs(s), math.sin(a) * reach * abs(s), tall * s * (0.8 + 0.4 * (i * 0.618 % 1))
            ring = [(x + c + thick * abs(s) * math.cos(t), y, z + d + thick * abs(s) * math.sin(t)) for t in (k * math.tau / 5 for k in range(5))]
            tip = (x + c * 0.45, y + high, z + d * 0.45)
            for p, q in zip(ring, ring[1:] + ring[:1]):
                m.face([p, q, tip], color, 0, 1, (x + c, y, z + d))


def _window(m: MeshBuilder, x: float, y: float, z: float, wide: float, tall: float, color=LIGHT) -> None:
    """On the side that looks at the road."""
    m.face([(x, y, z - wide), (x, y, z + wide), (x, y + tall, z + wide), (x, y + tall, z - wide)], color, 0, 0.9, (x + 9, y, z))


def _neon_tower(still: MeshBuilder, moving: MeshBuilder) -> None:
    for i, (low, high, wide) in enumerate(((-60, 130, 52), (130, 240, 38), (240, 330, 24))):
        still.box((-wide, low, -wide), (wide, high, wide), (40, 36, 84), narrower=5)
        for y in range(max(12, low + 12), high - 10, 22):
            for z in range(-wide + 12, wide - 6, 14):
                if (y * 7 + z * 3) % 5:
                    _window(still, -wide - 0.5 + 5 * (y - low) / (high - low), y, z, 4, 11, ((255, 120, 190), (120, 226, 250), LIGHT)[(y + z) % 3])
    still.cone((0, 330, 0), (0, 420, 0), 5, 1, STEEL, sides=6)
    still.blob((0, 422, 0), 7, (255, 80, 170), 0, 1)
    for y, r, color in ((90, 92, (255, 60, 150)), (190, 74, (70, 226, 236)), (285, 54, (255, 214, 90))):
        for i in range(0, 24, 2):
            a, b = i * math.tau / 24, (i + 1.5) * math.tau / 24
            corners = [(r * math.cos(t), y + h, r * math.sin(t)) for t, h in ((a, 0), (b, 0), (b, 12), (a, 12))]
            moving.face(corners, color, 0, 1, (0, y, 0))


def _rocket(still: MeshBuilder, moving: MeshBuilder) -> None:
    still.box((-90, -60, -90), (90, 6, 90), (150, 150, 160))
    for x, z in ((-14, 62), (14, 62), (-14, 90), (14, 90)):
        still.box((x - 3, 0, z - 3), (x + 3, 330, z + 3), (214, 84, 70))
    for y in range(20, 330, 34):
        still.box((-17, y, 58), (17, y + 4, 94), (190, 70, 60))
    for y in (120, 230):
        still.box((-4, y, 26), (4, y + 6, 62), STEEL)
    moving.cone((0, 26, 0), (0, 235, 0), 27, 27, (246, 246, 250), sides=14)
    moving.cone((0, 235, 0), (0, 310, 0), 27, 0, (226, 66, 60), sides=14)
    moving.cone((0, 100, 0), (0, 120, 0), 27.6, 27.6, (226, 66, 60), sides=14)
    moving.cone((0, 8, 0), (0, 28, 0), 20, 14, (90, 94, 110), sides=10)
    _flame(moving, 0, 10, 0, -120)    # below the ground until it takes off
    moving.blob((-26, 185, 0), 9, (140, 210, 250), 0, 0.7)
    for i in range(4):
        a = i * math.tau / 4 + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        moving.prism([(c * 24 - s * 2, 14, s * 24 + c * 2), (c * 62 - s * 2, 2, s * 62 + c * 2), (c * 62 + s * 2, 2, s * 62 - c * 2), (c * 24 + s * 2, 14, s * 24 - c * 2)],
                     [(c * 24 - s * 2, 86, s * 24 + c * 2), (c * 54 - s * 2, 36, s * 54 + c * 2), (c * 54 + s * 2, 36, s * 54 - c * 2), (c * 24 + s * 2, 86, s * 24 - c * 2)], (226, 66, 60))


def _bonfire(still: MeshBuilder, moving: MeshBuilder) -> None:
    for i in range(9):
        a = i * math.tau / 9
        still.cone((56 * math.cos(a), -20, 56 * math.sin(a)), (6 * math.cos(a), 92, 6 * math.sin(a)), 7, 5, (122, 82, 56), sides=6)
        still.blob((84 * math.cos(a), 2, 84 * math.sin(a)), 13, (150, 130, 124), detail=0)
    for z in (-150, 150):
        for dx in (-26, 26):
            still.cone((dx, -20, z), (dx, 74, z), 3.4, 3.4, (134, 98, 66), sides=6)
        still.cone((0, 70, z), (0, 118, z), 64, 4, (206, 168, 96), sides=9)
        still.box((-22, -10, z - 26), (22, 30, z + 26), (160, 110, 70))
        for i in range(5):
            still.blob((-60, 72, z - 40 + i * 20), 3.4, ((255, 120, 110), LIGHT, (120, 226, 200))[i % 3], 0, 1, detail=0)
    _flame(moving, 0, 14, 0, 190)


def _big_wheel(still: MeshBuilder, moving: MeshBuilder) -> None:
    for x in (-16, 16):
        for z in (-86, 86):
            still.cone((x, -40, z), (x * 0.6, 190, 0), 6, 5, (240, 236, 246), sides=6)
    still.box((-34, -30, -100), (34, 14, 100), (236, 74, 100))
    for i in range(13):
        still.blob((-35, 16, -96 + i * 16), 4, LIGHT, 0, 1, detail=0)
    colors = (236, 74, 66), (250, 190, 50), (70, 170, 230), (110, 200, 130)
    moving.blob((0, 0, 0), 16, (236, 74, 100), 0, 0.5)
    count, r = 16, 158
    for i in range(count):
        a, b = i * math.tau / count, (i + 1) * math.tau / count
        p, q = (r * math.sin(a), r * math.cos(a)), (r * math.sin(b), r * math.cos(b))
        for x in (-8, 8):
            moving.cone((x, p[0], p[1]), (x, q[0], q[1]), 2.6, 2.6, GOLD, sides=4)
            moving.cone((x * 0.6, 0, 0), (x, p[0], p[1]), 1.4, 1.4, (226, 216, 236), sides=4)
        moving.blob((-9, p[0], p[1]), 5, LIGHT, 0, 1, detail=0)
        moving.blob((0, p[0] * 1.09, p[1] * 1.09), 13, colors[i % 4], 0, 0.45, detail=1)


def _villa(still: MeshBuilder, moving: MeshBuilder) -> None:
    wall, roof = (240, 220, 188), (196, 96, 70)
    for x0, x1, z0, z1, top in ((30, 100, -110, 60, 84), (40, 92, 60, 104, 170)):
        still.box((x0, -60, z0), (x1, top, z1), wall)
        still.prism([(x0 - 8, top, z0 - 8), (x1 + 8, top, z0 - 8), (x1 + 8, top, z1 + 8), (x0 - 8, top, z1 + 8)],
                    [((x0 + x1) / 2 - 2, top + 34, (z0 + z1) / 2 - 2), ((x0 + x1) / 2 + 2, top + 34, (z0 + z1) / 2 - 2), ((x0 + x1) / 2 + 2, top + 34, (z0 + z1) / 2 + 2), ((x0 + x1) / 2 - 2, top + 34, (z0 + z1) / 2 + 2)], roof)
    for z in (-90, -60, -30, 0, 30):
        _window(still, 29, 12 if z == -30 else 28, z, 8, 40 if z == -30 else 26)
    _window(still, 39, 110, 82, 8, 30), _window(still, 39, 40, 82, 8, 30)
    still.box((-58, -10, -90), (-34, 18, 70), (246, 242, 234))
    for z in range(-80, 70, 24):
        still.blob((-46, 24, z), 3.6, LIGHT, 0, 1, detail=0)
        for x in (-70, -22):
            still.box((x - 6, -10, z - 6), (x + 6, 12, z + 6), (150, 96, 62))
    for x in (-90, 10):
        for z in (-110, 90):
            still.cone((x, -20, z), (x, 96, z), 2.6, 2.6, (122, 82, 56), sides=5)
        for i in range(15):
            still.blob((x, 94 - 22 * math.sin(math.pi * i / 14), -110 + i * 200 / 14), 4, LIGHT, 0, 1, detail=0)


def _castle(still: MeshBuilder, moving: MeshBuilder) -> None:
    stone, roof = (214, 208, 226), (92, 72, 170)
    still.box((-10, -60, -120), (90, 90, 120), stone)
    for z in range(-112, 113, 28):
        still.box((-12, 90, z - 8), (0, 104, z + 8), stone)
    for x, z, r, tall in ((-10, -124, 30, 150), (-10, 124, 30, 150), (60, -70, 28, 210), (60, 70, 28, 210), (50, 0, 40, 290)):
        still.cone((x, -60, z), (x, tall, z), r, r * 0.94, stone, sides=10)
        still.cone((x, tall, z), (x, tall + r * 2.6, z), r * 1.25, 0, roof, sides=10)
        still.cone((x, tall + r * 2.5, z), (x, tall + r * 2.5 + 26, z), 1.4, 1.4, STEEL, sides=4)
        still.face([(x, tall + r * 2.5 + 26, z), (x, tall + r * 2.5 + 12, z), (x, tall + r * 2.5 + 19, z + 22)], GOLD, 0, 0.6)
        for y in range(30, int(tall) - 14, 44):
            _window(still, x - r - 0.6, y, z, 5, 18)
    still.face([(-11, -10, -20), (-11, -10, 20), (-11, 40, 20), (-11, 60, 0), (-11, 40, -20)], (255, 214, 130), 0, 0.9, (0, 0, 0))
    for z in (-84, -52, 52, 84):
        _window(still, -10.6, 36, z, 7, 28)


def _geyser(still: MeshBuilder, moving: MeshBuilder) -> None:
    still.cone((0, -60, 0), (0, 96, 0), 150, 40, (62, 46, 52), sides=11)
    for i in range(5):
        a = i * math.tau / 5 + 2.6
        still.cone((42 * math.cos(a), 95, 42 * math.sin(a)), (146 * math.cos(a), -44, 146 * math.sin(a)), 6, 13, (255, 120, 40), sides=5)
    still.blob((0, 94, 0), 38, (255, 170, 70), 0, 1, squash=0.3)
    _flame(moving, 0, 96, 0, 190)
    for i in range(8):
        a = i * 2.4
        moving.blob((44 * math.cos(a), 150 + i * 22, 44 * math.sin(a)), 13 - i, (255, 150, 50), 0, 1, detail=0)


def _pyramid(still: MeshBuilder, moving: MeshBuilder) -> None:
    for i in range(6):
        wide, low = 130 - i * 19, i * 30
        still.box((-wide, low - (60 if i == 0 else 0), -wide), (wide, low + 30, wide), ((190, 176, 136), (172, 160, 122))[i % 2], narrower=5)
    still.box((-136, -60, -20), (0, 8, 20), (206, 192, 150))
    for i in range(12):
        still.box((-134 + i * 9, i * 15 - 10, -17), (-30, i * 15 + 6, 17), (214, 200, 158))
    still.box((-30, 180, -30), (30, 226, 30), (172, 160, 122))
    _window(still, -31, 182, 0, 13, 32, (255, 214, 100))
    for z in (-118, 118):
        still.cone((-128, -20, z), (-128, 58, z), 6, 9, (110, 100, 80), sides=6)
        _flame(still, -128, 58, z, 40)
    moving.blob((0, 0, 0), 20, GOLD, 0, 0.9, detail=0, squash=1.5)
    for i in range(8):
        a = i * math.tau / 8
        moving.cone((30 * math.cos(a), 0, 30 * math.sin(a)), (46 * math.cos(a), 0, 46 * math.sin(a)), 5, 0, (255, 230, 140), sides=4)


def _ice_palace(still: MeshBuilder, moving: MeshBuilder) -> None:
    for x, z, r, tall in ((40, 0, 34, 300), (30, -56, 24, 200), (30, 56, 24, 214), (0, -100, 18, 130), (0, 100, 18, 120), (70, -30, 24, 230), (70, 34, 22, 180)):
        still.cone((x, -60, z), (x * 1.06, tall * 0.72, z * 1.06), r * 0.8, r, (150, 214, 246), sides=6)
        still.cone((x * 1.06, tall * 0.72, z * 1.06), (x * 1.1, tall, z * 1.1), r, 0, (220, 244, 255), sides=6)
        still.blob((x * 1.06 - r * 0.6, tall * 0.4, z * 1.06), r * 0.42, (120, 250, 210), 0, 0.9, detail=0)
    for z in (-120, -40, 44, 124):
        still.blob((-70, 0, z), 34, (240, 246, 255), squash=0.9)
        still.blob((-96, 4, z), 13, LIGHT, 0, 0.9, detail=1)
    for i in range(6):
        a = i * math.tau / 6
        moving.cone((0, 0, 0), (0, 40 * math.sin(a), 40 * math.cos(a)), 4, 1, (240, 252, 255), sides=4)
        moving.blob((0, 40 * math.sin(a), 40 * math.cos(a)), 6, (150, 255, 226), 0, 1, detail=0)


def _great_balloon(still: MeshBuilder, moving: MeshBuilder) -> None:
    still.cone((0, -60, 0), (0, 4, 0), 90, 84, (226, 208, 190), sides=16)
    for i in range(10):
        a = i * math.tau / 10
        still.cone((80 * math.cos(a), 0, 80 * math.sin(a)), (80 * math.cos(a), 34, 80 * math.sin(a)), 2.4, 2.4, (255, 250, 244), sides=5)
        still.blob((80 * math.cos(a), 38, 80 * math.sin(a)), 5, (255, 200, 110), 0, 0.9, detail=0)
    rows = [(math.cos(t) * 104, 236 + math.sin(t) * 112) for t in (-0.9, -0.55, -0.2, 0.2, 0.6, 1.0, 1.3)]
    rows = [(20, 96), *rows, (4, 348)]
    colors = (236, 74, 66), (255, 206, 84)
    for (r0, y0), (r1, y1) in zip(rows, rows[1:]):
        for i in range(16):
            a, b = i * math.tau / 16, (i + 1) * math.tau / 16
            moving.face([(r0 * math.cos(a), y0, r0 * math.sin(a)), (r0 * math.cos(b), y0, r0 * math.sin(b)), (r1 * math.cos(b), y1, r1 * math.sin(b)), (r1 * math.cos(a), y1, r1 * math.sin(a))], colors[i % 2], 0, 0.2, (0, 236, 0))
    moving.box((-20, 24, -20), (20, 54, 20), (178, 122, 74))
    for x in (-18, 18):
        for z in (-18, 18):
            moving.cone((x, 52, z), (x, 98, z), 1, 1, (122, 82, 56), sides=4)
    _flame(moving, 0, 62, 0, 34)


LANDMARKS: dict[str, tuple[Callable[[MeshBuilder, MeshBuilder], None], str, float]] = {    # how it moves, and how high the moving part sits
    "Neon City": (_neon_tower, "turn", 0), "Cosmos Bay": (_rocket, "launch", 0), "Sunset Beach": (_bonfire, "flicker", 0), "Carnival Harbour": (_big_wheel, "roll", 196),
    "Moonlit Vineyards": (_villa, "", 0), "Starlight Castle": (_castle, "", 0), "Ember Island": (_geyser, "flicker", 0), "Lost Temple": (_pyramid, "turn", 268),
    "Northern Lights": (_ice_palace, "roll", 340), "Cloud Summit": (_great_balloon, "float", 0),
}


class Landmark:
    def __init__(self, chapter: Chapter, stage: Stage) -> None:
        paint, self._motion, self._height = LANDMARKS[chapter.road.stage.name]
        still, moving = MeshBuilder(), MeshBuilder()
        paint(still, moving)
        self.place = chapter.landmark
        self._forward, _, self._right = chapter.road.axes(chapter.road.goal)
        self._forward = Vector3(self._forward.x, 0, self._forward.z).normalize()
        self._still = Mesh(stage, still)
        self._still.place(flatten([placed(self.place, self._forward, right=self._right)]))
        self._moving = Mesh(stage, moving) if moving.count else None

    def draw(self, time: float, since: float) -> None:
        """Since is the time from the arrival on; before that it is zero."""
        self._still.draw()
        if self._moving:
            self._moving.draw_at(flatten([self._moved(time, since)]))

    def _moved(self, time: float, since: float) -> tuple:
        place, forward, up, right = self.place + Vector3(0, self._height, 0), self._forward, Vector3(0, 1, 0), self._right
        if self._motion == "turn":
            c, s = math.cos(time * 0.8), math.sin(time * 0.8)
            forward, right = forward * c + right * s, right * c - forward * s
        elif self._motion == "roll":
            c, s = math.cos(time * 0.4), math.sin(time * 0.4)
            up, right = up * c + right * s, right * c - up * s
        elif self._motion == "flicker":
            up = up * (1 + 0.13 * math.sin(time * 9) + 0.07 * math.sin(time * 23))
        elif self._motion == "launch":
            place = place + Vector3(0, 34 * max(0.0, since - 2.2) ** 2.2, 0)
        elif self._motion == "float":
            place = place + Vector3(0, 4 * math.sin(time) + 22 * since ** 1.3, 0)
        return placed(place, forward, up, right)
