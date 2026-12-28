"""The two ways in which a journey can end too early. These pictures move with the time of the canvas."""
from __future__ import annotations

import math

from ..color import shade
from .canvas import DRIVER, FRIEND, Canvas
from .props import DOWN, SIT, STAND


def _steam(c: Canvas, x: float, y: float, color) -> None:
    for i in range(7):
        t = (c.time * 0.22 + i / 7) % 1
        c.glow((x + 26 * math.sin(t * 7 + i * 2) + 46 * t, y - 190 * t), 14 + 40 * t, color, int(150 * (1 - t)))


def out_of_time(c: Canvas, people: bool = True) -> None:
    """Night falls, and nobody stops for two people with a suitcase."""
    c.sky((22, 24, 74), (94, 54, 122), (250, 140, 104), 318)
    c.stars(70, 170), c.circle((612, 92), 30, (250, 244, 220)), c.circle((600, 86), 27, (52, 38, 96))
    c.hills(340, 96, (74, 48, 100), 4, 1.2), c.hills(352, 50, (54, 38, 84), 9, 2.1)
    c.box(0, 346, 768, 170, (62, 52, 78)), c.poly([(0, 410), (768, 392), (768, 486), (0, 512)], (44, 42, 58))
    for i in range(-1, 8):
        x = i * 120 - c.time * 0
        c.poly([(x, 456), (x + 58, 453), (x + 58, 460), (x, 463)], (226, 220, 200))
    c.limb([(676, 420), (676, 214)], 9, (60, 60, 78)), c.box(626, 160, 100, 62, (40, 110, 90), 8), c.box(632, 166, 88, 50, (232, 240, 226), 6), c.box(638, 172, 76, 38, (40, 110, 90), 4)
    c.poly([(650, 186), (684, 186), (684, 178), (704, 191), (684, 204), (684, 196), (650, 196)], (232, 240, 226))
    passing = (c.time * 0.34) % 1.6    # a lorry that does not even slow down
    if passing < 1:
        x = -260 + passing * 1300
        c.glow((x + 190, 380), 120, (255, 240, 190), 60)
        c.box(x, 288, 170, 96, (214, 214, 226), 4), c.box(x + 172, 316, 54, 68, (190, 80, 70), 8), c.box(x + 196, 324, 28, 24, (60, 80, 110), 4)
        for dx in (30, 66, 192):
            c.circle((x + dx, 388), 17, (26, 26, 34)), c.circle((x + dx, 388), 8, (150, 154, 170))
    c.car(236, 436, 118), c.poly([(306, 390), (352, 398), (330, 330), (300, 340)], shade(c.paint, 0.8))
    _steam(c, 330, 384, (226, 226, 240))
    if people:
        tap = max(0.0, c.swing(3.4))
        c.box(520, 436, 74, 44, (150, 84, 60), 7), c.box(542, 426, 30, 12, (96, 54, 44), 5), c.box(520, 454, 74, 6, (110, 60, 46))
        c.person(FRIEND, (557, 424), 17, ([(-0.7, 1.0), (0.3, 0.0)], [(0.7, 1.0), (-0.3, 0.0)]), SIT, "smile", lean=-0.15)
        c.person(DRIVER, (442, 398), 18, (DOWN, [(1.2, -0.1), (2.5, -0.9 - 0.5 * tap)]), STAND, "smile", lean=0.12)
        c.limb([(442 + 18 * 3.7, 398 - 18 * (3.7 + 0.5 * tap)), (442 + 18 * 3.8, 398 - 18 * (4.6 + 0.5 * tap))], 6, DRIVER.skin)


def towed_away(c: Canvas, people: bool = True) -> None:
    """What is left of the car goes home on the back of a lorry."""
    c.sky((94, 150, 206), (170, 206, 226), (250, 226, 190), 320)
    for x, y, s in ((130, 90, 40), (420, 60, 52), (660, 120, 36)):
        c.cloud((x + c.time * 5) % 900 - 60, y, s)
    c.hills(350, 110, (126, 160, 130), 2, 1.3), c.hills(372, 60, (96, 140, 104), 7, 2.0)
    c.box(0, 366, 768, 150, (112, 150, 96)), c.box(0, 404, 768, 74, (70, 72, 82)), c.box(0, 398, 768, 7, (240, 238, 230)), c.box(0, 476, 768, 7, (240, 238, 230))
    for i in range(9):
        c.box((i * 110 - c.time * 150) % 990 - 110, 438, 56, 6, (240, 238, 230))
    for i in range(4):    # posts go by
        x = (i * 260 - c.time * 150) % 1040 - 60
        c.box(x, 366, 9, 34, (246, 246, 240)), c.box(x, 370, 9, 8, (220, 70, 60))
    hop = 2.5 * abs(c.swing(9))
    y = 430 - hop
    c.box(120, y - 44, 420, 20, (52, 56, 70), 4), c.box(540, y - 128, 120, 104, (250, 180, 50), 14), c.box(590, y - 116, 62, 44, (70, 100, 130), 8), c.box(644, y - 58, 20, 14, (255, 244, 200), 4)
    c.box(566, y - 142, 34, 14, (255, 150, 40), 5)
    if c.swing(8) > 0:
        c.glow((583, y - 136), 60, (255, 170, 60), 130)
    c.limb([(524, y - 40), (508, y - 132)], 10, (90, 94, 110)), c.limb([(508, y - 130), (430, y - 84)], 3, (60, 62, 74))
    for dx in (176, 222, 600):
        c.circle((dx, 432), 25, (28, 28, 34)), c.circle((dx, 432), 12, (170, 174, 186))
    car = y - 46    # dented, without a wheel, and with a plaster
    c.car(322, car, 128)
    c.poly([(420, car - 46), (462, car - 40), (448, car - 14), (428, car - 26)], shade(c.paint, 0.66))
    c.circle((322 + 0.64 * 128, car - 0.15 * 128), 0.2 * 128, (52, 56, 70)), c.circle((150, car - 22), 23, (30, 30, 36)), c.circle((150, car - 22), 12, (200, 204, 212))
    c.limb([(236, car - 44), (270, car - 26)], 11, (246, 214, 176)), c.limb([(238, car - 26), (268, car - 44)], 11, (246, 214, 176))
    _steam(c, 420, car - 46, (120, 120, 130))
    if people:
        wave = c.swing(5)
        c.person(FRIEND, (336, car - 44), 15, ([(-0.9, -1.2), (-1.2 + 0.7 * wave, -2.9)], [(0.8, 1.0), (0.3, 1.9)]), (), "laugh", True)
        c.person(DRIVER, (284, car - 44), 15, ([(-0.7, 1.1), (-0.1, 1.9)], [(0.6, 1.0), (1.4, 0.6)]), (), "smile")
        c.poly([(248, car - 56), (372, car - 56), (380, car - 36), (240, car - 36)], c.paint)


