"""The outings as pictures: the places as the passenger dreams of them, and the photos of the two who went there."""
from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from random import Random

import pygame
from pygame import Surface

from ..color import shade
from .canvas import DRIVER, FRIEND, Canvas
from .finales import FINALES
from .props import DARK_WOOD, DOWN, FLAT, STAND, UP, WIDE, WOOD, cone_of_ice, cup, mirrored, sheep, table


def _ice_cream(c: Canvas, people: bool) -> None:
    c.sky((44, 146, 224), (126, 206, 240), (222, 244, 246), 270)
    c.cloud(150, 86, 40), c.cloud(560, 60, 30)
    c.hills(272, 46, (120, 178, 180), 3, 1.2)
    c.box(0, 268, 768, 90, (28, 146, 190))
    for x, y in ((90, 292), (300, 306), (520, 290), (660, 318), (210, 330)):
        c.box(x, y, 60, 4, (140, 214, 232), 2)
    c.poly([(0, 344), (260, 334), (768, 352), (768, 512), (0, 512)], (246, 220, 164))
    c.palm(672, 420, 270, -0.16), c.palm(60, 400, 220, 0.18)
    c.limb([(548, 420), (560, 236)], 7, (240, 236, 226))
    for i in range(6):
        a, b = (460 + i * 34, 262 - 6 * abs(2.5 - i)), (494 + i * 34, 262 - 6 * abs(1.5 - i))
        c.poly([(561, 206), a, b], (236, 74, 66) if i % 2 else (250, 250, 246))
    c.box(516, 416, 90, 40, (250, 250, 250), 8), c.box(516, 416, 90, 13, (230, 90, 110), 5)
    if people:
        a = c.person(DRIVER, (292, 398), 25, (DOWN, [(1.1, 0.9), (1.2, -0.5)]), ([(-0.1, 2.0), (-0.15, 3.7)], [(0.1, 2.0), (0.15, 3.7)]), "laugh")[1]
        b = c.person(FRIEND, (408, 400), 25, ([(-1.0, 0.9), (-0.9, -0.5)], mirrored(UP)), ([(-0.1, 2.0), (-0.15, 3.6)], [(0.1, 2.0), (0.15, 3.6)]), "laugh", True)[0]
        cone_of_ice(c, a[0], a[1] - 12, 15, (250, 170, 190), (255, 244, 214)), cone_of_ice(c, b[0], b[1] - 12, 15, (126, 206, 170), (120, 76, 54))
    else:
        cone_of_ice(c, 330, 300, 62, (250, 170, 190), (255, 244, 214), (126, 206, 170))


def _canyon(c: Canvas, people: bool) -> None:
    c.sky((86, 66, 130), (250, 150, 90), (255, 216, 150), 300)
    c.circle((590, 196), 40, (255, 240, 190))
    for x, w, h, color in ((40, 210, 150, (214, 120, 92)), (330, 180, 120, (220, 134, 104)), (560, 230, 170, (204, 104, 78))):
        c.poly([(x - 20, 330), (x + 14, 330 - h), (x + w - 14, 330 - h), (x + w + 20, 330)], color)
        c.box(x + 6, 330 - h * 0.66, w - 12, 8, shade(color, 0.88)), c.box(x, 330 - h * 0.34, w, 10, shade(color, 0.84))
    c.box(0, 326, 768, 200, (150, 66, 56))
    c.poly([(250, 326), (330, 326), (390, 420), (470, 512), (300, 512), (330, 420)], (70, 150, 170))
    c.poly([(0, 392), (240, 404), (330, 440), (360, 512), (0, 512)], (212, 116, 66)), c.poly([(768, 380), (560, 408), (470, 446), (440, 512), (768, 512)], (206, 108, 62))
    for x, y, s in ((690, 410, 1.0), (56, 400, 0.8)):
        c.limb([(x, y), (x, y - 100 * s)], 24 * s, (84, 140, 86)), c.limb([(x, y - 40 * s), (x + 34 * s, y - 44 * s), (x + 34 * s, y - 76 * s)], 14 * s, (76, 130, 80))
    if people:
        c.person(DRIVER, (160, 392), 23, (UP, [(1.6, 0.2), (3.0, 0.0)]), STAND, "back")
        c.person(FRIEND, (268, 398), 23, ([(-1.4, 0.3), (-1.7, 0.1)], mirrored(UP)), STAND, "back")
    else:
        c.limb([(170, 470), (170, 350)], 8, DARK_WOOD), c.box(104, 330, 140, 48, (240, 214, 160), 6), c.box(116, 350, 90, 7, (150, 66, 56)), c.poly([(206, 340), (232, 354), (206, 368)], (150, 66, 56))


