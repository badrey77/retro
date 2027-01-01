"""What lies and stands around in every world."""
from __future__ import annotations

import math

import numpy as np

from art import Paint, Pen, blob, box, capsule, circle, drop, ellipse, leaf, moved, ribbon, rounded, shaded, smooth, star, turned

WOOD, YELLOW = Paint((186, 124, 72), grain=(16, 3, 0.25)), (255, 214, 48)
DARK = (52, 30, 24)


def banana(color=YELLOW, tip=(112, 76, 34)) -> Pen:
    """Its middle is (0, 0)."""
    p = Pen()
    p.shape(blob((-19, 11), (-14, 12.5), (-11, 4), (-2, -2), (9, 0), (18, 8), (21, 5), (15, -8), (2, -15), (-11, -11), (-18, 0)), Paint(color, 1.2, bottom=(255, 176, 30)))
    p.shape(ribbon(((-15, 5), (-8, -5), (3, -9), (17, -1)), (0.5, 2.2, 0.5)), (222, 150, 24), inside=True)
    p.shape(box(-24, 7, -12, 16), tip, inside=True).shape(ellipse(20, 6, 3.6, 3.4), tip, inside=True)
    return p


def golden_banana() -> Pen:
    p = Pen(line=3).add(banana((255, 226, 92), (255, 246, 190)), size=1.45)
    p.shape(star(-4, -6, 7, 4, 0.28), Paint((255, 255, 240), 0, glow=1), line=0)
    return p


def heart() -> Pen:
    a = np.linspace(0, math.tau, 48, endpoint=False)
    path = np.stack((17 * np.sin(a) ** 3, 14 * np.cos(a) - 5.5 * np.cos(2 * a) - 2.2 * np.cos(3 * a) - np.cos(4 * a) + 2), 1)
    p = Pen().shape(path, Paint((246, 54, 82), 1.3))
    p.shape(ellipse(-7.5, 8, 3.6, 2.4, 35), (255, 210, 210), inside=True)
    return p


def totem(is_on: bool = False) -> Pen:
    """A checkpoint. 105 units high; it lights up when somebody passes."""
    p = Pen()
    for i, (color, w) in enumerate((((214, 92, 62), 21), ((244, 188, 74), 23), ((72, 168, 156), 20))):
        y = i * 29
        p.shape(rounded(((-w, y), (w, y), (w - 2, y + 30), (-w + 2, y + 30)), 7), Paint(color, 0.9, grain=(5, 12, 0.18)))
        for x in (-8, 8):
            p.shape(ellipse(x, y + 18, 5, 5.5), Paint((255, 250, 226) if is_on else (232, 222, 200), 0, glow=0.6 * is_on), inside=True)
            p.shape(ellipse(x + 1.5, y + 17.5, 2.2, 3), Paint(DARK, 0), inside=True)
        if i == 1:
            p.shape(blob((-9, y + 8), (0, y + 11), (9, y + 8), (0, y + 2)), (150, 40, 36), inside=True)
        else:
            p.shape(ribbon(((-9, y + 7), (0, y + 4), (9, y + 7)), 3), DARK, inside=True)
    for side in (-1, 1):
        p.shape(leaf((side * 17, 74), (side * 40, 92), 15, side * -4), (84, 176, 84))
    p.shape(blob((-13, 86), (-15, 94), (0, 97), (15, 94), (13, 86)), (120, 84, 62))
    if is_on:
        p.shape(drop(0, 104, 11, 28), Paint((255, 142, 36), 0.5, glow=0.8), ink=(200, 60, 20)).shape(drop(0, 102, 6, 15), Paint((255, 236, 130), 0, glow=1), inside=True)
    return p


def goal() -> Pen:
    """A gate with a bunch of bananas. 190 units high."""
    p = Pen()
    for side in (-1, 1):
        p.shape(ribbon(((side * 62, 0), (side * 58, 70), (side * 64, 150)), (19, 15, 17)), Paint((150, 98, 60), grain=(3, 16, 0.3)))
        for y in (40, 104):
            p.shape(rounded(box(side * 60 - 12, y, side * 60 + 12, y + 9), 3), Paint((240, 196, 92)))
    p.shape(ribbon(((-88, 148), (0, 162), (88, 148)), (15, 19, 15)), Paint((168, 110, 66), grain=(16, 3, 0.3)))
    for x in range(-70, 71, 20):
        p.shape(leaf((x, 156 - abs(x) * 0.06), (x + x * 0.3, 186 - abs(x) * 0.15), 17, 3), Paint((92, 184, 74), bottom=(44, 130, 64)))
    for i, x in enumerate((-26, 24, -10, 10, 0)):
        p.add(banana(), x, 120 - (i > 1) * 9 - (i > 3) * 7, 0.95, turn=-38 + i * 19 if x else 0)
    p.shape(rounded(box(-5, 126, 5, 156), 3), (112, 76, 34))
    return p


