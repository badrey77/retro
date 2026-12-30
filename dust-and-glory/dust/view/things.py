"""Barrels, bottles, wagons: one mesh for each kind."""
from __future__ import annotations

import math
from array import array

from pygame import Vector3

from ..game.people import Person, State
from ..game.props import Prop
from .mesh import MeshBuilder
from .stage import Mesh, Stage, placed

WOOD, WOOD_DARK, IRON, STRAW, RED = (158, 108, 64), (112, 72, 44), (72, 70, 78), (222, 186, 92), (196, 52, 42)


def _barrel(m: MeshBuilder) -> None:
    levels = (0, 0.29), (0.22, 0.345), (0.49, 0.365), (0.76, 0.345), (0.98, 0.29)
    for (y0, r0), (y1, r1) in zip(levels, levels[1:]):
        m.cone((0, y0, 0), (0, y1, 0), r0, r1, WOOD, 0, 12)
    for y, r in ((0.14, 0.335), (0.80, 0.345)):
        m.cone((0, y, 0), (0, y + 0.06, 0), r, r, IRON, 0, 12)


def _crate(m: MeshBuilder) -> None:
    m.box((-0.42, 0.02, -0.42), (0.42, 0.82, 0.42), WOOD)
    for a in (-0.45, 0.37):
        for b in (-0.45, 0.37):
            m.box((a, 0, b), (a + 0.08, 0.85, b + 0.08), WOOD_DARK)
    for y in (0.0, 0.77):
        for a in (-0.45, 0.37):
            m.box((-0.45, y, a), (0.45, y + 0.08, a + 0.08), WOOD_DARK)
            m.box((a, y, -0.45), (a + 0.08, y + 0.08, 0.45), WOOD_DARK)


def _trough(m: MeshBuilder) -> None:
    m.prism([(-1.15, 0.10, -0.24), (1.15, 0.10, -0.24), (1.15, 0.10, 0.24), (-1.15, 0.10, 0.24)], [(-1.3, 0.62, -0.36), (1.3, 0.62, -0.36), (1.3, 0.62, 0.36), (-1.3, 0.62, 0.36)], WOOD_DARK)
    m.box((-1.2, 0.60, -0.28), (1.2, 0.625, 0.28), (92, 148, 168), 0, 0.2)
    for x in (-0.9, 0.9):
        m.box((x - 0.06, 0, -0.34), (x + 0.06, 0.5, 0.34), WOOD)


def _wheel(m: MeshBuilder, x: float, z: float, r: float) -> None:
    n = 12
    for i in range(n):
        a, b = i * math.tau / n, (i + 1) * math.tau / n
        m.cone((x, r + r * 0.93 * math.cos(a), z + r * 0.93 * math.sin(a)), (x, r + r * 0.93 * math.cos(b), z + r * 0.93 * math.sin(b)), 0.045, 0.045, WOOD_DARK, 0, 4)
        if i % 2 == 0:
            m.cone((x, r, z), (x, r + r * 0.9 * math.cos(a), z + r * 0.9 * math.sin(a)), 0.024, 0.024, WOOD, 0, 4)
    m.cone((x - 0.08, r, z), (x + 0.08, r, z), 0.09, 0.09, IRON, 0, 8)


def _wagon(m: MeshBuilder) -> None:
    m.box((-0.85, 0.72, -1.9), (0.85, 0.84, 1.9), WOOD_DARK)
    for x in (-0.88, 0.82):
        for y in (0.84, 1.06, 1.28):
            m.box((x, y, -1.9), (x + 0.06, y + 0.17, 1.9), WOOD)
    for z in (-1.9, 1.84):
        m.box((-0.85, 0.84, z), (0.85, 1.45, z + 0.06), WOOD)
    for x in (-1.05, 1.05):
        _wheel(m, x, -1.2, 0.58)
        _wheel(m, x, 1.2, 0.66)
    m.cone((-1.0, 0.6, -1.2), (1.0, 0.6, -1.2), 0.05, 0.05, IRON, 0, 6)
    m.cone((-1.0, 0.66, 1.2), (1.0, 0.66, 1.2), 0.05, 0.05, IRON, 0, 6)


def _hay(m: MeshBuilder) -> None:
    m.box((-0.62, 0, -0.42), (0.62, 0.72, 0.42), STRAW, narrower=0.03)
    for x in (-0.32, 0.28):
        m.box((x, -0.0, -0.435), (x + 0.04, 0.735, 0.435), (150, 112, 52))