def _hut(c: Canvas, people: bool) -> None:
    c.sky((70, 62, 132), (190, 140, 190), (255, 206, 190), 280)
    c.mountain(170, 330, 240, 230, (128, 118, 156)), c.mountain(500, 330, 270, 270, (112, 104, 146))
    c.hills(380, 60, (96, 138, 88), 5, 1.0)
    c.pine(60, 390, 130, (50, 100, 76)), c.pine(128, 384, 96, (56, 108, 80))
    c.poly([(470, 180), (768, 180), (768, 420), (500, 420), (500, 200)], (150, 98, 64))
    for y in range(206, 420, 24):
        c.box(500, y, 268, 3, (124, 78, 52))
    c.poly([(440, 206), (640, 92), (768, 150), (768, 180), (640, 130), (452, 226)], (112, 64, 48))
    c.box(560, 226, 100, 90, (255, 222, 140)), c.box(607, 226, 6, 90, (112, 64, 48)), c.box(560, 268, 100, 6, (112, 64, 48))
    for x in range(560, 662, 14):
        c.circle((x, 322), 9, (226, 60, 80))
    c.box(0, 420, 768, 92, (134, 96, 70))
    if people:
        c.person(DRIVER, (250, 430), 27, ([(-0.5, 1.4), (0.7, 1.5)], [(0.8, 1.2), (1.5, 0.5)]), (), "laugh", scarf=(240, 200, 80))
        c.person(FRIEND, (440, 430), 27, ([(-0.8, 1.2), (-1.5, 0.5)], [(0.5, 1.4), (-0.7, 1.5)]), (), "laugh", scarf=(80, 150, 200))
    table(c, 345, 418, 220, 90)
    c.poly([(306, 384), (384, 384), (372, 412), (318, 412)], (200, 60, 50)), c.oval((345, 384), 39, 9, (252, 222, 120)), c.glow((345, 412), 24, (255, 170, 60))
    if people:
        c.limb([(319, 354), (336, 382)], 4, (190, 190, 200)), c.limb([(371, 354), (354, 382)], 4, (190, 190, 200))
    for x in (196, 500):
        cup(c, x, 411, 26, (220, 230, 240))


def _camels(c: Canvas, people: bool) -> None:
    c.sky((46, 140, 214), (170, 216, 226), (255, 240, 200), 300)
    c.circle((130, 90), 38, (255, 250, 220))
    c.hills(330, 90, (240, 206, 140), 2, 0.9), c.hills(380, 80, (232, 190, 118), 8, 1.3), c.box(0, 420, 768, 92, (244, 208, 136))
    c.palm(690, 400, 180, -0.1), c.palm(738, 410, 140, 0.1)

    def camel(x: float, look, blanket, **pose) -> None:
        fur = (206, 152, 96)
        for dx in (-62, -42, 44, 62):
            c.limb([(x + dx, 370), (x + dx + 3, 412), (x + dx, 462)], 15, shade(fur, 0.86 if dx in (-42, 44) else 1.0))
        c.oval((x, 350), 86, 40, fur), c.circle((x - 14, 316), 34, fur)
        c.limb([(x + 72, 346), (x + 112, 330), (x + 122, 262)], 26, fur), c.oval((x + 140, 252), 32, 17, fur), c.circle((x + 134, 247), 3.4, (50, 36, 30)), c.circle((x + 116, 236), 6, shade(fur, 0.85))
        c.poly([(x - 52, 306), (x + 26, 306), (x + 34, 372), (x - 58, 372)], blanket), c.box(x - 56, 358, 90, 7, (250, 230, 160))
        if look:
            c.person(look, (x - 12, 304), 19, legs=([(-0.6, 1.2), (-0.7, 3.1)], [(0.6, 1.2), (0.7, 3.1)]), **pose)

    camel(210, people and FRIEND, (200, 60, 90), arms=(UP, [(0.9, 1.0), (1.9, 1.2)]), face="laugh", glasses=True)
    camel(490, people and DRIVER, (50, 120, 160), arms=([(-1.2, 0.4), (-2.3, -0.9)], [(0.9, 1.0), (1.9, 1.2)]), face="laugh")


