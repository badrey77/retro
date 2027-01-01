"""The cave: plum-coloured rock with shining moss, and a great blue hall behind."""
from __future__ import annotations

import math
from random import Random

from art import TILE, Paint, Pen, blob, box, circle, ellipse, leaf, mixed, ribbon, rounded, scaled, shaded, wobbly
from art.tiles import Tileset
from engine.theme import Layer, Prop, Theme

from .jungle import WIDE, crumbling, grass_cap, ledge, raft, thorns, vine

ROCK, WOOD, INK = (104, 72, 88), (158, 106, 78), (30, 18, 40)
MOSS, LIGHT_MOSS, DEEP_MOSS = (52, 176, 158), (142, 240, 204), (28, 104, 122)
CYAN, MIST = (96, 222, 240), (150, 196, 216)
TOP = 1230                        # so high are the pillars behind, for levels that climb


# --- the ground ---

def rock() -> Pen:
    side = 4 * TILE
    p, r = Pen(line=0, wrap=(side, side)), Random(11)
    p.shape(box(-60, -60, side + 60, side + 60), Paint(ROCK, 0, grain=(34, 14, 0.22)))
    for _ in range(26):                          # slabs with corners, where the jungle has round stones
        x, y, a = r.uniform(0, side), r.uniform(0, side), r.uniform(8, 19)
        p.shape(rounded([(x + a * 1.35 * math.cos(k) * r.uniform(0.8, 1.1), y + a * 0.7 * math.sin(k) * r.uniform(0.8, 1.1)) for k in (0.4, 1.6, 2.7, 3.8, 5.3)], 2), Paint(mixed(ROCK, r.choice(((156, 112, 122), (70, 46, 76))), 0.5), 0.7))
    for _ in range(7):                           # a little treasure
        x, y = r.uniform(0, side), r.uniform(0, side)
        p.shape([(x - 3, y), (x, y + 5), (x + 3, y + 1), (x + 1, y - 4)], Paint((108, 190, 204), 0.5))
    return p


def moss(number: int, left: bool, right: bool) -> Pen:
    return grass_cap(number, left, right, MOSS, LIGHT_MOSS, DEEP_MOSS, (18, 58, 76), True)


# --- what stands around ---

def crystal(p: Pen, x: float, y: float, high: float, wide: float, lean: float, color, glow: float = 0.45) -> None:
    left, right, tip = (x - wide / 2 + lean * 0.7, y + high * 0.7), (x + wide / 2 + lean * 0.7, y + high * 0.74), (x + lean, y + high)
    p.shape([(x - wide * 0.42, y - 3), left, tip, right, (x + wide * 0.42, y - 3)], Paint(color, 0.6, glow=glow))
    p.shape([(x - wide * 0.42, y - 3), left, tip, (x - wide * 0.05 + lean * 0.65, y + high * 0.64), (x - wide * 0.08, y - 3)], Paint(shaded(color, 0.5), 0), inside=True, opacity=0.8)


def crystals(color=CYAN) -> Pen:
    p = Pen(line=2.2)
    for x, high, wide, lean in ((-20, 24, 11, -10), (20, 27, 12, 11), (-9, 42, 14, -7), (9, 35, 13, 6), (0, 54, 16, 1)):
        crystal(p, x, 0, high, wide, lean, color)
    return p


def mushrooms() -> Pen:
    """They shine too, in a friendly green."""
    p = Pen(line=2.2)
    for x, k in ((17, 0.7), (-15, 0.85), (1, 1.35)):
        p.shape(scaled(blob((-4, -1), (-3, 20), (3, 20), (5, -1)), k) + (x, 0), (224, 240, 226))
        p.shape(scaled(blob((-15, 17), (-11, 28), (0, 33), (11, 28), (15, 17), (0, 14)), k) + (x, 0), Paint((120, 214, 140), glow=0.3))
        for u, v, a in ((-6, 24, 3), (3, 27, 3.5), (9, 21, 2)):
            p.shape(ellipse(x + u * k, v * k, a * k, a * 0.8 * k), (226, 255, 206), inside=True)
    return p