def _table(m: MeshBuilder) -> None:
    m.cone((0, 0.80, 0), (0, 0.86, 0), 0.62, 0.62, (140, 86, 52), 0, 14)
    m.cone((0, 0.05, 0), (0, 0.8, 0), 0.07, 0.06, WOOD_DARK, 0, 8)
    m.cone((0, 0, 0), (0, 0.06, 0), 0.30, 0.22, WOOD_DARK, 0, 8)
    for x, z, c in ((0.2, 0.16, (244, 240, 228)), (0.26, 0.10, (244, 240, 228)), (-0.22, 0.2, (206, 60, 50))):
        m.box((x - 0.045, 0.86, z - 0.03), (x + 0.045, 0.866, z + 0.03), c)


def _flipped(m: MeshBuilder) -> None:
    m.cone((-0.05, 0.52, 0), (0.05, 0.52, 0), 0.62, 0.62, (112, 66, 42), 0, 14)
    m.cone((-0.052, 0.52, 0), (0.052, 0.52, 0), 0.55, 0.55, (186, 124, 74), 0, 14)
    m.cone((-0.7, 0.45, 0), (-0.05, 0.52, 0), 0.06, 0.06, WOOD_DARK, 0, 6)


def _piano(m: MeshBuilder) -> None:
    m.box((-0.42, 0, -0.85), (0.42, 1.30, -0.10), (74, 42, 32))
    m.box((-0.42, 0, -0.85), (0.42, 1.30, 0.85), (74, 42, 32))
    m.box((-0.45, 1.27, -0.88), (0.45, 1.33, 0.88), (104, 60, 42))
    m.box((-0.62, 0.66, -0.80), (-0.40, 0.74, 0.80), (104, 60, 42))
    m.box((-0.61, 0.74, -0.76), (-0.44, 0.755, 0.76), (244, 240, 228))
    for i in range(13):
        m.box((-0.53, 0.755, -0.70 + i * 0.112), (-0.44, 0.775, -0.66 + i * 0.112), (28, 26, 30))


def _bottle(m: MeshBuilder) -> None:
    for y0, y1, a, b in ((0, 0.18, 0.045, 0.045), (0.18, 0.23, 0.045, 0.017), (0.23, 0.30, 0.017, 0.017)):
        m.cone((0, y0, 0), (0, y1, 0), a, b, (92, 146, 84), 0, 8, 0.25)
    m.cone((0, 0.05, 0), (0, 0.13, 0), 0.047, 0.047, (240, 228, 190), 0, 8)
    m.cone((0, 0.29, 0), (0, 0.32, 0), 0.012, 0.012, (190, 142, 92), 0, 6)


def _lantern(m: MeshBuilder) -> None:
    m.cone((0, 0, 0), (0, 0.06, 0), 0.10, 0.08, IRON, 0, 8)
    m.cone((0, 0.06, 0), (0, 0.24, 0), 0.075, 0.075, (255, 214, 120), 0, 8, 0.9)
    m.cone((0, 0.24, 0), (0, 0.32, 0), 0.10, 0.03, IRON, 0, 8)
    m.cone((0, 0.32, 0), (0, 0.5, 0), 0.008, 0.008, IRON, 0, 4)


def _tnt(m: MeshBuilder) -> None:
    m.box((-0.34, 0, -0.34), (0.34, 0.50, 0.34), RED)
    for y in (0.0, 0.44):
        m.box((-0.36, y, -0.36), (0.36, y + 0.07, 0.36), (134, 32, 28))
    for sign in (-1, 1):           # a white band with a black cross
        for a, b in (((-0.26, 0.12, sign * 0.345 - 0.005), (0.26, 0.38, sign * 0.345 + 0.005)), ((sign * 0.345 - 0.005, 0.12, -0.26), (sign * 0.345 + 0.005, 0.38, 0.26))):
            m.box(a, b, (246, 238, 214))
    for sign in (-1, 1):
        for k in (-0.17, 0.0, 0.17):
            m.box((k - 0.02, 0.17, sign * 0.352 - 0.004), (k + 0.02, 0.33, sign * 0.352 + 0.004), (30, 28, 32))
            m.box((sign * 0.352 - 0.004, 0.17, k - 0.02), (sign * 0.352 + 0.004, 0.33, k + 0.02), (30, 28, 32))
    m.cone((0, 0.5, 0), (0.12, 0.72, 0.04), 0.012, 0.010, (226, 214, 180), 0, 5)


