"""Those who do not like visitors. Facing right, clips calm, angry and tired."""
from __future__ import annotations

import math

from art import Paint, Pen, Rig, blob, capsule, circle, ellipse, leaf, ribbon, spikes

DARK, WHITE = (38, 24, 34), (255, 255, 255)


def _eye(p: Pen, x: float, y: float, r: float, color=(255, 232, 110), lid=None, look: float = 0.3) -> Pen:
    """lid: the colour of an angry eyelid."""
    p.shape(ellipse(x, y, r, r * 1.1), Paint(color, 0), line=1.3, ink=DARK)
    p.shape(ellipse(x + r * look, y - r * 0.1, r * 0.45, r * 0.62), Paint(DARK, 0), inside=True)
    p.shape(ellipse(x + r * (look + 0.18), y + r * 0.35, r * 0.2, r * 0.2), Paint(WHITE, 0), inside=True)
    if lid:
        p.shape(blob((x - r * 1.5, y + r * 1.6), (x + r * 1.5, y + r * 1.6), (x + r * 1.5, y + r * 0.1), (x - r * 1.5, y + r * 1.0)), Paint(lid, 0), inside=True)
    return p


def make_snake() -> Rig:
    """Made of beads on a wave. 32 units high."""
    coat, belly, mark = (226, 72, 66), (255, 222, 130), (255, 196, 56)
    r = Rig(density=2.0)
    r.bone("root", None, 0, 0)
    n = 7
    for i in range(n):
        r.bone(f"s{i}", "root", 14 - i * 8.5, 8)
        size = 8.6 - i * 0.85 if i else 8.6
        p = Pen().shape(ellipse(0, 0, size * 1.05, size), coat)
        p.shape(ellipse(0, -size * 1.05, size, size * 0.6), belly, inside=True)
        if i % 2:
            p.shape(ellipse(0, size * 0.75, size * 0.55, size * 0.5), mark, inside=True)
        r.part(f"s{i}", p, 1)
    r.bone("neck", "root", 16, 12)
    r.part("neck", Pen().shape(capsule((0, -2), (4, 10), 8, 7), coat), 1)
    r.bone("head", "neck", 6, 13)
    r.bone("tongue", "head", 17, 0)
    r.part("tongue", Pen(line=1.2).shape(ribbon(((-4, 0), (4, 1), (10, -1)), (2.4, 2)), (255, 80, 110)).shape(ribbon(((8, -1), (14, 3)), 1.8), (255, 80, 110)).shape(ribbon(((8, -1), (14, -4)), 1.8), (255, 80, 110)), 0)
    p = Pen().shape(blob((-11, 2), (-7, 11), (4, 12), (16, 5), (19, -1), (12, -7), (-4, -8)), coat)
    p.shape(blob((-8, -6), (4, -2), (19, -1), (14, -9), (0, -12)), belly, inside=True)
    p.shape(ribbon(((3, -4), (11, -4.5), (18, -1)), (0.8, 1.8, 0.8)), DARK, inside=True)
    r.part("head", _eye(p, 4, 7.5, 4.8, lid=(178, 42, 52)), 2)

    def crawl(t: float) -> dict:
        a = t * math.tau
        wave = {f"s{i}": (0, 0, 4.5 * max(0, math.sin(a - i * 0.95)), 1) for i in range(1, n)}
        return wave | {"neck": (4 * math.sin(a), 0, 1.5 * math.sin(a), 1), "head": -3 * math.sin(a), "tongue": (0, -12 + 12 * (math.sin(a * 2) > 0.2), 0, 1)}
    for name in ("calm", "angry", "tired"):
        r.clip(name, 0.8, crawl)
    return r