def stone() -> Pen:
    p = Pen(line=2.6).shape(blob((-28, 0), (-23, 17), (-6, 27), (14, 22), (27, 9), (27, 0), (0, -4)), Paint((128, 128, 156), grain=(9, 6, 0.25)))
    p.shape(blob((-27, 15), (-8, 21), (12, 19), (18, 32), (-26, 32)), MOSS, inside=True)
    return p


def fossil() -> Pen:
    """Somebody who was here much earlier."""
    p = Pen(line=2.6).shape(rounded(wobbly(ellipse(0, 20, 27, 25), 3, 2), 2), Paint((168, 144, 142), grain=(8, 6, 0.2)))
    turn = [(math.cos(a) * (19 - a * 1.5), 20 + math.sin(a) * (18 - a * 1.45)) for a in (i * 0.5 for i in range(24))]
    p.shape(ribbon(turn, (5, 4, 1)), (98, 72, 92), inside=True)
    for i in range(9):
        a = i * 0.7 - 0.4
        p.shape(ribbon(((math.cos(a) * 15, 20 + math.sin(a) * 14), (math.cos(a) * 23, 20 + math.sin(a) * 22)), 1.8), (120, 92, 104), inside=True)
    return p


def stump() -> Pen:
    """A stalagmite with a round head: nobody should fear it."""
    p = Pen(line=2.4)
    for x, high, wide in ((16, 30, 20), (-8, 56, 27)):
        p.shape(blob((x - wide * 0.7, -2), (x - wide * 0.34, high * 0.5), (x - wide * 0.16, high * 0.95), (x + wide * 0.17, high * 0.95), (x + wide * 0.36, high * 0.45), (x + wide * 0.7, -2)), Paint((150, 128, 152), grain=(12, 4, 0.2)))
        for k in (0.3, 0.55, 0.78):
            p.shape(ribbon(((x - wide, high * k), (x, high * k - 4), (x + wide, high * k)), 2), (112, 90, 126), inside=True)
    return p


def cart() -> Pen:
    """The miners left in a hurry."""
    p = Pen(line=2.6)
    for x, y, a in ((-24, 62, 13), (4, 67, 15), (27, 61, 12)):
        p.shape(rounded(wobbly(ellipse(x, y, a, a * 0.85), 2.5, x), 2), Paint((134, 122, 150), grain=(6, 6, 0.2)))
    crystal(p, -8, 56, 30, 12, -5, CYAN)
    p.shape(rounded([(-46, 60), (-35, 17), (35, 17), (46, 60)], 5), Paint((146, 96, 80), grain=(18, 4, 0.25)))
    p.shape(box(-60, 54, 60, 70), (196, 150, 122), inside=True)
    for x in (-16, 16):
        p.shape(box(x - 2.5, 10, x + 2.5, 56), (100, 64, 66), inside=True)
    for x in (-21, 21):
        p.shape(circle(x, 11, 11.5), (92, 92, 118)).shape(circle(x, 11, 4.5), (190, 192, 214), line=1.4)
    return p


def moss_ball() -> Pen:
    p = Pen(line=2.2)
    for x, a in ((15, 13), (-13, 17)):
        p.shape(wobbly(ellipse(x, a * 0.65, a * 1.1, a), 2, a), Paint(shaded(MOSS, 0.02), grain=(3, 4, 0.25)))
        for k in range(3):
            p.shape(ellipse(x - a * 0.4 + k * a * 0.35, a * (0.9 + 0.2 * (k % 2)), 2.2, 1.8), LIGHT_MOSS, inside=True)
    return p


def worms(seed: int) -> Pen:
    """Threads of glow worms, which hang from every ceiling."""
    p, r = Pen(line=0), Random(seed)
    for x in (-18, -6, 7, 18):
        long = r.uniform(18, 74)
        p.shape(ribbon(((x, 4), (x, -long)), 1.6), Paint((120, 196, 214), 0), opacity=0.8)
        for k in range(int(long / 13) + 1):
            p.shape(circle(x, -long + k * 13, 5.0 - min(k, 3) * 0.6), Paint((90, 226, 232), 0), soft=1.4, opacity=0.55)
            p.shape(circle(x, -long + k * 13, 2.4 - min(k, 3) * 0.3), Paint((226, 255, 246), 0))
    return p


