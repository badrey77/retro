"""The jungle: the ground, what grows on it, and the forest behind."""
from __future__ import annotations

import math
from random import Random

from art import TILE, Paint, Pen, bent, blob, box, capsule, circle, ellipse, flipped, leaf, mixed, moved, ribbon, rounded, scaled, shaded, smooth, spikes, turned
from art.tiles import Tileset
from engine.theme import Layer, Prop, Theme

GRASS, LIGHT_GRASS, DEEP_GRASS = (104, 190, 62), (176, 226, 92), (48, 128, 62)
SOIL, WOOD, INK = (150, 96, 62), (182, 122, 72), (46, 28, 40)
MIST = (190, 232, 206)
WIDE = 1600                       # units until the forest repeats


# --- the ground ---

def soil() -> Pen:
    side = 4 * TILE
    p, r = Pen(line=0, wrap=(side, side)), Random(4)
    p.shape(box(-60, -60, side + 60, side + 60), Paint(SOIL, 0, grain=(30, 22, 0.18)))
    for _ in range(30):                          # stones lie in layers
        x, y, a = r.uniform(0, side), r.uniform(0, side), r.uniform(6, 15)
        p.shape(rounded([(x + a * 1.3 * math.cos(k) * r.uniform(0.8, 1.1), y + a * 0.75 * math.sin(k) * r.uniform(0.8, 1.1)) for k in (0.3, 1.2, 2.2, 3.3, 4.2, 5.4)], 5), Paint(mixed(SOIL, r.choice(((196, 140, 92), (112, 68, 56))), 0.55), 0.8))
    for _ in range(36):
        p.shape(ellipse(r.uniform(0, side), r.uniform(0, side), r.uniform(1.5, 3), r.uniform(1.2, 2)), Paint((112, 68, 52), 0))
    return p


def grass_cap(number: int, left: bool, right: bool, main=GRASS, light=LIGHT_GRASS, deep=DEEP_GRASS, ink=(30, 72, 48), is_moss: bool = False) -> Pen:
    """Hangs over the edge of the ground. Everything meets at the same height at the borders of a tile."""
    p, r = Pen(line=3.0, lit=False), Random(number)
    a, b = -6.0 if left else 0.0, TILE + (6.0 if right else 0.0)
    drips = [(0, -13)] + [(x, -13 - r.uniform(0, 9) * (i % 2) + 4 * (i % 2 == 0)) for i, x in enumerate((11, 21, 32, 43, 53))] + [(TILE, -13)]
    edge = smooth([(-10, -11), *drips, (TILE + 10, -11)], closed=False)
    edge = edge[(edge[:, 0] >= 0) & (edge[:, 0] <= TILE)]
    low = [(float(x), float(y)) for x, y in edge][::-1]
    start = [(a + 3, 5), (a, -2), (a + 1, -11)] if left else [(0, 7), (0, -13)]
    end = [(b - 1, -11), (b, -2), (b - 3, 5)] if right else [(TILE, -13), (TILE, 7)]
    top = [(TILE * k / 6, 7 + 1.2 * math.sin(k * math.pi / 3 * 2) * (0 < k < 6)) for k in range(6, -1, -1)]
    outline = start + low[::-1] + end + top
    p.shape(outline, Paint(main, 0), ink=ink)
    p.shape([(-9, -4), *[(x, y + 6) for x, y in low[::-1]], (TILE + 9, -4), (TILE + 9, -40), (-9, -40)], Paint(deep, 0), inside=True, opacity=0.55)
    p.shape(box(-9, 2.5, TILE + 9, 12), Paint(light, 0), inside=True)
    for i in range(3):
        x = 10 + i * 21 + r.uniform(-4, 4)
        if is_moss:
            p.shape(ellipse(x, 5, r.uniform(5, 9), r.uniform(4, 6)), Paint(light if i % 2 else main, 0), line=0)
        else:
            p.shape(leaf((x, 4), (x + r.uniform(-5, 5), r.uniform(12, 18)), 5), Paint(light if i % 2 else main, 0), ink=ink, line=1.6)
    return p


def ledge(left: bool, right: bool, wood=WOOD) -> Pen:
    """A wooden bridge, one tile of it."""
    p = Pen(line=2.6)
    for i in range(3):
        x = i * TILE / 3
        p.shape(rounded(box(x + 0.8, -13 - (i % 2), x + TILE / 3 - 0.8, 0), 2.5), Paint(shaded(wood, (-0.06, 0.08, 0)[i]), 0.7, grain=(3, 14, 0.25)))
    p.shape(ribbon(((-1 + 4 * left, -5), (TILE / 2, -7), (TILE + 1 - 4 * right, -5)), 3.4), Paint((240, 206, 130)), line=1.4)
    for x, ends in ((7, left), (TILE - 7, right)):
        if ends:
            p.shape(ribbon(((x, 2), (x, -16)), 6), Paint((240, 206, 130)), line=1.6)
    return p