def make_boar() -> Rig:
    """62 units high, and heavy in front."""
    coat, dark, snout = Paint((124, 84, 70), grain=(4, 11, 0.30)), (78, 50, 50), (228, 146, 132)
    r = Rig(density=2.0)
    r.bone("root", None, 0, 0)
    r.bone("body", "root", 0, 30)
    for name, x in (("a", 15), ("b", -19)):
        for i, dx in ((1, 0), (2, 7)):
            r.bone(f"{name}{i}", "body", x + dx, -10)
            p = Pen().shape(capsule((0, 2), (0, -12), 7, 5), coat if i == 1 else (96, 62, 56))
            p.shape(blob((-5.5, -12), (-5.5, -20), (6, -20), (5.5, -12)), Paint(dark))
            r.part(f"{name}{i}", p, 3 if i == 1 else 0)
    r.bone("tail", "body", -32, 6)
    r.part("tail", Pen().shape(ribbon(((2, 0), (-8, 4), (-10, -3), (-16, -2)), (4, 3, 5)), (96, 62, 56)), 0)
    p = Pen().shape(spikes(((-28, 13), (-12, 21), (10, 24), (20, 17)), 8, 12, -6), dark)
    p.shape(blob((-33, 2), (-29, 15), (-10, 21), (12, 24), (24, 12), (23, -8), (8, -15), (-14, -13), (-29, -10)), coat)
    p.shape(blob((-26, -8), (-10, -6), (10, -8), (20, -16), (-10, -20)), (170, 122, 98), inside=True)
    r.part("body", p, 2)
    r.bone("head", "body", 21, 2)
    p = Pen().shape(leaf((-7, 10), (-14, 28), 12, 2), dark)
    p.shape(blob((-14, 2), (-8, 15), (6, 15), (18, 5), (25, -3), (22, -13), (8, -14), (-8, -12)), coat)
    p.shape(blob((17, 4), (27, 0), (27, -12), (18, -14), (15, -5)), Paint(snout))
    p.shape(ellipse(24, -2.5, 1.5, 2.3), Paint(DARK, 0), inside=True).shape(ellipse(24, -8.5, 1.5, 2.3), Paint(DARK, 0), inside=True)
    p.shape(blob((9, -12), (14, -11), (19, -3), (17, 4), (13, -3)), Paint((255, 246, 222)))
    _eye(p, 5, 5, 5, lid=dark)
    p.shape(leaf((-3, 11), (-1, 30), 13, 3), coat)
    r.part("head", p, 4)

    def trot(fast: float):
        def pose(t: float) -> dict:
            a = t * math.tau
            s = math.sin(a) * 30 * fast
            return {"root": (0, 0, 3 * fast * abs(math.sin(a)), 1), "body": 3 * fast * math.sin(a), "head": -6 * (fast > 1) - 4 * math.sin(a), "a1": s, "a2": -s, "b1": -s, "b2": s, "tail": 20 * math.sin(a * 2)}
        return pose
    r.clip("calm", 0.8, trot(0.8))
    r.clip("angry", 0.3, trot(1.5))
    r.clip("tired", 0.9, lambda t: {"head": -16 + 5 * math.sin(t * math.tau), "body": (0, 0, 0, 1 + 0.05 * math.sin(t * math.tau))})
    return r


def make_bat() -> Rig:
    coat, wing = Paint((112, 78, 168), grain=(3, 6, 0.15)), (168, 110, 206)
    r = Rig(density=2.0)
    r.bone("root", None, 0, 0)
    r.bone("body", "root", 0, 20)
    for i, x, group, color in ((2, 5, 0, (122, 78, 160)), (1, -3, 3, wing)):
        r.bone(f"wing{i}", "body", x, 4)
        r.bone(f"tip{i}", f"wing{i}", -22, 6)
        r.part(f"wing{i}", Pen().shape(blob((4, 4), (-10, 10), (-24, 9), (-23, -6), (-12, -7), (2, -7)), Paint(color, 0.7)), group)
        r.part(f"tip{i}", Pen().shape(blob((3, 3), (-10, 3), (-25, -6), (-17, -8), (-14, -15), (-8, -10), (2, -13)), Paint(color, 0.7)), group)
    p = Pen()
    for x, lean in ((-5, -4), (8, 4)):
        p.shape(leaf((x, 10), (x + lean, 30), 11), coat)
    p.shape(ellipse(1, 1, 15.5, 15), coat)
    p.shape(ellipse(6, -6, 9, 9), (196, 160, 226), inside=True)
    _eye(p, 9.5, 5, 4.6, lid=(82, 52, 130))
    _eye(p, -0.5, 5, 5.2, lid=(82, 52, 130))
    p.shape(ribbon(((0, -4), (6, -6), (12, -3.5)), (0.8, 2, 0.8)), DARK, line=0)
    for x in (3, 9):
        p.shape(blob((x - 1.6, -4.6), (x + 1.6, -4.6), (x, -9.5)), Paint(WHITE, 0), line=0.9)
    r.part("body", p, 2)

    def flap(t: float) -> dict:
        s, lag = math.sin(t * math.tau), math.sin(t * math.tau - 0.9)
        return {"root": (0, 0, -4 * s, 1), "wing1": -38 * s, "tip1": -34 * lag, "wing2": -38 * s - 12, "tip2": -34 * lag, "body": 4 * lag}
    for name in ("calm", "angry", "tired"):
        r.clip(name, 0.34, flap)
    return r