def _chandelier(m: MeshBuilder) -> None:
    n = 12
    for i in range(n):
        a, b = i * math.tau / n, (i + 1) * math.tau / n
        m.cone((0.8 * math.cos(a), 0.12, 0.8 * math.sin(a)), (0.8 * math.cos(b), 0.12, 0.8 * math.sin(b)), 0.045, 0.045, WOOD_DARK, 0, 5)
        if i % 2 == 0:
            x, z = 0.8 * math.cos(a), 0.8 * math.sin(a)
            m.cone((x, 0.14, z), (x, 0.30, z), 0.030, 0.030, (246, 236, 208), 0, 6)
            m.cone((x, 0.30, z), (x, 0.42, z), 0.028, 0.0, (255, 206, 96), 0, 6, 1)
            m.cone((x, 0.14, z), (0, 0.9, 0), 0.010, 0.010, IRON, 0, 4)
    m.cone((-0.8, 0.12, 0), (0.8, 0.12, 0), 0.03, 0.03, WOOD_DARK, 0, 5)
    m.cone((0, 0.12, -0.8), (0, 0.12, 0.8), 0.03, 0.03, WOOD_DARK, 0, 5)
    m.cone((0, 0.9, 0), (0, 1.3, 0), 0.012, 0.012, IRON, 0, 4)


def _horseshoe(m: MeshBuilder) -> None:
    points = [(0.0, 0.17 + 0.15 * math.sin(a), 0.14 * math.cos(a)) for a in (math.radians(215 - i * 25) + math.pi for i in range(11))]
    for a, b in zip(points, points[1:]):
        m.cone(a, b, 0.028, 0.028, (236, 192, 84), 0, 6, 0.35)


def _melon(m: MeshBuilder) -> None:
    m.blob((0, 0.16, 0), 0.17, (74, 132, 62), squash=0.94)


def _lamp(m: MeshBuilder) -> None:
    """A searchlight, turned to the south."""
    m.cone((0, 0, 0), (0, 0.28, 0), 0.10, 0.08, IRON, 0, 8)
    m.cone((0, 0.42, -0.30), (0, 0.42, 0.24), 0.20, 0.36, (92, 96, 108), 0, 14)
    m.cone((0, 0.42, 0.24), (0, 0.42, 0.28), 0.33, 0.33, (255, 244, 200), 0, 14, 1)


def _gate(m: MeshBuilder) -> None:
    for i in range(9):
        x = -2.3 + i * 0.511
        m.box((x + 0.01, 0.05, -0.08), (x + 0.50, 4.4, 0.08), WOOD if i % 2 else (146, 98, 58))
    for y in (0.6, 2.1, 3.6):
        m.box((-2.3, y, 0.08), (2.3, y + 0.24, 0.14), IRON)
    m.box((-0.32, 1.7, 0.10), (0.32, 2.7, 0.18), IRON)
    m.cone((0, 2.1, 0.18), (0, 2.1, 0.22), 0.10, 0.10, (226, 184, 80), 0, 10)


def _gatling(m: MeshBuilder) -> None:
    """The muzzles point along z."""
    m.box((-0.62, 0.30, 0.02), (-0.20, 1.12, 0.09), (98, 102, 116))
    m.box((0.20, 0.30, 0.02), (0.62, 1.12, 0.09), (98, 102, 116))
    m.box((-0.62, 0.0, 0.02), (0.62, 0.62, 0.09), (98, 102, 116))
    for i in range(6):
        a = i * math.tau / 6
        x, y = 0.075 * math.cos(a), 0.86 + 0.075 * math.sin(a)
        m.cone((x, y, -0.2), (x, y, 0.85), 0.024, 0.024, IRON, 0, 6)
    for z in (0.12, 0.72):
        m.cone((0, 0.86, z), (0, 0.86, z + 0.05), 0.12, 0.12, (206, 160, 72), 0, 12)
    m.box((-0.13, 0.72, -0.45), (0.13, 1.0, -0.15), (206, 160, 72))
    m.box((-0.05, 1.0, -0.38), (0.05, 1.34, -0.22), IRON)
    for x in (-0.55, 0.55):
        m.cone((x, 0.0, -0.4), (x * 0.4, 0.7, -0.1), 0.045, 0.04, WOOD_DARK, 0, 6)


