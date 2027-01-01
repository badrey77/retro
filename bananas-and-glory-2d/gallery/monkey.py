"""The hero. About 84 units tall, which is 1.3 tiles."""
from __future__ import annotations

import math

from art import Paint, Pen, Rig, blob, bent, capsule, ellipse, leaf, moved, ribbon, rounded, spikes

FUR, FACE, DARK, RED = (150, 88, 44), (246, 200, 148), (46, 26, 26), (232, 58, 52)
COAT = Paint(FUR, grain=(3, 9, 0.16))


def _body() -> Pen:
    p = Pen()
    p.shape(blob((-14, -2), (-16, 12), (-11, 26), (0, 30), (11, 25), (15, 11), (12, -3), (0, -8)), COAT)
    p.shape(blob((2, -6), (0, 8), (4, 21), (12, 20), (17, 9), (14, -4)), FACE, inside=True)
    return p


def _scarf() -> Pen:
    p = Pen()
    p.shape(blob((-13, -3), (-12, 4), (0, 6), (13, 3), (14, -4), (1, -6)), RED)
    p.shape(ribbon(((-10, -2), (0, 1), (12, -2)), (1, 2, 1)), (255, 140, 110), inside=True)
    return p


def _scarf_end() -> Pen:
    p = Pen()
    p.shape(blob((2, 4), (-10, 5), (-24, 1), (-30, 4), (-27, -6), (-14, -6), (1, -5)), Paint(RED, 0.8))
    return p


def _head() -> Pen:
    p = Pen()
    # the far ear, the tuft, and the skull
    p.shape(spikes(((-9, 21), (-2, 25), (6, 24)), 3, 13, -5), COAT)
    p.shape(blob((-23, 2), (-21, 17), (-7, 27), (9, 26), (21, 15), (23, 1), (15, -12), (0, -16), (-16, -11)), COAT)
    # the light part of the face is a heart lying on its side
    p.shape(blob((24, 18), (14, 22), (5, 17), (3, 6), (-1, -2), (3, -14), (16, -16), (28, -6), (28, 8)), FACE, inside=True)
    return p


def _muzzle() -> Pen:
    p = Pen()
    p.shape(blob((4, -4), (8, 3), (19, 4), (28, 0), (29, -8), (20, -14), (8, -12)), Paint((252, 212, 164), 1.1))
    p.shape(ellipse(25, 0.5, 3.2, 2.0, -15), DARK, inside=True)
    return p


def _mouth(is_open: bool) -> Pen:
    p = Pen(lit=False)
    if is_open:
        p.shape(blob((12, -6), (20, -5), (25, -6), (22, -12), (15, -12)), (122, 28, 34), line=1.2, ink=DARK)
        p.shape(ellipse(18, -11.5, 4, 2.2), (240, 110, 110), inside=True)
    else:
        p.shape(ribbon(((11, -6), (17, -9), (25, -6.5)), (0.6, 2.2, 0.6)), DARK, line=0)
    return p


def _eyes(kind: str) -> Pen:
    p = Pen(line=1.3, lit=False)
    for x, w in ((20.5, 4.6), (9.5, 5.8)):
        if kind == "shut":
            p.shape(ribbon(((x - w, 7), (x, 10.5), (x + w, 7)), (1, 2.6, 1)), DARK, line=0)
        elif kind == "ouch":
            s = 1 if x < 15 else -1
            p.shape(ribbon(((x - w * s, 12), (x + w * s * 0.8, 8), (x - w * s, 4)), 2.4, is_smooth=False), DARK, line=0)
        else:
            p.shape(ellipse(x, 8, w, 7.4), (255, 255, 255), ink=DARK)
            p.shape(ellipse(x + 1.6, 7.4, w * 0.62, 5.0), DARK, inside=True)
            p.shape(ellipse(x + 2.8, 10, 1.5, 1.8), (255, 255, 255), inside=True)
    p.shape(ribbon(((3, 17.5), (9, 20), (14, 18)), (1, 3, 1)), (96, 50, 28), line=0)
    p.shape(ribbon(((18, 18.5), (22, 19.5), (25, 17)), (1, 2.6, 1)), (96, 50, 28), line=0)
    return p