def spring() -> Pen:
    """A mushroom that throws people into the air. 40 units high."""
    p = Pen()
    p.shape(blob((-11, 0), (-9, 15), (-10, 22), (10, 22), (9, 15), (12, 0), (0, -2)), Paint((255, 236, 204)))
    p.shape(blob((-29, 17), (-26, 31), (-10, 41), (10, 41), (26, 31), (29, 17), (14, 13), (-14, 13)), Paint((240, 62, 74), 1.2))
    for x, y, a, b in ((-15, 29, 6, 5), (4, 35, 7.5, 4.5), (19, 25, 5, 4.5), (-3, 20, 4, 3)):
        p.shape(ellipse(x, y, a, b), (255, 244, 226), inside=True)
    return p


def sign() -> Pen:
    p = Pen()
    p.shape(rounded(box(-4.5, 0, 4.5, 40), 2), WOOD)
    p.shape(rounded(((-27, 29), (26, 27), (28, 58), (-26, 60)), 5), WOOD)
    for y, a, b in ((50, -18, 18), (43, -18, 12), (36, -18, 15)):
        p.shape(capsule((a, y), (b, y), 1.5), (112, 66, 36), inside=True)
    return p


def lamp() -> Pen:
    """A crystal that shines, in a holder somebody left here."""
    p = Pen()
    for x, high, lean, k in ((-11, 34, -9, -0.12), (12, 38, 9, -0.06), (0, 56, 1, 0.05)):
        p.shape([(x - 7, 4), (x - 8 + lean * 0.6, high * 0.62), (x + lean, high), (x + 8 + lean * 0.6, high * 0.66), (x + 7, 4)], Paint(shaded((96, 226, 240), k), 0.7, glow=0.55))
        p.shape([(x - 7, 4), (x - 8 + lean * 0.6, high * 0.62), (x + lean, high), (x - 1 + lean * 0.5, high * 0.58), (x - 1, 4)], Paint((214, 255, 252), 0), inside=True, opacity=0.75)
    p.shape(rounded([(-22, 0), (-19, 13), (19, 13), (22, 0)], 4), Paint((150, 104, 76), grain=(14, 3, 0.25)))
    p.shape(box(-30, 5, 30, 8.5), (226, 176, 110), inside=True)
    return p


def glow() -> Pen:
    return Pen(lit=False).shape(circle(0, 0, 15), Paint((255, 255, 255), 0), soft=12)


def spark() -> Pen:
    return Pen(line=0, lit=False).shape(star(0, 0, 13, 4, 0.36), (255, 255, 255))


def dust() -> Pen:
    p = Pen(line=0)
    for x, y, r in ((-8, 0, 10), (6, 3, 11), (0, 9, 8)):
        p.shape(circle(x, y, r), Paint((250, 244, 230), 0.6), opacity=0.9)
    return p


def water_drop() -> Pen:
    return Pen(line=1.5).shape(drop(0, 0, 7, 15), Paint((150, 226, 240)))


def ring() -> Pen:
    p = Pen(line=0, lit=False)
    outer, inner = circle(0, 0, 34), circle(0, 0, 29)
    return p.shape(np.concatenate((outer, outer[:1], inner[:1], inner[::-1])), (255, 255, 255), soft=1.0)


def badge() -> Pen:
    """The icon of the game: a face that has seen a banana."""
    fur, face = Paint((150, 92, 52), grain=(6, 10, 0.16)), (246, 206, 158)
    p = Pen(line=3).shape(rounded(box(-64, -64, 64, 64), 24), Paint((74, 186, 176), 0.25, bottom=(38, 118, 140)))
    for side in (-1, 1):
        p.shape(ellipse(side * 42, 8, 17, 18), fur).shape(ellipse(side * 43, 7, 9, 10), (238, 160, 130), inside=True)
    for x, lean in ((-9, -8), (1, 2), (10, 11)):
        p.shape(leaf((x, 36), (x + lean, 62), 11, 2), fur)
    p.shape(ellipse(0, 11, 42, 39), fur)
    p.shape(blob((-28, 14), (-16, 31), (0, 22), (16, 31), (28, 14), (26, -12), (0, -24), (-26, -12)), face, inside=True)
    for x in (-13, 13):
        p.shape(ellipse(x, 13, 10.5, 12), (255, 255, 255), line=1.6).shape(ellipse(x + 1, 9, 5, 6.5), Paint((44, 26, 34), 0), inside=True).shape(circle(x + 3, 12, 2), Paint((255, 255, 255), 0), inside=True)
    p.shape(ellipse(0, -3, 6, 4), (70, 40, 40), line=0)
    return p.add(banana(), 2, -25, 2.2)


FOR_ENGINE = {"b": (banana, 2.0), "G": (golden_banana, 2.0), "h": (heart, 2.0), "C": (totem, 2.0), "C+": (lambda: totem(True), 2.0), "F": (goal, 1.75), "o": (spring, 2.0), "*": (lamp, 2.0), "sign": (sign, 2.0),
              "glow": (glow, 2.0), "spark": (spark, 2.0), "dust": (dust, 1.5), "drop": (water_drop, 2.0), "ring": (ring, 2.0)}
DRAWINGS = {"banana": banana, "golden-banana": golden_banana, "heart": heart, "totem": totem, "totem-lit": lambda: totem(True), "goal": goal, "spring": spring, "lamp": lamp, "sign": sign, "badge": badge}