def _picnic(c: Canvas, people: bool) -> None:
    c.sky((96, 140, 216), (190, 200, 236), (255, 232, 200), 250)
    c.cloud(600, 70, 34), c.hills(280, 70, (150, 180, 130), 4, 1.3)
    c.box(560, 178, 34, 74, (246, 240, 228)), c.poly([(552, 180), (577, 150), (602, 180)], (170, 84, 66))
    for a in (20, 110, 200, 290):
        c.limb([(577, 182), (577 + 50 * math.cos(math.radians(a)), 182 + 50 * math.sin(math.radians(a)))], 7, (232, 222, 204))
    c.box(0, 262, 768, 250, (126, 168, 92))
    for i in range(7):
        y, s = 278 + i * i * 4.4, 5 + i * 3.2
        for x in range(-10, 790, int(s * 1.5)):
            if not (y > 330 and 130 < x < 640):
                c.oval((x, y), s, s * 0.95, (150, 104, 208) if (x // 7 + i) % 2 else (132, 88, 190))
    c.poly([(170, 400), (600, 400), (670, 500), (100, 500)], (250, 246, 240))
    for i in range(5):
        c.poly([(188 + i * 86, 400), (220 + i * 86, 400), (222 + i * 112 - 32, 500), (172 + i * 112 - 40, 500)], (226, 84, 80))
    if people:
        a = c.person(DRIVER, (236, 432), 25, ([(-0.9, 1.3), (-1.6, 2.7)], [(1.2, 0.7), (2.2, 0.0)]), FLAT, "laugh")[1]
        b = c.person(FRIEND, (522, 432), 25, ([(-1.2, 0.7), (-2.2, 0.0)], [(0.9, 1.3), (1.6, 2.7)]), FLAT, "smile", True)[0]
        for hand in (a, b):
            c.poly([(hand[0] - 10, hand[1] - 30), (hand[0] + 10, hand[1] - 30), (hand[0] + 7, hand[1] - 4), (hand[0] - 7, hand[1] - 4)], (255, 214, 120))
    c.poly([(330, 408), (440, 408), (428, 460), (342, 460)], (186, 128, 78)), c.curve((385, 410), 46, 44, 180, 360, 8, (150, 98, 60))
    c.limb([(410, 400), (424, 352)], 17, (222, 170, 96)), c.circle((356, 402), 12, (226, 60, 60)), c.circle((376, 398), 12, (126, 180, 70))


def _coffee(c: Canvas, people: bool) -> None:
    c.sky((96, 140, 170), (170, 200, 212), (236, 238, 228), 250)
    c.mountain(130, 270, 220, 170, (118, 146, 158)), c.mountain(420, 270, 260, 210, (104, 134, 148)), c.mountain(690, 270, 200, 150, (124, 150, 162))
    c.box(0, 262, 768, 130, (52, 112, 134))
    for x, y in ((60, 290), (260, 300), (470, 284), (640, 306)):
        c.box(x, y, 70, 4, (120, 170, 186), 2)
    for i, color in enumerate(((186, 62, 52), (232, 190, 90), (240, 238, 230), (186, 62, 52))):
        x = 500 + i * 70
        c.box(x, 204, 60, 66, color), c.poly([(x - 6, 206), (x + 30, 172), (x + 66, 206)], (74, 70, 80)), c.box(x + 12, 222, 14, 18, (70, 100, 124)), c.box(x + 36, 222, 14, 18, (70, 100, 124))
    c.poly([(90, 300), (250, 300), (226, 336), (116, 336)], (240, 240, 236)), c.limb([(170, 300), (170, 176)], 5, DARK_WOOD), c.poly([(176, 184), (176, 288), (240, 288)], (240, 110, 84))
    c.box(0, 384, 768, 128, (160, 120, 88))
    for x in range(0, 768, 96):
        c.box(x, 384, 4, 128, (134, 98, 72))
    if people:
        a = c.person(FRIEND, (270, 430), 28, ([(-0.7, 1.3), (0.6, 1.6)], [(0.9, 1.0), (0.8, -0.2)]), (), "smile")[1]
        b = c.person(DRIVER, (500, 430), 28, ([(-0.9, 1.0), (-0.8, -0.2)], [(0.7, 1.3), (-0.6, 1.6)]), (), "laugh")[0]
        table(c, 385, 424, 200, 84, (236, 236, 230)), cup(c, a[0] + 8, a[1] + 12, 22, (230, 90, 80)), cup(c, b[0] - 8, b[1] + 12, 22, (70, 130, 170))
    else:
        table(c, 385, 424, 200, 84, (236, 236, 230)), cup(c, 330, 416, 62, (230, 90, 80)), cup(c, 466, 416, 62, (70, 130, 170))
    c.oval((385, 414), 36, 8, (250, 250, 250)), c.curve((385, 408), 22, 10, 180, 360, 13, (222, 160, 84))


def _mirror(c: Canvas, people: bool) -> None:
    c.sky((100, 100, 190), (240, 160, 184), (255, 220, 176), 300)
    c.circle((384, 262), 44, (255, 244, 200))
    for x, w, h in ((0, 190, 50), (560, 208, 66), (230, 90, 24)):
        c.poly([(x - 10, 300), (x + 16, 300 - h), (x + w - 16, 300 - h), (x + w + 10, 300)], (168, 118, 164))
    if people:
        c.person(DRIVER, (270, 250), 23, (UP, mirrored(UP)), ([(-0.9, 0.9), (-1.7, 1.8)], [(1.0, 0.7), (0.4, 1.8)]), "laugh")
        c.person(FRIEND, (498, 238), 23, (UP, mirrored(UP)), ([(-1.0, 0.7), (-0.4, 2.0)], [(0.9, 0.9), (1.7, 2.0)]), "laugh", True)
    else:
        c.car(384, 296, 100)
    f = c.FINE
    below = pygame.transform.flip(c.art.subsurface((0, 88 * f, 768 * f, 212 * f)), False, True)
    below.fill((226, 222, 236), special_flags=pygame.BLEND_RGB_MULT)
    c.art.blit(below, (0, 300 * f))
    for x, y in ((90, 350), (300, 400), (540, 372), (640, 452), (180, 470), (420, 480)):
        c.box(x, y, 80, 3, (255, 236, 220), 1)


def _leaves(c: Canvas, people: bool) -> None:
    colors = (226, 120, 40), (240, 168, 48), (204, 74, 40), (186, 150, 54)
    c.sky((96, 126, 180), (240, 196, 144), (255, 232, 190), 280)
    c.hills(320, 100, (190, 130, 72), 6, 1.2), c.box(0, 330, 768, 182, (172, 148, 76))
    for i, (x, y, tall) in enumerate(((60, 380, 260), (706, 390, 290), (190, 346, 150), (580, 350, 170), (330, 336, 100), (450, 336, 110))):
        c.tree(x, y, tall, colors[i % 4:] + colors[:i % 4])
    rng = Random(4)
    for _ in range(170):
        c.oval((rng.uniform(0, 768), rng.uniform(400, 512)), 8, 4, rng.choice(colors))
    if people:
        c.person(FRIEND, (296, 384), 25, (UP, [(0.8, -1.2), (0.9, -2.8)]), STAND, "laugh", scarf=(90, 140, 90)), c.person(DRIVER, (470, 384), 25, ([(-0.8, -1.2), (-0.9, -2.8)], mirrored(UP)), STAND, "laugh", scarf=(200, 80, 50))
        for _ in range(70):
            c.oval((rng.gauss(384, 130), rng.uniform(110, 330)), rng.uniform(5, 9), rng.uniform(3, 6), rng.choice(colors))
    else:
        c.oval((384, 450), 150, 46, (226, 120, 40))
        for _ in range(130):
            c.oval((rng.gauss(384, 64), rng.gauss(430, 22)), 10, 6, rng.choice(colors))


def _tea(c: Canvas, people: bool) -> None:
    pink = (250, 170, 200), (252, 192, 214), (244, 148, 186)
    c.sky((130, 140, 206), (240, 194, 216), (255, 232, 222), 290)
    c.mountain(384, 320, 330, 220, (150, 140, 188)), c.hills(350, 50, (140, 184, 126), 3, 1.4), c.box(0, 350, 768, 162, (128, 180, 114))
    c.limb([(70, 420), (90, 250), (190, 150)], 30, (104, 76, 66)), c.limb([(90, 260), (40, 160)], 20, (104, 76, 66)), c.limb([(730, 430), (700, 260), (610, 160)], 28, (104, 76, 66))
    rng = Random(9)
    for x0, x1 in ((-20, 300), (500, 790)):
        for _ in range(48):
            c.circle((rng.uniform(x0, x1), rng.uniform(20, 170)), rng.uniform(20, 38), rng.choice(pink))
    for _ in range(60):
        c.oval((rng.uniform(0, 768), rng.uniform(180, 510)), 5, 3, rng.choice(pink))
    c.box(120, 446, 528, 40, (190, 60, 66), 6)
    if people:
        a = c.person(FRIEND, (262, 436), 26, ([(-0.4, 1.3), (0.9, 1.0)], [(0.6, 1.2), (0.2, 0.6)]), FLAT, "smile", top=(120, 90, 170))[1]
        b = c.person(DRIVER, (506, 436), 26, ([(-0.6, 1.2), (-0.2, 0.6)], [(0.4, 1.3), (-0.9, 1.0)]), FLAT, "laugh", top=(60, 110, 130))[0]
        for hand in (a, b):
            c.box(hand[0] - 12, hand[1] - 22, 24, 22, (236, 240, 226), 6)
    c.box(334, 432, 100, 12, DARK_WOOD, 4)
    s = 1.0 if people else 1.9
    c.oval((384, 432 - 22 * s), 30 * s, 22 * s, (64, 120, 110)), c.limb([(384 + 26 * s, 432 - 22 * s), (384 + 46 * s, 432 - 36 * s)], 8 * s, (64, 120, 110)), c.circle((384, 432 - 46 * s), 5 * s, (40, 84, 78))


def _snowman(c: Canvas, people: bool) -> None:
    c.sky((58, 96, 170), (150, 186, 230), (240, 232, 240), 290)
    c.mountain(140, 330, 250, 230, (142, 172, 208)), c.mountain(620, 330, 270, 260, (130, 162, 200)), c.box(0, 328, 768, 184, (236, 242, 250)), c.oval((384, 350), 500, 34, (236, 242, 250))
    for x, y, tall in ((60, 380, 170), (700, 384, 190), (150, 352, 100), (600, 350, 110)):
        c.pine(x, y, tall, (74, 124, 122), True)
    c.oval((384, 474), 90, 14, (206, 220, 238))
    for y, r in ((422, 58), (338, 42), (274, 30)):
        c.circle((386, y), r, (226, 234, 246)), c.circle((382, y - 3), r * 0.94, (252, 253, 255))
    for x in (373, 393):
        c.circle((x, 266), 3.6, (40, 44, 54))
    c.poly([(383, 272), (383, 281), (418, 281)], (240, 140, 50)), c.curve((383, 280), 13, 9, 30, 150, 3.4, (40, 44, 54))
    for y in (322, 342, 402):
        c.circle((382, y), 4, (40, 44, 54))
    c.box(354, 236, 58, 9, (44, 48, 62), 3), c.box(364, 200, 38, 38, (44, 48, 62), 3), c.limb([(362, 302), (404, 302)], 13, (226, 74, 70))
    c.limb([(346, 330), (296, 296)], 5, DARK_WOOD), c.limb([(420, 330), (470, 296)], 5, DARK_WOOD)
    if people:
        c.person(DRIVER, (206, 392), 25, (UP, [(1.4, 0.4), (2.7, -0.2)]), STAND, "laugh", hat=(60, 130, 170), scarf=(240, 200, 80)), c.person(FRIEND, (562, 392), 25, ([(-1.4, 0.4), (-2.7, -0.2)], mirrored(UP)), STAND, "laugh", hat=(150, 90, 180), scarf=(90, 190, 170))
    rng = Random(2)
    for _ in range(90):
        c.circle((rng.uniform(0, 768), rng.uniform(0, 512)), rng.uniform(1.5, 3.6), (255, 255, 255))


def _kite(c: Canvas, people: bool) -> None:
    c.sky((66, 118, 206), (170, 206, 232), (255, 236, 186), 330)
    c.cloud(140, 110, 46), c.cloud(420, 60, 30), c.hills(340, 40, (206, 172, 96), 4, 1.1), c.box(0, 336, 768, 176, (236, 196, 92))
    c.box(80, 270, 76, 60, (190, 60, 50)), c.poly([(72, 272), (118, 236), (164, 272)], (112, 50, 46)), c.box(106, 296, 24, 34, (250, 240, 226))
    for i in range(6):
        for x in range(-10, 780, 16 + i * 3):
            y = 356 + i * 30
            c.limb([(x + i * 5, y + 14), (x + i * 5 + 4 * math.sin(x + i), y - 8)], 3 + i * 0.6, ((250, 214, 116), (222, 176, 70), (244, 200, 96))[(x + i) % 3])
    x, y = 570, 120
    hand = (330, 262)
    c.limb([(x, y + 20), (480, 220), hand if people else (340, 430)], 2, (250, 250, 250))
    c.poly([(x, y - 74), (x + 54, y - 6), (x, y + 74), (x - 54, y - 6)], (236, 74, 66)), c.poly([(x, y - 74), (x + 54, y - 6), (x, y - 6)], (250, 200, 60)), c.poly([(x, y + 74), (x - 54, y - 6), (x, y - 6)], (70, 160, 220))
    tail = [(x + 24 * math.sin(i * 0.9), y + 74 + i * 15) for i in range(9)]
    c.limb(tail, 3, (250, 250, 250))
    for i, (a, b) in enumerate(tail[1::2]):
        c.poly([(a - 13, b - 7), (a + 13, b + 7), (a + 13, b - 7), (a - 13, b + 7)], ((236, 74, 66), (70, 160, 220), (250, 200, 60), (110, 190, 120))[i % 4])
    if people:
        c.person(DRIVER, (250, 390), 26, ([(0.6, -0.8), (2.6, -2.0)], [(0.9, -0.6), (2.0, -1.9)]), ([(-0.6, 1.9), (-1.1, 3.8)], [(0.8, 1.8), (1.2, 3.8)]), "laugh", lean=-0.4)
        c.person(FRIEND, (440, 396), 26, (UP, [(1.0, -1.0), (1.9, -2.4)]), ([(-0.6, 1.7), (-1.5, 3.1)], [(0.5, 1.9), (0.7, 3.8)]), "laugh", True)


def _turtle(c: Canvas, x: float, y: float, s: float) -> None:
    skin, shell = (110, 170, 110), (120, 110, 60)
    c.poly([(x + 20 * s, y + 8 * s), (x + 60 * s, y + 66 * s), (x + 30 * s, y + 60 * s), (x - 10 * s, y + 14 * s)], skin), c.poly([(x - 50 * s, y + 8 * s), (x - 84 * s, y + 38 * s), (x - 36 * s, y + 24 * s)], skin)
    c.poly([(x + 10 * s, y - 10 * s), (x + 22 * s, y - 62 * s), (x + 44 * s, y - 48 * s), (x + 40 * s, y - 6 * s)], shade(skin, 0.85))
    c.oval((x + 78 * s, y - 8 * s), 24 * s, 18 * s, skin), c.circle((x + 86 * s, y - 13 * s), 4 * s, (30, 40, 40)), c.curve((x + 86 * s, y - 6 * s), 10 * s, 7 * s, 20, 120, 2.6 * s, (60, 100, 70))
    c.oval((x, y), 64 * s, 36 * s, shell), c.oval((x, y - 5 * s), 54 * s, 28 * s, (158, 146, 78))
    for dx, dy in ((-30, -4), (0, -10), (30, -4), (-14, 10), (16, 10)):
        c.oval((x + dx * s, y + dy * s), 11 * s, 8 * s, shell)


def _dive(c: Canvas, people: bool) -> None:
    c.sky((110, 226, 236), (34, 160, 206), (16, 86, 156), 512)
    for x in (120, 330, 560):
        c.poly([(x, 0), (x + 60, 0), (x - 30, 420), (x - 150, 420)], (92, 206, 224)), c.poly([(x + 16, 0), (x + 40, 0), (x - 60, 400), (x - 110, 400)], (124, 220, 232))
    c.poly([(0, 440), (200, 420), (460, 446), (768, 416), (768, 512), (0, 512)], (236, 214, 158))
    rng = Random(6)
    for x, color in ((40, (255, 120, 130)), (110, (250, 170, 70)), (650, (236, 100, 170)), (730, (255, 130, 100)), (590, (170, 120, 220))):
        for i in range(6):
            a = -90 + (i - 2.5) * 24
            c.limb([(x, 462), (x + 60 * math.cos(math.radians(a)), 462 + 84 * math.sin(math.radians(a)))], 14, shade(color, 0.85 + 0.05 * i))
    for i in range(14):
        x, y, color = rng.uniform(20, 740), rng.uniform(60, 390), rng.choice(((255, 214, 70), (255, 140, 60), (240, 240, 255), (255, 120, 170)))
        c.oval((x, y), 15, 8, color), c.poly([(x - 12, y), (x - 26, y - 9), (x - 26, y + 9)], shade(color, 0.85)), c.circle((x + 8, y - 2), 2, (30, 30, 40))
    _turtle(c, 384, 330, 1.0) if people else _turtle(c, 384, 270, 1.8)
    if people:
        for look, x, y, arms, top in ((DRIVER, 190, 256, (WIDE, [(1.1, 0.7), (2.2, 1.3)]), (40, 60, 90)), (FRIEND, 580, 246, ([(-1.1, 0.8), (-2.2, 1.6)], mirrored(UP)), (190, 60, 90))):
            c.person(look, (x, y), 25, arms, ([(-0.7, 1.6), (-1.5, 3.0)], [(0.5, 1.7), (0.1, 3.4)]), "smile", top=top)
            head = x, y - 4.45 * 25
            c.box(head[0] - 21, head[1] - 10, 42, 21, (30, 50, 70), 8), c.box(head[0] - 17, head[1] - 6, 34, 13, (150, 230, 246), 5), c.limb([(head[0] + 24, head[1] + 14), (head[0] + 29, head[1] - 36)], 6, (250, 190, 50))
            for i in range(5):
                c.circle((head[0] + 34 + 8 * math.sin(i * 2), head[1] - 48 - i * 17), 3 + i, (206, 244, 250))


def _flock(c: Canvas, people: bool) -> None:
    c.sky((104, 130, 180), (190, 208, 222), (250, 236, 206), 300)
    c.cloud(610, 70, 42, (240, 242, 246)), c.cloud(180, 100, 30, (240, 242, 246)), c.hills(320, 130, (128, 160, 130), 6, 0.9), c.hills(360, 80, (96, 156, 88), 2, 1.4)
    for x, tall in ((560, 90), (590, 120), (640, 70)):
        c.box(x, 300 - tall, 26, tall, (150, 146, 138))
    c.box(560, 262, 106, 40, (140, 136, 130)), c.box(0, 356, 768, 156, (92, 166, 84))
    for i in range(60):
        x, y = i * 137 % 768, 372 + i * 53 % 136
        c.limb([(x, y), (x + 3, y - 9)], 3, (120, 190, 100)), i % 6 or c.circle((x + 3, y - 10), 4, (255, 250, 230))
    sheep(c, 90, 372, 24), sheep(c, 700, 380, 26, -1), sheep(c, 384, 366, 22)
    if people:
        a = c.person(DRIVER, (212, 392), 26, ([(-0.7, 1.2), (-0.8, 2.5)], [(1.0, 1.0), (1.9, 1.7)]), STAND, "laugh", scarf=(200, 60, 60))[1]
        c.person(FRIEND, (566, 420), 26, ([(-1.2, 0.9), (-2.5, 1.0)], [(-0.2, 1.4), (-1.6, 1.6)]), ([(-1.2, 0.8), (-1.4, 2.4)], [(1.0, 0.9), (0.8, 2.4)]), "smile", scarf=(250, 200, 80))
        c.limb([(a[0], a[1]), (a[0] + 20, a[1] - 8)], 8, (250, 140, 50)), c.limb([(a[0] - 6, a[1] + 3), (a[0] - 16, a[1] + 10)], 5, (80, 170, 80))
        sheep(c, 312, 470, 48, -1), sheep(c, 440, 482, 44)
    else:
        sheep(c, 300, 460, 78), sheep(c, 540, 480, 58, -1)


def _canoe(c: Canvas, people: bool) -> None:
    c.sky((70, 130, 120), (150, 200, 160), (226, 240, 196), 260)
    c.box(0, 150, 768, 190, (70, 104, 84)), c.poly([(0, 60), (250, 110), (290, 360), (0, 360)], (84, 116, 90)), c.poly([(768, 40), (520, 104), (480, 360), (768, 360)], (76, 108, 84))
    c.box(286, 96, 200, 270, (206, 236, 240))
    for i in range(12):
        c.box(292 + i * 16, 100 + i * 37 % 60, 6, 240, (250, 254, 255) if i % 2 else (170, 216, 226), 3)
    c.box(0, 350, 768, 162, (50, 130, 130))
    for i in range(9):
        c.circle((286 + i * 25, 352 + 6 * math.sin(i * 2)), 24, (240, 250, 252))
    for i in range(22):
        c.box(i * 97 % 768, 390 + i * 41 % 116, 60, 3, (110, 184, 178), 1)
    for x, y, s, lean in ((40, 340, 250, 0.2), (130, 350, 170, -0.1), (730, 350, 260, -0.2), (640, 356, 160, 0.1)):
        c.palm(x, y, s, lean, (44, 130, 72))
    c.curve((560, 40), 70, 60, 0, 180, 6, (60, 100, 60)), c.curve((200, 20), 90, 70, 0, 180, 6, (60, 100, 60))
    if people:
        a = c.person(DRIVER, (276, 430), 25, ([(0.7, 0.9), (1.4, 0.2)], [(0.4, 1.2), (0.3, 1.7)]), (), "laugh", top=(230, 150, 50))
        c.person(FRIEND, (478, 430), 25, (UP, mirrored(UP)), (), "laugh")
        c.limb([(a[0][0] - 6, a[0][1] - 16), (a[1][0] - 14, a[1][1] + 62)], 6, DARK_WOOD), c.oval((a[1][0] - 18, a[1][1] + 74), 11, 24, WOOD)
    c.poly([(120, 408), (190, 432), (578, 432), (648, 408), (596, 482), (172, 482)], (196, 74, 50)), c.poly([(130, 418), (190, 440), (578, 440), (638, 418), (630, 428), (578, 450), (190, 450), (138, 428)], (250, 214, 130))
    c.oval((384, 484), 260, 9, (150, 214, 208))
    if not people:
        c.limb([(300, 396), (470, 450)], 8, DARK_WOOD), c.oval((286, 392), 24, 12, WOOD)


def _skating(c: Canvas, people: bool) -> None:
    c.sky((44, 48, 124), (140, 130, 206), (252, 196, 206), 290)
    c.stars(40, 120, 4), c.mountain(150, 320, 230, 220, (138, 140, 200)), c.mountain(600, 320, 260, 250, (124, 128, 192))
    c.box(0, 316, 768, 40, (232, 238, 252)), c.box(0, 346, 768, 166, (164, 204, 238)), c.oval((384, 350), 420, 14, (232, 238, 252))
    for x, tall in ((40, 140), (110, 100), (680, 110), (740, 150)):
        c.pine(x, 352, tall, (90, 130, 160), True)
    for i in range(7):
        c.curve((90 + i * 110, 430 + i * 53 % 60), 70, 18, 190 + i * 20, 330 + i * 10, 2.6, (226, 242, 255))
    points = [(20 + 728 * i / 12, 190 + 60 * math.sin(math.pi * i / 12)) for i in range(13)]
    c.limb(points, 3, (70, 66, 110))
    for i, (x, y) in enumerate(points):
        color = ((255, 226, 130), (255, 150, 170), (150, 230, 250))[i % 3]
        c.glow((x, y + 10), 28, color, 70), c.circle((x, y + 10), 6.5, color)
    if people:
        c.person(DRIVER, (250, 380), 25, (WIDE, [(1.4, 0.2), (2.6, -0.2)]), ([(-1.1, 1.5), (-2.6, 1.9)], [(0.2, 2.0), (0.0, 4.0)]), "laugh", lean=0.4, hat=(60, 130, 170), scarf=(250, 200, 80))
        c.person(FRIEND, (480, 380), 25, ([(-1.4, 0.2), (-2.4, -0.1)], mirrored(UP)), ([(-0.2, 2.0), (0.0, 4.0)], [(1.2, 1.3), (2.6, 1.0)]), "laugh", lean=-0.3, hat=(200, 80, 130), scarf=(110, 200, 190))
        for x, y in ((262, 490), (468, 490)):
            c.box(x - 22, y, 44, 4, (240, 244, 250), 2)
    else:
        for x in (300, 452):
            c.poly([(x - 34, 330), (x + 8, 330), (x + 12, 384), (x + 56, 398), (x + 56, 420), (x - 36, 420)], (250, 250, 252)), c.box(x - 36, 418, 92, 7, (110, 90, 100)), c.box(x - 40, 438, 104, 7, (206, 214, 226), 3)
            c.box(x - 26, 424, 8, 16, (206, 214, 226)), c.box(x + 36, 424, 8, 16, (206, 214, 226))
            for y in (344, 358, 372):
                c.limb([(x - 8, y), (x + 10, y + 5)], 4, (236, 74, 100))


SCENES: dict[str, Callable[[Canvas, bool], None]] = {
    "Azure Coast": _ice_cream, "Red Canyon": _canyon, "Silver Pass": _hut, "Dune Sea": _camels, "Lavender Hills": _picnic, "Pine Fjord": _coffee,
    "Salt Flats": _mirror, "Autumn Vale": _leaves, "Cherry Valley": _tea, "Glacier Road": _snowman, "Golden Prairie": _kite, "Coral Keys": _dive,
    "Emerald Highlands": _flock, "Misty Jungle": _canoe, "Crystal Lake": _skating,
    **FINALES,
}


class Postcards:
    """Paints each picture once: all of them while the game loads, or when one is needed."""

    MOMENT = 3.0    # of the moving pictures at which the photo is taken

    def __init__(self) -> None:
        self._pictures: dict[tuple[str, bool], Surface] = {}
        self._paint = Canvas().paint
        self._with_car: set[tuple[str, bool]] = set()

    def repaint(self, paint: tuple[int, int, int]) -> None:
        """Another car: the pictures that show it have to be made again."""
        if paint != self._paint:
            self._paint = paint
            for key in self._with_car:
                self._pictures.pop(key, None)

    def prepare(self) -> Iterator[None]:
        for stage in SCENES:
            for with_people in (False, True):
                self._get(stage, with_people)
                yield

    def place(self, stage: str) -> Surface:
        """What the passenger dreams of."""
        return self._get(stage, False)

    def photo(self, stage: str) -> Surface:
        """The two of them there."""
        return self._get(stage, True)

    def _get(self, stage: str, with_people: bool) -> Surface:
        if (stage, with_people) not in self._pictures:
            canvas = Canvas(self.MOMENT if with_people else 0.0)
            canvas.paint = self._paint
            SCENES[stage](canvas, with_people)
            if canvas.shows_car:
                self._with_car.add((stage, with_people))
            self._pictures[stage, with_people] = canvas.finish()
        return self._pictures[stage, with_people]