def crumbling(color=(190, 168, 138), crack=(92, 70, 66)) -> Pen:
    p = Pen()
    for x, y, w, h, k in ((1, -30, 30, 30, 0), (32, -27, 31, 27, 0.08), (14, -46, 34, 20, -0.15)):
        p.shape(rounded([(x, y + 5), (x + w * 0.4, y), (x + w, y + 7), (x + w, y + h), (x, y + h)], 5), Paint(shaded(color, k), 0.9, grain=(7, 7, 0.22)))
    p.shape(ribbon(((18, -2), (22, -12), (16, -20), (21, -29)), (2.4, 1.6, 0.8)), crack, line=0).shape(ribbon(((46, -1), (42, -10), (48, -19)), (2.4, 0.8)), crack, line=0)
    return p


def raft(wood=WOOD) -> Pen:
    p = Pen()
    for i in range(5):
        x = -62 + i * 25.5
        p.shape(capsule((x + 11, -3), (x + 11, -18), 11, 10), Paint(shaded(wood, (0, 0.1, -0.08, 0.06, 0)[i]), grain=(3, 12, 0.25)))
    for y in (-6, -18):
        p.shape(capsule((-60, y), (60, y), 3), Paint((242, 208, 130)), line=1.5)
    return p


def thorns(seed: int) -> Pen:
    p, r = Pen(), Random(seed)
    for i, x in enumerate((-20, 20, -8, 9)):
        lean, high = x * 0.5 + r.uniform(-4, 4), r.uniform(30, 42) + (i > 1) * 6
        p.shape(blob((x - 9, -4), (x - 6, high * 0.4), (x + lean, high), (x + 7, high * 0.38), (x + 9, -4)), Paint((140, 62, 128), bottom=(74, 48, 98)))
        p.shape(blob((x + lean * 0.5 - 4, high * 0.72), (x + lean, high + 3), (x + lean * 0.5 + 6, high * 0.7)), (255, 142, 128), inside=True)
    return p


def vine(stem=(116, 156, 56), leaves=(GRASS, (132, 206, 76))) -> Pen:
    """One tile of it; the next one continues at y = TILE."""
    p = Pen(line=2.2)
    p.shape(ribbon([(5 * math.sin(k * math.pi / 4), k * TILE / 8 - 1) for k in range(9)] + [(0, TILE + 2)], 8), Paint(stem, grain=(3, 9, 0.25)))
    p.shape(leaf((3, 18), (27, 28), 15, -3), Paint(leaves[0])).shape(leaf((-3, 44), (-26, 52), 14, 3), Paint(leaves[1]))
    return p


# --- what grows ---

def fern() -> Pen:
    p = Pen(line=2.2)
    for i, a in enumerate((72, -72, 48, -48, 20, -18)):
        stem = bent([(0, 0), (0, 46)], 0, 46)
        spine = smooth([(0, 0), (-math.sin(math.radians(a)) * 24, 30), (-math.sin(math.radians(a)) * 50, 34 + 18 * math.cos(math.radians(a)))], closed=False)
        p.shape(ribbon(spine, (5, 13, 10, 0)), Paint(shaded((58, 152, 70), 0.06 * i - 0.1), 0.9))
        p.shape(ribbon(spine, (1, 2, 0)), (154, 214, 110), inside=True)
    return p


def bush(seed: int = 1, color=(66, 158, 70)) -> Pen:
    p, r = Pen(line=2.4), Random(seed)
    for x, y, a in ((-30, 12, 20), (30, 12, 19), (-12, 24, 24), (14, 25, 23), (0, 10, 24)):
        p.shape(leafy(x, y, a, seed + x), Paint(shaded(color, r.uniform(-0.08, 0.06)), 1.1))
        for k in range(4):
            u, v = x + r.uniform(-0.5, 0.4) * a, y + r.uniform(-0.1, 0.6) * a
            p.shape(leaf((u, v), (u + 6, v + 3), 4), Paint(shaded(color, 0.3), 0), inside=True)
    return p


def leafy(x: float, y: float, r: float, seed: float, bumps: int = 8):
    """The outline of a clump of leaves: round bumps with sharp valleys in between."""
    rand, out = Random(seed), []
    start = rand.uniform(0, 6)
    for i in range(bumps):
        much, far = rand.uniform(0.13, 0.22), rand.uniform(0.95, 1.06)
        for k in range(6):
            a = start + (i + k / 6) * math.tau / bumps
            d = r * far * (0.86 + much * math.sin(k / 6 * math.pi) ** 0.8)
            out.append((x + math.cos(a) * d, y + math.sin(a) * d * 0.86))
    return out