def make_toucan() -> Rig:
    coat, bib = Paint((44, 46, 74), grain=(4, 4, 0.15)), (255, 244, 214)
    r = Rig(density=2.0)
    r.bone("root", None, 0, 0)
    r.bone("body", "root", 0, 20)
    r.part("body", Pen().shape(blob((-12, 4), (-34, 7), (-38, -1), (-32, -6), (-12, -6)), (60, 62, 98)), 1)
    for i, group, color in ((2, 0, (40, 42, 68)), (1, 3, (70, 74, 118))):
        r.bone(f"wing{i}", "body", -2 + 4 * (i == 2), 5)
        r.part(f"wing{i}", Pen().shape(blob((8, 2), (-4, 7), (-22, 20), (-28, 34), (-14, 31), (-12, 24), (-4, 24), (0, 15), (8, 10)), Paint(color, 0.8)), group)
    p = Pen().shape(blob((-20, 0), (-10, 11), (6, 15), (18, 20), (27, 14), (25, 2), (12, -10), (-8, -10)), coat)
    p.shape(blob((10, 4), (16, 13), (27, 12), (30, 0), (16, -12), (6, -6)), bib, inside=True)
    r.part("body", p, 2)
    r.bone("beak", "body", 24, 9)
    b = Pen().shape(blob((-3, -4), (4, -9), (18, -11), (24, -12), (16, -5), (0, 0)), (226, 96, 40))
    b.shape(blob((-4, 1), (-1, 8), (14, 9), (26, 1), (29, -9), (23, -6), (10, -3), (-2, -3)), Paint((255, 172, 40), bottom=(255, 120, 36)))
    b.shape(blob((20, 8), (32, 0), (30, -12), (22, -7), (23, 0)), DARK, inside=True)
    r.part("beak", b, 2)
    r.part("body", _eye(Pen().shape(ellipse(18.5, 12.5, 6, 6), Paint((90, 190, 236), 0.6), line=0), 19, 12.5, 3.6, WHITE), 4)

    def flap(t: float) -> dict:
        s = math.sin(t * math.tau)
        return {"root": (0, 0, -3 * s, 1), "wing1": 48 + 62 * s, "wing2": 40 + 62 * s, "body": 3 * s, "beak": -3 * s}
    for name in ("calm", "angry", "tired"):
        r.clip(name, 0.42, flap)
    return r