def _gold(m: MeshBuilder) -> None:
    m.cone((0, 0, 0), (0, 0.24, 0), 0.20, 0.17, (196, 168, 118), 0, 9)
    m.cone((0, 0.24, 0), (0, 0.33, 0), 0.17, 0.06, (196, 168, 118), 0, 9)
    m.cone((0, 0.33, 0), (0, 0.42, 0), 0.05, 0.10, (196, 168, 118), 0, 9)
    m.cone((0, 0.12, 0.17), (0, 0.12, 0.205), 0.09, 0.09, (255, 210, 84), 0, 12, 0.4)


def _grave(m: MeshBuilder) -> None:
    """The thin side is along z; a turn brings it to the player."""
    m.box((-0.40, 0, -0.09), (0.40, 0.72, 0.09), (136, 134, 142))
    m.cone((0, 0.66, -0.09), (0, 0.66, 0.09), 0.40, 0.40, (136, 134, 142), 0, 14)
    m.box((-0.05, 0.42, 0.08), (0.05, 0.92, 0.11), (92, 90, 98))
    m.box((-0.17, 0.68, 0.08), (0.17, 0.77, 0.11), (92, 90, 98))
    m.box((-0.52, 0, -0.18), (0.52, 0.10, 0.18), (108, 104, 108))


def _mirror(m: MeshBuilder) -> None:
    m.box((-0.70, 0.10, -0.03), (0.70, 2.42, 0.0), (74, 96, 126), 0, 0.25)
    for a, b in (((-0.80, 0, -0.06), (-0.66, 2.5, 0.07)), ((0.66, 0, -0.06), (0.80, 2.5, 0.07)), ((-0.80, 0, -0.06), (0.80, 0.14, 0.07)), ((-0.80, 2.36, -0.06), (0.80, 2.52, 0.07))):
        m.box(a, b, (216, 172, 76))
    for x in (-0.73, 0.73):
        m.blob((x, 2.56, 0), 0.10, (232, 192, 96))
    for i in range(3):
        m.prism([(-0.5 + i * 0.4, 0.3, 0.002), (-0.38 + i * 0.4, 0.3, 0.002), (0.02 + i * 0.3, 2.2, 0.002)], [(-0.5 + i * 0.4, 0.3, 0.004), (-0.38 + i * 0.4, 0.3, 0.004), (0.02 + i * 0.3, 2.2, 0.004)], (112, 138, 168), 0, 0.3)


def _cannon(m: MeshBuilder) -> None:
    """The muzzle points along z."""
    m.cone((0, 0.80, -0.55), (0, 0.92, 1.25), 0.21, 0.15, (62, 62, 72), 0, 14)
    m.cone((0, 0.915, 1.16), (0, 0.93, 1.32), 0.19, 0.19, (206, 160, 72), 0, 14)
    m.cone((0, 0.80, -0.5), (0, 0.81, -0.36), 0.25, 0.25, (206, 160, 72), 0, 14)
    m.blob((0, 0.79, -0.66), 0.10, (62, 62, 72))
    m.box((-0.24, 0.42, -0.75), (0.24, 0.66, 0.5), WOOD_DARK)
    for x in (-0.42, 0.42):
        _wheel(m, x, 0.1, 0.44)
    m.cone((-0.42, 0.44, 0.1), (0.42, 0.44, 0.1), 0.06, 0.06, IRON, 0, 6)


def _dynamite(m: MeshBuilder) -> None:
    for x, z in ((-0.035, 0), (0.035, 0), (0, 0.055)):
        m.cone((x, -0.14, z), (x, 0.14, z), 0.034, 0.034, RED, 0, 8, 0.2)
    m.cone((0, -0.02, 0.018), (0, 0.03, 0.018), 0.078, 0.078, (236, 220, 180), 0, 9)
    m.cone((0, 0.14, 0.018), (0.05, 0.25, 0.02), 0.008, 0.008, (236, 226, 200), 0, 4)
    m.blob((0.05, 0.26, 0.02), 0.035, (255, 236, 150), 0, 1)