def flower(color=(255, 112, 150)) -> Pen:
    p = Pen(line=2)
    p.shape(ribbon(((0, 0), (-3, 14), (1, 29)), 4), (72, 160, 66)).shape(leaf((-2, 9), (-17, 17), 9), (92, 184, 74)).shape(leaf((-1, 6), (15, 12), 8), (92, 184, 74))
    for i in range(5):
        p.shape(turned(ellipse(0, 9, 5.6, 7.5), i * 72) + (1, 33), color)
    p.shape(circle(1, 33, 5), (255, 222, 90))
    return p


def mushrooms() -> Pen:
    p = Pen(line=2.2)
    for x, k in ((9, 0.75), (-7, 1.0)):
        p.shape(scaled(blob((-5, 0), (-4, 14), (4, 14), (5, 0)), k) + (x, 0), (250, 232, 204))
        p.shape(scaled(blob((-14, 11), (-10, 21), (0, 26), (10, 21), (14, 11), (0, 9)), k) + (x, 0), (238, 150, 60))
        p.shape(ellipse(x - 4 * k, 18 * k, 3 * k, 2.2 * k), (255, 224, 160), inside=True)
    return p


def stone() -> Pen:
    p = Pen(line=2.6).shape(blob((-27, 0), (-24, 15), (-8, 25), (12, 22), (26, 10), (27, 0), (0, -4)), Paint((150, 156, 164), grain=(8, 7, 0.25)))
    p.shape(blob((-26, 12), (-10, 20), (10, 18), (16, 30), (-24, 30)), (104, 176, 74), inside=True)
    return p


def small_tree() -> Pen:
    """Stands behind the way."""
    p = Pen(line=2.6)
    p.shape(ribbon(((0, -4), (-5, 50), (4, 108)), (26, 15, 13)), Paint((136, 90, 62), grain=(4, 18, 0.3)))
    p.shape(ribbon(((0, 64), (18, 84), (30, 104)), (8, 6)), Paint((136, 90, 62)))
    for x, y, a, k in ((-34, 118, 32, -0.12), (40, 122, 34, -0.1), (2, 150, 42, 0.05), (-12, 116, 30, 0), (22, 110, 26, -0.04)):
        p.shape(leafy(x, y, a, x), Paint(shaded((72, 164, 72), k), 1.1))
        for i in range(5):
            u, v = x + a * math.cos(i * 1.9) * 0.5, y + a * (0.15 + 0.4 * abs(math.sin(i * 2.3)))
            p.shape(leaf((u, v), (u + 9, v + 4), 6), Paint((138, 210, 100), 0), inside=True)
    return p


def hanging_leaves(seed: int) -> Pen:
    p, r = Pen(line=2), Random(seed)
    for x in (-12, 10, 0):
        long = r.uniform(26, 62)
        p.shape(ribbon(((x, 2), (x + 3, -long / 2), (x - 1, -long)), (4, 3, 2)), (84, 140, 60))
        for i in range(int(long / 11)):
            y, side = -8 - i * 11, 1 if i % 2 else -1
            p.shape(leaf((x, y), (x + side * 13, y - 8), 8), Paint(shaded((84, 172, 72), r.uniform(-0.1, 0.1))))
    return p


# --- the forest behind: the farther, the paler, the fewer details ---

def hills() -> Pen:
    p = Pen(line=0, wrap=WIDE)
    for color, base, seed in (((168, 218, 206), 330, 1), ((142, 204, 186), 250, 2)):
        r = Random(seed)
        a, b = r.uniform(0, 6), r.uniform(0, 6)
        top = [(x, base + 70 * math.sin(x / WIDE * math.tau * 2 + a) + 34 * math.sin(x / WIDE * math.tau * 5 + b)) for x in range(-100, WIDE + 101, 25)]
        p.shape([(-100, -40), *top, (WIDE + 100, -40)], Paint(color, 0, bottom=(206, 238, 212)))
    return p