def make_frog() -> Rig:
    """Round and wide, with its eyes on top. 50 units high; most of its life it waits for the next leap."""
    coat, far, belly = Paint((62, 178, 150), grain=(5, 5, 0.18)), (38, 126, 122), (232, 246, 190)
    r = Rig(density=2.0)
    r.bone("root", None, 0, 0)
    r.bone("body", "root", 0, 17)
    for i, x, group, color in ((2, -6, 0, far), (1, -13, 3, coat)):
        r.bone(f"thigh{i}", "body", x, -3, 62)
        r.bone(f"shin{i}", f"thigh{i}", 0, -17, -128)
        r.bone(f"toes{i}", f"shin{i}", 0, -15, 66)
        r.part(f"thigh{i}", Pen().shape(capsule((0, 0), (0, -16), 9, 6.5), color), group)
        r.part(f"shin{i}", Pen().shape(capsule((0, 0), (0, -15), 5.5, 4), color), group)
        r.part(f"toes{i}", Pen().shape(blob((-6, 2), (-5, -4), (12, -5), (17, -1), (6, 4)), (255, 168, 66)), group)
    for i, x, group, color in ((2, 15, 0, far), (1, 8, 3, coat)):
        r.bone(f"arm{i}", "body", x, -5, 8)
        r.part(f"arm{i}", Pen().shape(capsule((0, 0), (0, -9), 5, 4), color).shape(blob((-5, -9), (-4, -14), (9, -14), (10, -10), (2, -7)), (255, 168, 66)), group)
    p = Pen().shape(blob((-25, -6), (-22, 8), (-6, 18), (14, 19), (27, 8), (26, -5), (10, -12), (-14, -12)), coat)
    p.shape(blob((-16, -14), (4, -4), (28, 1), (34, -10), (8, -20)), belly, inside=True)
    for x, y, a in ((-14, 7, 4), (-5, 12, 3.2), (-17, 0, 2.4)):
        p.shape(ellipse(x, y, a * 1.2, a), (28, 112, 120), inside=True)
    p.shape(ribbon(((6, 3), (17, 0.5), (29, 5)), (0.8, 2.4, 0.8)), DARK, inside=True)
    r.part("body", p, 2)
    for x, y, a, group in ((18, 20, 7, 1), (5, 20, 8.4, 4)):
        e = Pen().shape(ellipse(x, y, a + 2.4, a + 1.8), coat)
        r.part("body", _eye(e, x + 1.5, y + 0.5, a - 1.4, (255, 214, 92)), group)

    def wait(t: float) -> dict:
        s = math.sin(t * math.tau)
        return {"body": (0, 0, 0.5 * s, 1 + 0.03 * s)}

    def leap(t: float) -> dict:
        s = math.sin(t * math.tau)
        return {"root": 10, "body": (0, 0, 0, 1.07), "thigh1": -66 + 5 * s, "shin1": 92, "toes1": -60, "thigh2": -58 - 5 * s, "shin2": 92, "toes2": -60, "arm1": 46, "arm2": 58}
    r.clip("calm", 1.1, wait)
    r.clip("angry", 0.5, leap)
    r.clip("tired", 0.5, {0: {"body": (0, 0, -4, 0.86), "thigh1": 8, "thigh2": 8}, 0.6: {}}, loops=False)
    return r


def make_spider() -> Rig:
    """Round, striped, on eight thin legs. 48 units high, and it hangs on a thread that the engine draws."""
    coat, leg, far, stripe = Paint((240, 124, 54), grain=(3, 5, 0.15)), (92, 46, 66), (64, 34, 58), (112, 44, 62)
    r = Rig(density=2.0)
    r.bone("root", None, 0, 0)
    r.bone("body", "root", 0, 24)
    # near legs in front, far ones behind; the knees are higher than the back
    for i, (x, out, knee) in enumerate(((-12, -122, 104), (-8, -96, 66), (13, 122, -104), (11, 96, -66), (-9, -142, 112), (10, 142, -112), (-9, -106, 88), (11, 106, -88))):
        near = i < 4
        r.bone(f"leg{i}", "body", x, 0, out)
        r.bone(f"foot{i}", f"leg{i}", 0, -27, knee)
        r.part(f"leg{i}", Pen().shape(capsule((0, 0), (0, -27), 2.9, 2.3), leg if near else far), 3 if near else 0)
        r.part(f"foot{i}", Pen().shape(blob((-2.5, 2), (-2, -14), (0, -29), (2, -14), (2.5, 2)), leg if near else far), 3 if near else 0)
    p = Pen().shape(ellipse(-2, 3, 21, 19.5), coat)
    for k in (-15, -4, 7):
        p.shape(ribbon(((k - 5, 26), (k - 7, 8), (k - 2, -3)), (7, 5, 0)), stripe, inside=True)
    p.shape(ellipse(2, -19, 20, 11), (255, 206, 142), inside=True)
    r.part("body", p, 2)
    r.bone("head", "body", 7, -3)
    h = Pen(line=2).shape(ellipse(1, 0, 13.5, 11.5), coat)
    for x in (-1, 7):
        h.shape(blob((x - 2.2, -7), (x + 2.2, -7), (x + 0.5, -14)), Paint(WHITE, 0), line=1.1)
    _eye(h, 9, 2.5, 5, WHITE, lid=(206, 88, 44))
    _eye(h, -1.5, 3, 5.8, WHITE, lid=(206, 88, 44))
    h.shape(circle(-7, 10, 2.4), DARK, line=0).shape(circle(4, 11.5, 2.4), DARK, line=0)
    r.part("head", h, 4)

    def sway(much: float, spread: float):
        def pose(t: float) -> dict:
            a = t * math.tau
            legs = {}
            for i in range(8):
                side = -1 if i in (0, 1, 4, 6) else 1
                legs[f"leg{i}"] = side * spread + 0.6 * much * math.sin(a + i * 1.3)
                legs[f"foot{i}"] = -side * spread * 0.5 + 0.8 * much * math.sin(a + i * 1.3 - 0.8)
            return legs | {"body": 2 * math.sin(a), "head": -3 * math.sin(a - 1)}
        return pose
    r.clip("calm", 1.3, sway(6, 0))
    r.clip("angry", 0.16, sway(7, 22))
    r.clip("tired", 0.7, sway(9, -8))
    return r