def _ball(m: MeshBuilder) -> None:
    m.blob((0, 0, 0), 0.20, (64, 64, 76), 0, 0.12, 2)


def _rock(m: MeshBuilder) -> None:
    m.blob((0, 0, 0), 0.40, (150, 130, 116), 0, 0.1, 0)
    m.blob((0.16, 0.12, 0.1), 0.28, (134, 116, 104), 0, 0.1, 0)


def _switch(m: MeshBuilder) -> None:
    """An iron plate with an arrow, hanging over the tracks."""
    m.cone((0, 0.34, 0), (0, 2.0, 0), 0.025, 0.025, IRON, 0, 5)
    m.cone((0, 0, -0.03), (0, 0, 0.03), 0.42, 0.42, (236, 232, 218), 0, 20, 0.35)
    m.cone((0, 0, 0.03), (0, 0, 0.045), 0.36, 0.36, RED, 0, 20, 0.45)
    m.box((-0.20, -0.05, 0.045), (0.08, 0.05, 0.06), (255, 250, 236), 0, 0.6)
    m.prism([(0.04, -0.15, 0.045), (0.04, 0.15, 0.045), (0.25, 0, 0.045)], [(0.04, -0.15, 0.06), (0.04, 0.15, 0.06), (0.25, 0, 0.06)], (255, 250, 236), 0, 0.6)


def _torch(m: MeshBuilder) -> None:
    """As a hand holds it."""
    m.cone((0, -0.05, 0), (0.46, -0.05, 0), 0.022, 0.030, WOOD_DARK, 0, 6)
    m.cone((0.40, -0.05, 0), (0.56, -0.05, 0), 0.052, 0.058, (90, 66, 50), 0, 7)


def _drill(m: MeshBuilder) -> None:
    """A steam engine on wheels; its front is at z 1.1."""
    brass, dark = (206, 160, 72), (70, 68, 78)
    m.cone((0, 1.15, -1.7), (0, 1.15, 0.95), 0.98, 0.98, (112, 74, 60), 0, 18)
    for z in (-1.5, -0.6, 0.3, 0.9):
        m.cone((0, 1.15, z), (0, 1.15, z + 0.12), 1.02, 1.02, brass, 0, 18)
    m.box((-1.30, 0.32, 0.85), (1.30, 2.0, 1.08), dark)
    m.box((-1.36, 0.28, 0.98), (1.36, 0.42, 1.12), brass)
    m.box((-1.36, 1.92, 0.98), (1.36, 2.04, 1.12), brass)
    m.cone((0, 2.0, 0.62), (0, 3.2, 0.62), 0.16, 0.13, dark, 0, 10)
    m.cone((0, 3.2, 0.62), (0, 3.45, 0.62), 0.14, 0.26, dark, 0, 10)
    for x in (-1.15, 1.15):
        for z in (-1.2, 0.1):
            m.cone((x - 0.12, 0.45, z), (x + 0.12, 0.45, z), 0.45, 0.45, dark, 0, 14)
            m.cone((x - 0.14, 0.45, z), (x + 0.14, 0.45, z), 0.14, 0.14, brass, 0, 8)
    for x in (-1.15, -0.6, 0.6, 1.15):
        for y in (0.5, 0.95, 1.55, 1.85):
            m.blob((x, y, 1.09), 0.035, brass, detail=0)


def _bit(m: MeshBuilder) -> None:
    """Turns around z."""
    steel = (168, 170, 184)
    m.cone((0, 0, 0), (0, 0, 1.55), 0.66, 0.02, steel, 0, 12)
    for i in range(34):
        a, t = i * 0.55, i / 34
        w = 0.72 * (1 - t)
        m.blob((math.cos(a) * w, math.sin(a) * w, t * 1.5), 0.13 * (1 - t) + 0.03, (232, 190, 96), detail=0)
    m.cone((0, 0, -0.15), (0, 0, 0.05), 0.78, 0.74, IRON, 0, 14)