def knobs(seed: int) -> Pen:
    p, r = Pen(line=2.2), Random(seed)
    for x, wide in ((-13, 15), (12, 12), (0, 19)):
        long = r.uniform(18, 30) * wide / 15
        p.shape(blob((x - wide * 0.62, 6), (x - wide * 0.3, -long * 0.5), (x, -long), (x + wide * 0.3, -long * 0.5), (x + wide * 0.62, 6)), Paint((134, 104, 124), grain=(8, 4, 0.2)))
    return p


# --- the hall behind ---

def walls() -> Pen:
    """The far end of the hall, above and below."""
    p = Pen(line=0, wrap=WIDE)
    wave = lambda x, a, b: 56 * math.sin(x / WIDE * math.tau * 2 + a) + 30 * math.sin(x / WIDE * math.tau * 5 + b) + 12 * math.sin(x / WIDE * math.tau * 11 + a)
    steps = range(-100, WIDE + 101, 20)
    for color, low, high, a in (((126, 172, 204), 330, 690, 1.0), ((106, 150, 192), 220, 800, 3.4)):
        p.shape([(-100, -40), *[(x, low + wave(x, a, 2 * a)) for x in steps], (WIDE + 100, -40)], Paint(color, 0, bottom=mixed(color, MIST, 0.5)))
        p.shape([(-100, TOP), *[(x, high + wave(x, a + 2, a)) for x in steps], (WIDE + 100, TOP)], Paint(mixed(color, (58, 76, 138), 0.55), 0, bottom=color))
    return p


def pillars(color, count: int, seed: int, wide: float) -> Pen:
    """Stone that grew for a long time, from above, from below, and where both have met."""
    p, r = Pen(line=0, wrap=WIDE), Random(seed)
    for i in range(count):
        x, w, kind = (i + r.uniform(0.2, 0.8)) * WIDE / count, wide * r.uniform(0.75, 1.3), i % 3
        k, lean = r.uniform(-0.06, 0.06), lambda: x + r.uniform(-14, 14)
        paint = Paint(shaded(color, k), 0.35, grain=(40, 10, 0.05), bottom=mixed(color, MIST, 0.45))
        if kind == 0:
            p.shape(ribbon(((x, -40), (lean(), 240), (lean(), 480), (lean(), 760), (x, TOP)), (w * 2.1, w * 1.05, w * 0.72, w * 1.0, w * 2.4)), paint)
        for side in (-1, 1):
            u = x + side * w * r.uniform(0.9, 1.5)
            if kind != 2:
                high = r.uniform(150, 360)
                p.shape(ribbon(((u, -40), (u + r.uniform(-8, 8), high * 0.5), (u, high)), (w * 1.2, w * 0.62, w * 0.16)), paint)
            if kind != 1:
                low = r.uniform(560, 780)
                p.shape(ribbon(((u, TOP), (u + r.uniform(-8, 8), (TOP + low) / 2), (u, low)), (w * 1.5, w * 0.7, w * 0.12)), Paint(shaded(color, k - 0.08), 0.35))
    return p


def near_pillars() -> Pen:
    """With crystals at their feet, the lamps of the hall."""
    p, r = pillars((84, 118, 170), 8, 9, 62), Random(3)
    for i in range(7):
        x, y = (i + r.uniform(0.1, 0.9)) * WIDE / 7, r.uniform(150, 250)
        p.shape(circle(x, y + 50, 105), Paint((130, 226, 240), 0), soft=34, opacity=0.34)
        for dx, high, lean in ((-26, 60, -22), (24, 70, 20), (-9, 104, -8), (10, 88, 8)):
            crystal(p, x + dx, y - 20, high, 24, lean, (128, 210, 230), 0.7)
        p.shape(blob((x - 70, y - 30), (x - 30, y), (x + 34, y - 4), (x + 74, y - 34), (x + 100, -60), (x - 100, -60)), Paint((84, 118, 170), 0.35, bottom=mixed((84, 118, 170), MIST, 0.45)))
    return p


def light() -> Pen:
    """There are two holes in the roof."""
    p = Pen(line=0, wrap=WIDE, lit=False)
    for x, wide, much in ((420, 130, 0.22), (520, 50, 0.2), (1210, 90, 0.2)):
        p.shape([(x, TOP), (x + wide, TOP), (x + wide * 2.0 - 210, -20), (x - 250, -20)], Paint((206, 240, 255), 0), soft=16, opacity=much)
    return p