def far_trees(color, trunk, base: float, count: int, size: float, seed: int, crown: float, shadow: float) -> Pen:
    p, r = Pen(line=0, wrap=WIDE), Random(seed)
    for i in range(count):
        x = (i + r.uniform(0.2, 0.8)) * WIDE / count
        high, wide = base + r.uniform(-60, 90), size * r.uniform(0.7, 1.2)
        p.shape(ribbon(((x, -40), (x + r.uniform(-20, 20), high * 0.5), (x + r.uniform(-24, 24), high)), (wide * 1.5, wide, wide * 0.8)), Paint(trunk, 0.25, bottom=mixed(trunk, MIST, shadow)))
        for k in range(5):
            a, b = x + r.uniform(-1.6, 1.6) * crown, high + r.uniform(-0.35, 1.0) * crown
            p.shape(leafy(a, b, crown * r.uniform(0.6, 1.0), i * 9 + k, 9), Paint(shaded(color, r.uniform(-0.05, 0.05)), 0.32, bottom=mixed(color, trunk, 0.35)))
    return p


def shafts() -> Pen:
    """Sunlight that falls through the leaves."""
    p, r = Pen(line=0, wrap=WIDE, lit=False), Random(12)
    for i in range(7):
        x, wide = (i + r.uniform(0.1, 0.9)) * WIDE / 7, r.uniform(40, 110)
        p.shape([(x, 960), (x + wide, 960), (x + wide * 1.7 - 330, -20), (x - 330, -20)], Paint((255, 252, 206), 0), soft=12, opacity=r.uniform(0.14, 0.28))
    return p


def undergrowth(color, high: float, seed: int, count: int = 34) -> Pen:
    p, r = Pen(line=0, wrap=WIDE), Random(seed)
    for i in range(count):
        x, a = (i + r.uniform(0, 1)) * WIDE / count, high * r.uniform(0.5, 0.95)
        p.shape(leafy(x, a * 0.4, a, i, 10), Paint(shaded(color, r.uniform(-0.06, 0.06)), 0.35, bottom=mixed(color, MIST, 0.25)))
    return p


def canopy() -> Pen:
    """Leaves close to the camera, along the upper edge. They are dark and out of focus."""
    p, r = Pen(line=0, wrap=WIDE, lit=False), Random(8)
    for i in range(26):
        x, y = (i + r.uniform(0, 1)) * WIDE / 26, 900 + r.uniform(0, 46)
        for k in range(3):
            a = math.radians(r.uniform(-150, -30))
            long = r.uniform(70, 130)
            p.shape(leaf((x, y), (x + math.cos(a) * long, y + math.sin(a) * long), r.uniform(30, 46), r.uniform(-12, 12)), (20, 62, 56), soft=3.5)
    return p


def make_theme() -> Theme:
    tiles = Tileset(soil(), grass_cap, INK)
    layers = [Layer(hills().bake(0.8), 0.08, 90), Layer(far_trees((132, 198, 168), (146, 190, 164), 430, 15, 20, 3, 76, 0.5).bake(0.9), 0.18, 20),
              Layer(far_trees((104, 184, 140), (128, 160, 130), 520, 9, 34, 5, 104, 0.35).bake(1.0), 0.34, -10), Layer(shafts().bake(0.5), 0.42, 0), Layer(undergrowth((82, 168, 116), 190, 6).bake(1.0), 0.50, -30),
              Layer(canopy().bake(0.8), 1.35, 20, True)]
    props = [Prop(fern().bake(1.75), 2), Prop(bush().bake(1.75), 1.4, 2), Prop(flower().bake(1.75), 1.0), Prop(flower((255, 190, 70)).bake(1.75), 0.7), Prop(flower((140, 130, 255)).bake(1.75), 0.6),
             Prop(mushrooms().bake(1.75), 0.8), Prop(stone().bake(1.75), 0.7), Prop(small_tree().bake(1.75), 1.0, 3), Prop(flower((255, 250, 240)).bake(1.75), 0.4, 1, True)]
    return Theme(((70, 176, 212), (156, 222, 214), (250, 244, 196)), layers, tiles, {(a, b): ledge(a, b).bake(1.75) for a in (False, True) for b in (False, True)}, crumbling().bake(1.75), raft().bake(1.75),
                 [thorns(i).bake(1.75) for i in range(3)], vine().bake(1.75), props, [hanging_leaves(i).bake(1.75) for i in range(4)], ((70, 196, 204), (22, 104, 136)))


DRAWINGS = {"soil": soil, "grass": lambda: Pen().add(grass_cap(0, True, False)).add(grass_cap(1, False, False), TILE).add(grass_cap(2, False, True), 2 * TILE), "ledge": lambda: Pen().add(ledge(True, False)).add(ledge(False, True), TILE),
            "crumbling": crumbling, "raft": raft, "thorns": lambda: thorns(0), "vine": vine, "fern": fern, "bush": bush, "flower": flower, "mushrooms": mushrooms, "stone": stone, "small-tree": small_tree,
            "hanging-leaves": lambda: hanging_leaves(1), "hills": hills, "shafts": shafts, "undergrowth": lambda: undergrowth((74, 158, 102), 190, 6)}