def _ear() -> Pen:
    p = Pen()
    p.shape(ellipse(-2, 2, 8.5, 10), COAT)
    p.shape(ellipse(-1, 1.5, 5, 6.5), Paint((232, 158, 120)), inside=True)
    return p


def _limb(long: float, a: float, b: float) -> Pen:
    return Pen().shape(capsule((0, 0), (0, -long), a, b), COAT)


def _hand() -> Pen:
    return Pen().shape(blob((-5, 2), (-6, -5), (0, -9), (6, -5), (5, 2)), FACE)


def _foot() -> Pen:
    return Pen().shape(blob((-7, 3), (-8, -4), (0, -5), (14, -5), (16, 0), (8, 4), (0, 5)), FACE)


def _run(t: float) -> dict:
    a = t * math.tau
    s, c = math.sin(a), math.cos(a)
    hop = abs(math.sin(a))
    return {"root": (0, 0, 5 * hop, 1 + 0.03 * hop), "body": -14, "head": 10 + 3 * math.sin(a * 2),
            "leg1": 48 * s, "shin1": -18 - 52 * max(0, c), "foot1": 10 * s, "leg2": -48 * s, "shin2": -18 - 52 * max(0, -c), "foot2": -10 * s,
            "arm1": -58 * s, "fore1": 62, "arm2": 58 * s, "fore2": 62,
            "tail1": -18 + 10 * math.sin(a * 2), "tail2": 8 * math.sin(a * 2 - 1), "tail3": 10 * math.sin(a * 2 - 2), "tail4": 12 * math.sin(a * 2 - 3), "scarf": -12 + 14 * math.sin(a * 2)}


def _stand(t: float) -> dict:
    s = math.sin(t * math.tau)
    return {"root": (0, 0, 0, 1 + 0.018 * s), "head": 2 * s, "arm1": 8 + 3 * s, "fore1": 20, "arm2": -12 - 3 * s, "fore2": 22,
            "tail1": 6 * s, "tail2": 9 * math.sin(t * math.tau - 0.8), "tail3": 12 * math.sin(t * math.tau - 1.6), "tail4": 14 * math.sin(t * math.tau - 2.4), "scarf": 34 + 4 * s}


def _climb(t: float) -> dict:
    s = math.sin(t * math.tau)
    return {"body": 0, "head": 8, "arm1": 92 + 20 * s, "fore1": 30, "arm2": 140 - 22 * s, "fore2": 20, "leg1": 42 + 24 * s, "shin1": -70, "leg2": 42 - 24 * s, "shin2": -70, "tail1": -25, "scarf": 50}


def _cheer(t: float) -> dict:
    a = t * math.tau
    up = abs(math.sin(a))
    return {"root": (0, 0, 20 * up, 0.94 + 0.1 * up), "head": 8 * math.sin(a), "arm1": -140 - 18 * math.sin(a * 2), "fore1": -20, "arm2": 140 + 18 * math.sin(a * 2), "fore2": 20,
            "leg1": 20 * up, "shin1": -40 * up, "leg2": -14 * up, "shin2": -30 * up, "tail1": 20 * math.sin(a), "tail3": 20 * math.sin(a), "scarf": 30 * up}