def boulders() -> Pen:
    p, r = Pen(line=0, wrap=WIDE), Random(21)
    for i in range(24):
        x, a = (i + r.uniform(0, 1)) * WIDE / 24, r.uniform(70, 150)
        p.shape(wobbly(ellipse(x, a * 0.25, a * r.uniform(0.8, 1.1), a), a * 0.06, i), Paint(shaded((64, 98, 148), r.uniform(-0.05, 0.05)), 0.4, bottom=(104, 150, 180)))
    for i in range(6):                           # mushrooms as large as trees
        x, high = (i + r.uniform(0.2, 0.8)) * WIDE / 6, r.uniform(200, 280)
        p.shape(ribbon(((x, 0), (x + 10, high * 0.5), (x, high)), (26, 17, 20)), Paint((128, 176, 192), 0.3))
        p.shape(blob((x - 66, high - 12), (x - 46, high + 36), (x, high + 56), (x + 46, high + 36), (x + 66, high - 12), (x, high - 2)), Paint((84, 164, 166), 0.45, glow=0.2))
        for u, v in ((-28, 22), (6, 36), (32, 14)):
            p.shape(ellipse(x + u, high + v, 9, 7), Paint((150, 222, 206), 0), inside=True)
    return p


def teeth() -> Pen:
    """Close to the camera, dark and out of focus."""
    p, r = Pen(line=0, wrap=WIDE, lit=False), Random(14)
    for i in range(20):
        x, w = (i + r.uniform(0, 1)) * WIDE / 20, r.uniform(40, 84)
        p.shape(blob((x - w, 940), (x - w * 0.3, 870), (x, 870 - r.uniform(20, 86)), (x + w * 0.3, 872), (x + w, 940)), (30, 26, 58), soft=3.5)
    return p


def make_theme() -> Theme:
    tiles = Tileset(rock(), moss, INK)
    layers = [Layer(walls().bake(0.7), 0.07, 0), Layer(pillars((112, 154, 194), 13, 5, 34).bake(0.8), 0.17, 0), Layer(near_pillars().bake(0.9), 0.33, -20),
              Layer(light().bake(0.5), 0.42, 0), Layer(boulders().bake(0.9), 0.50, -20), Layer(teeth().bake(0.8), 1.35, 0, True)]
    props = [Prop(crystals().bake(1.75), 1.4), Prop(crystals((120, 232, 176)).bake(1.75), 0.8), Prop(mushrooms().bake(1.75), 1.5), Prop(stone().bake(1.75), 1.0), Prop(fossil().bake(1.75), 0.35),
             Prop(stump().bake(1.75), 1.1), Prop(cart().bake(1.75), 0.35, 3), Prop(moss_ball().bake(1.75), 1.2), Prop(moss_ball().bake(1.4), 0.4, 1, True)]
    return Theme(((54, 70, 134), (118, 164, 202), (190, 224, 222)), layers, tiles, {(a, b): ledge(a, b, WOOD).bake(1.75) for a in (False, True) for b in (False, True)},
                 crumbling((166, 158, 188), (70, 52, 84)).bake(1.75), raft(WOOD).bake(1.75), [thorns(i).bake(1.75) for i in range(3)], vine((88, 132, 122), (MOSS, (112, 218, 178))).bake(1.75),
                 props, [worms(1).bake(1.75), worms(2).bake(1.75), worms(3).bake(1.75), knobs(1).bake(1.75), knobs(2).bake(1.75)], ((88, 206, 216), (26, 74, 128)), 0.40, (150, 236, 244))


DRAWINGS = {"rock": rock, "moss": lambda: Pen().add(moss(0, True, False)).add(moss(1, False, False), TILE).add(moss(2, False, True), 2 * TILE), "crystals": crystals, "cave-mushrooms": mushrooms, "cave-stone": stone,
            "fossil": fossil, "stump": stump, "cart": cart, "moss-ball": moss_ball, "worms": lambda: worms(1), "knobs": lambda: knobs(1), "walls": walls, "pillars": near_pillars, "boulders": boulders}