def _valve(m: MeshBuilder) -> None:
    n = 10
    for i in range(n):
        a, b = i * math.tau / n, (i + 1) * math.tau / n
        m.cone((0.19 * math.cos(a), 0.19 * math.sin(a), 0.06), (0.19 * math.cos(b), 0.19 * math.sin(b), 0.06), 0.035, 0.035, (255, 255, 255), 1, 5, 0.3)
        if i % 2 == 0:
            m.cone((0, 0, 0.06), (0.18 * math.cos(a), 0.18 * math.sin(a), 0.06), 0.02, 0.02, (255, 255, 255), 1, 4, 0.3)
    m.cone((0, 0, -0.08), (0, 0, 0.10), 0.055, 0.055, (255, 255, 255), 1, 8, 0.3)


EXTRA = dict(dynamite=_dynamite, ball=_ball, rock=_rock, switch=_switch, torch=_torch, drill=_drill, bit=_bit, valve=_valve, hot=None)
MAKERS = dict(grave=_grave, mirror=_mirror, cannon=_cannon, lamp=_lamp, gate=_gate, gatling=_gatling, gold=_gold, bell=_melon, bench=_crate, barrel=_barrel, crate=_crate, trough=_trough, wagon=_wagon, hay=_hay, table=_table, flipped=_flipped, piano=_piano, bottle=_bottle, lantern=_lantern, tnt=_tnt, chandelier=_chandelier, horseshoe=_horseshoe, melon=_melon)


def holds_torch(person: Person) -> bool:
    return person.role.how == "torch" and person.state is State.COMES


class Things:
    def __init__(self, stage: Stage) -> None:
        self._meshes = {}
        def glows(m: MeshBuilder) -> None:
            m.blob((0, 0, 0.05), 0.20, (255, 70, 40), 0, 1)
        for key, make in {**MAKERS, **EXTRA, "hot": glows}.items():
            builder = MeshBuilder()
            make(builder)
            self._meshes[key] = Mesh(stage, builder)

    def place(self, props: list[Prop], time: float, missiles=(), people=()) -> None:
        data = {key: array("f") for key in self._meshes}
        for prop in props:
            if prop.is_broken:
                continue
            a = math.radians(prop.turn)
            c, s = math.cos(a), math.sin(a)
            up, forward, right = (0, 1, 0), (c, 0, -s), (s, 0, c)
            if prop.key == "chandelier" and not prop.is_loose:
                t = 0.03 * math.sin(time * 1.1)
                up, forward = (math.sin(t), math.cos(t), 0), (math.cos(t), -math.sin(t), 0)
            data[prop.key].extend(placed(prop.place, forward, up, right))
        for missile in missiles:
            a, b = math.radians(missile.tilt), math.radians(missile.turn)
            c, s, d, e = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
            turned = {"switch": ((1 if missile.place.x > 0 else -1, 0, 0), (0, 1, 0), (0, 0, 1))}.get(missile.key, ((d, 0, -e), (e * s, c, d * s), (e * c, -s, d * c)))
            data[missile.key].extend(placed(missile.place, *turned))
        for person in people:
            if holds_torch(person):
                data["torch"].extend(placed(person.body.joints["right hand"], (0, 1, 0), (-1, 0, 0), (0, 0, 1)))
            elif person.role.throws == "dynamite" and person.state in (State.COMES, State.AIMS):
                data["dynamite"].extend(placed(person.body.joints["right hand"] + Vector3(0, 0.05, 0)))
            if person.role.how == "drive" and person.is_danger:
                self._machine(data, person, time)
        for key, mesh in self._meshes.items():
            mesh.place(data[key])

    @staticmethod
    def _machine(data: dict, person, time: float) -> None:
        at = person.place + Vector3(0, 0.015 * math.sin(time * 40), 0)
        data["drill"].extend(placed(at))
        c, s = math.cos(time * 9), math.sin(time * 9)
        data["bit"].extend(placed(at + Vector3(0, 1.15, 1.15), (c, s, 0), (-s, c, 0), (0, 0, 1)))
        for spot in person.VALVES:
            place = at + Vector3(spot)
            is_open = (person.valve - person.place - Vector3(spot)).length() < 0.01
            big = 1.0 + 0.12 * math.sin(time * 12) if is_open else 0.8
            data["valve"].extend(placed(place, (big, 0, 0), (0, big, 0), (0, 0, 1), (255, 236, 160) if is_open else (110, 84, 60)))
            if is_open:
                data["hot"].extend(placed(place))

    def draw(self) -> None:
        for mesh in self._meshes.values():
            mesh.draw()

    def draw_shadow(self) -> None:
        for mesh in self._meshes.values():
            mesh.draw_shadow()