def make_monkey() -> Rig:
    r = Rig(density=2.0)
    r.bone("root", None, 0, 0)
    r.bone("body", "root", 0, 25)
    r.bone("head", "body", 4, 38)
    for i, x in ((1, -4), (2, 6)):                # 1 is the near side, 2 the far side
        r.bone(f"leg{i}", "body", x, -3)
        r.bone(f"shin{i}", f"leg{i}", 0, -9)
        r.bone(f"foot{i}", f"shin{i}", 0, -8)
    for i, x in ((1, -5), (2, 9)):
        r.bone(f"arm{i}", "body", x, 20)
        r.bone(f"fore{i}", f"arm{i}", 0, -13)
        r.bone(f"hand{i}", f"fore{i}", 0, -12)
    r.bone("tail1", "body", -11, -1, 96)
    for i, turn in ((2, -26), (3, -42), (4, -24), (5, 34)):
        r.bone(f"tail{i}", f"tail{i - 1}", 0, 12, turn)
    r.bone("scarf", "body", -8, 27)
    for i, (a, b) in enumerate(((4.8, 4.5), (4.5, 4.2), (4.2, 3.9), (3.9, 3.7), (3.7, 4.4)), 1):
        r.part(f"tail{i}", Pen().shape(capsule((0, 0), (0, 12), a, b), COAT), 0)
    for i, group in ((2, 1), (1, 9)):
        r.part(f"arm{i}", _limb(13, 6.2, 5.2), group)
        r.part(f"fore{i}", _limb(12, 5.2, 4.8), group)
        r.part(f"hand{i}", _hand(), group)
    for i, group in ((2, 1), (1, 2)):
        r.part(f"leg{i}", _limb(9, 7.5, 6.5), group)
        r.part(f"shin{i}", _limb(8, 6.2, 5.2), group)
        r.part(f"foot{i}", _foot(), group)
    r.part("scarf", _scarf_end(), 1)
    r.part("body", _body(), 2)
    scarf = _scarf()
    r.part("scarf", Pen().add(scarf, 8, 0), 3)
    r.part("head", _head(), 5)
    r.part("head", _muzzle(), 6)
    awake, loud = ("stand", "run", "climb", "fall", "jump", "spin"), ("jump", "fall", "cheer", "hurt", "spin")
    r.part("head", _mouth(True), 7, loud)
    r.part("head", _mouth(False), 7, ("stand", "run", "climb"))
    r.part("head", _eyes("open"), 7, awake)
    r.part("head", _eyes("shut"), 7, ("cheer",))
    r.part("head", _eyes("ouch"), 7, ("hurt",))
    r.part("head", Pen().add(_ear(), -15, 2), 8)
    r.clip("stand", 2.0, _stand)
    r.clip("run", 0.46, _run)
    r.clip("climb", 0.6, _climb)
    r.clip("cheer", 0.7, _cheer)
    r.clip("jump", 0.3, {0: {"body": -8, "head": 12, "arm1": -128, "fore1": -25, "arm2": 118, "fore2": 25, "leg1": 50, "shin1": -85, "leg2": -28, "shin2": -35, "foot2": -30, "tail1": -30, "scarf": -30}}, loops=False)
    r.clip("fall", 0.5, lambda t: {"body": 4, "head": -8, "arm1": -112 - 16 * math.sin(t * math.tau * 2), "fore1": -25, "arm2": 112 + 16 * math.sin(t * math.tau * 2), "fore2": 25, "leg1": 32, "shin1": -50,
                                   "leg2": -18, "shin2": -30, "tail1": -45, "tail2": -20, "tail3": 30, "scarf": -62})
    r.clip("spin", 0.3, lambda t: {"head": 4, "arm1": -92, "fore1": 4, "arm2": 92, "fore2": -4, "leg1": 22, "shin1": -44, "leg2": -10, "shin2": -20, "tail1": 4, "tail2": 18, "tail3": 30, "tail4": 14, "scarf": -8})
    r.clip("hurt", 0.4, lambda t: {"body": 22, "head": 14, "arm1": -95, "fore1": -35, "arm2": 105, "fore2": 10, "leg1": 58, "shin1": -30, "leg2": 32, "shin2": -20, "tail1": -20, "scarf": -40})
    return r