def make_snail() -> Rig:
    """52 units high without its horns. The shell wears the colours of thorns, and that is meant as a warning."""
    skin, shell = Paint((250, 196, 158), grain=(5, 4, 0.12)), Paint((122, 78, 150), grain=(5, 5, 0.2))
    r = Rig(density=2.0)
    r.bone("root", None, 0, 0)
    r.bone("foot", "root", 0, 0)
    p = Pen().shape(blob((-40, 1), (-26, 11), (4, 15), (24, 16), (33, 7), (30, 0), (-4, -2)), skin)
    p.shape(blob((-40, -2), (0, 4), (34, 3), (34, -8), (-40, -8)), (222, 138, 128), inside=True)
    r.part("foot", p, 1)
    r.bone("shell", "foot", -7, 9)
    s = Pen()
    for a, high in ((78, 40), (46, 42), (14, 46), (-18, 44), (-50, 40)):       # crystals, behind the shell
        u, v = -math.sin(math.radians(a)), math.cos(math.radians(a))
        w = (-v * 8, u * 8)
        base, tip = (u * 14, 14 + v * 14), (u * high, 14 + v * high)
        s.shape([(base[0] + w[0], base[1] + w[1]), tip, (base[0] - w[0], base[1] - w[1])], Paint((168, 84, 160), 0.7, glow=0.2))
        s.shape([(u * high * 0.74 + w[0], 14 + v * high * 0.74 + w[1]), tip, (u * high * 0.74 - w[0], 14 + v * high * 0.74 - w[1])], (255, 132, 122), inside=True)
    s.shape(blob((-23, 2), (-22, 22), (-4, 36), (17, 29), (23, 10), (17, 0), (-8, -3)), shell)
    turn = [(2 + math.cos(k) * (15 - k * 1.5), 15 + math.sin(k) * (14 - k * 1.45)) for k in (i * 0.5 - 1.2 for i in range(19))]
    s.shape(ribbon(turn, (4.5, 3.5, 1.5)), (206, 150, 222), inside=True)
    r.part("shell", s, 2)
    r.bone("head", "foot", 26, 8)
    for i, x, high, group in ((2, 7, 21, 0), (1, 0, 24, 4)):
        r.bone(f"horn{i}", "head", x, 8, -10)
        r.part(f"horn{i}", _eye(Pen().shape(capsule((0, 0), (0, high), 3.2, 2.6), skin), 1.5, high + 3, 5.4, WHITE, lid=(222, 138, 128)), group)
    h = Pen().shape(blob((-12, -7), (-9, 8), (3, 13), (14, 6), (15, -3), (4, -8)), skin)
    h.shape(ribbon(((5, -1), (10, -2.5), (15, 0)), (0.8, 2, 0.8)), DARK, inside=True)
    h.shape(ellipse(4, 2, 3, 2), (240, 140, 128), inside=True)
    r.part("head", h, 3)

    def creep(t: float) -> dict:
        a = t * math.tau
        k = math.sin(a)
        return {"foot": (0, 0, 0, 1 + 0.05 * k), "shell": (3 * math.sin(a - 0.8), 1.5 * k, 0, 1), "head": (3 * k, 2 * k, 0, 1), "horn1": 9 * math.sin(a - 1), "horn2": 9 * math.sin(a - 1.6)}
    for name in ("calm", "angry", "tired"):
        r.clip(name, 1.2, creep)
    return r
