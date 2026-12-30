"""People of the west, one mesh for every part of the body; and the revolver."""
from __future__ import annotations

import math
from array import array
from dataclasses import replace

from pygame import Vector3

from ..game import bounty
from ..game.people import Person, State
from ..game.skeleton import FOREARM, SHIN, THIGH, UPPER_ARM
from .mesh import MeshBuilder
from .stage import Mesh, Stage, placed

WHITE, BLACK, STEEL, STEEL_DARK, GOLD, LEATHER = (242, 240, 232), (34, 31, 36), (126, 132, 146), (74, 78, 92), (226, 184, 80), (112, 66, 40)
SKIN, TAN, DARK = (228, 176, 136), (196, 138, 98), (134, 88, 62)


def _tube(m: MeshBuilder, rings: list, color, sides: int = 8) -> None:
    """Rings from top to bottom: height, half depth, half width, how far in front. Two colours make stripes."""
    if isinstance(color[0], tuple):
        fine = []
        for a, b in zip(rings, rings[1:]):
            count = max(1, round(abs(a[0] - b[0]) / 0.045))
            fine += [tuple(x + (y - x) * i / count for x, y in zip(a, b)) for i in range(count)]
        fine.append(rings[-1])
        for i, pair in enumerate(zip(fine, fine[1:])):
            _tube(m, list(pair), color[i % 2], sides)
        return
    points = [[Vector3(ahead + depth * math.cos(a), y, width * math.sin(a)) for a in ((i + 0.5) * math.tau / sides for i in range(sides))] for y, depth, width, ahead in rings]
    for upper, lower in zip(points, points[1:]):
        m.prism(lower, upper, color)


def shaded(color, by: int) -> tuple:
    if isinstance(color[0], tuple):
        color = color[0]
    return tuple(max(0, min(255, c + by)) for c in color)


class Outfit:
    """What somebody wears."""

    def __init__(self, skin, hair, hat, coat, shirt, pants, boots=(82, 52, 38), scarf=None, is_masked: bool = False, beard: str = "", tails: bool = False, skirt: bool = False, star: bool = False, apron=None, kepi: bool = False, kind: str = "") -> None:
        """kind: "lamp" on a helmet, "top" hat, or a "sheet" over everything."""
        self.kepi, self.kind = kepi, kind
        self.skin, self.hair, self.hat, self.coat, self.shirt, self.pants, self.boots = skin, hair, hat, coat, shirt, pants, boots
        self.scarf, self.is_masked, self.beard, self.tails, self.skirt, self.star, self.apron = scarf, is_masked, beard, tails, skirt, star, apron

    def parts(self) -> dict:
        return {name: getattr(self, f"_{name}") for name in ("head", "cap", "chest", "pelvis", "upper_arm", "forearm", "hand", "thigh", "shin", "foot")}

    def _head(self, m: MeshBuilder) -> None:
        if self.kind == "sheet":
            _tube(m, [(0.33, 0.05, 0.05, -0.01), (0.30, 0.12, 0.11, -0.01), (0.20, 0.145, 0.135, 0.0), (0.05, 0.150, 0.150, 0.0), (-0.10, 0.17, 0.21, 0.0)], self.coat, 10)
            for side in (-1, 1):
                m.blob((0.128, 0.175, side * 0.048), 0.036, (24, 22, 30), detail=1, squash=1.4)
            m.blob((0.142, 0.075, 0), 0.030, (24, 22, 30), detail=1, squash=1.5)
            return
        skin, dark = self.skin, shaded(self.skin, -22)
        _tube(m, [(0.07, 0.055, 0.056, 0.0), (-0.05, 0.065, 0.068, 0.0)], dark)
        _tube(m, [(0.285, 0.05, 0.045, -0.01), (0.262, 0.094, 0.078, 0.0), (0.215, 0.108, 0.088, 0.0), (0.13, 0.106, 0.084, 0.008), (0.065, 0.086, 0.064, 0.018), (0.03, 0.055, 0.042, 0.030)], skin)
        m.prism([(0.105, 0.105, -0.018), (0.105, 0.105, 0.018), (0.144, 0.112, 0.0)], [(0.104, 0.17, -0.008), (0.104, 0.17, 0.008), (0.112, 0.17, 0.0)], skin)
        for side in (-1, 1):
            m.box((0.098, 0.150, side * 0.038 - 0.017), (0.114, 0.170, side * 0.038 + 0.017), WHITE)
            m.box((0.106, 0.150, side * 0.036 - 0.007), (0.117, 0.170, side * 0.036 + 0.007), BLACK)
            m.box((0.098, 0.174, side * 0.040 - 0.024), (0.120, 0.187, side * 0.040 + 0.024), self.hair)
            m.box((-0.02, 0.12, side * 0.092 - 0.010), (0.022, 0.175, side * 0.092 + 0.010), dark)
        _tube(m, [(0.300, 0.055, 0.05, -0.012), (0.272, 0.108, 0.092, -0.012), (0.215, 0.118, 0.098, -0.024)], self.hair)
        m.box((-0.128, 0.03 if self.skirt else 0.08, -0.088), (-0.030, 0.24, 0.088), self.hair, narrower=0.012)
        if self.is_masked:
            m.prism([(0.060, -0.045, -0.050), (0.060, -0.045, 0.050), (0.135, -0.030, 0.0)], [(0.100, 0.118, -0.088), (0.100, 0.118, 0.088), (0.156, 0.122, 0.0)], self.scarf)
            m.box((-0.12, 0.055, -0.094), (0.100, 0.118, 0.094), self.scarf)
        else:
            m.box((0.092, 0.069, -0.026), (0.111, 0.079, 0.026), (152, 78, 68))
        if self.beard:
            for side in (-1, 1):
                m.box((0.100, 0.078, min(0, side * 0.048)), (0.128, 0.102, max(0, side * 0.048)), self.hair)
                if self.beard == "long":
                    m.box((0.090, 0.030, side * 0.046 - 0.011), (0.118, 0.095, side * 0.046 + 0.011), self.hair)
            if self.beard == "full":
                _tube(m, [(0.085, 0.100, 0.082, 0.016), (0.03, 0.078, 0.062, 0.030), (-0.03, 0.040, 0.034, 0.042)], self.hair)

    def _cap(self, m: MeshBuilder) -> None:
        if self.hat is None:
            return
        if self.skirt:           # a bonnet
            _tube(m, [(0.345, 0.05, 0.05, -0.03), (0.310, 0.115, 0.115, -0.03), (0.20, 0.120, 0.125, -0.055), (0.08, 0.090, 0.108, -0.075)], self.hat)
            for side in (-1, 1):
                m.prism([(0.02, 0.09, side * 0.115), (0.02, 0.09, side * 0.130), (0.15, 0.12, side * 0.150), (0.15, 0.12, side * 0.138)], [(0.02, 0.30, side * 0.105), (0.02, 0.30, side * 0.120), (0.13, 0.33, side * 0.120), (0.13, 0.33, side * 0.105)], self.hat)
            m.prism([(0.02, 0.29, -0.12), (0.02, 0.29, 0.12), (0.13, 0.32, 0.12), (0.13, 0.32, -0.12)], [(0.02, 0.33, -0.09), (0.02, 0.33, 0.09), (0.15, 0.35, 0.09), (0.15, 0.35, -0.09)], self.hat)
            return
        if self.kind == "lamp":
            _tube(m, [(0.345, 0.05, 0.05, 0.0), (0.325, 0.11, 0.10, 0.0), (0.225, 0.150, 0.130, 0.0)], self.hat, 12)
            _tube(m, [(0.232, 0.180, 0.150, 0.01), (0.212, 0.182, 0.152, 0.01)], self.hat, 12)
            m.cone((0.10, 0.285, 0), (0.17, 0.285, 0), 0.045, 0.055, STEEL_DARK, 0, 10)
            m.cone((0.17, 0.285, 0), (0.18, 0.285, 0), 0.048, 0.048, (255, 232, 160), 0, 10, 1.0)
            return
        if self.kind == "top":
            _tube(m, [(0.560, 0.125, 0.115, 0.0), (0.540, 0.130, 0.120, 0.0), (0.225, 0.118, 0.104, 0.0)], self.hat, 12)
            _tube(m, [(0.290, 0.124, 0.110, 0.0), (0.245, 0.122, 0.108, 0.0)], self.scarf, 12)
            _tube(m, [(0.234, 0.205, 0.180, 0.0), (0.216, 0.205, 0.180, 0.0)], self.hat, 14)
            return
        if self.kepi:
            _tube(m, [(0.350, 0.085, 0.080, 0.012), (0.335, 0.100, 0.092, 0.012), (0.225, 0.124, 0.106, 0.0)], self.hat, 10)
            _tube(m, [(0.245, 0.127, 0.109, 0.0), (0.222, 0.128, 0.110, 0.0)], GOLD, 10)
            m.prism([(0.10, 0.215, -0.08), (0.10, 0.215, 0.08), (0.205, 0.195, 0.045), (0.205, 0.195, -0.045)], [(0.10, 0.230, -0.08), (0.10, 0.230, 0.08), (0.200, 0.207, 0.045), (0.200, 0.207, -0.045)], BLACK)
            return
        n, brim = 14, []
        for i in range(n):          # the brim is turned up at the sides
            a = i * math.tau / n
            brim.append((0.225 * math.cos(a) + 0.005, 0.222 + 0.050 * math.sin(a) ** 2 - 0.018 * math.cos(a) ** 2, 0.205 * math.sin(a)))
        low = [(x, y - 0.012, z) for x, y, z in brim]
        for i in range(n):
            j = (i + 1) % n
            m.face([(0, 0.240, 0), brim[i], brim[j]], self.hat, inside=(0, 0, 0))
            m.face([(0, 0.218, 0), low[i], low[j]], shaded(self.hat, -20), inside=(0, 1, 0))
            m.face([low[i], low[j], brim[j], brim[i]], self.hat, inside=(0, 0.22, 0))
        _tube(m, [(0.385, 0.072, 0.050, 0.0), (0.372, 0.104, 0.080, 0.0), (0.262, 0.122, 0.104, 0.0), (0.225, 0.126, 0.108, 0.0)], self.hat, 10)
        _tube(m, [(0.272, 0.127, 0.109, 0.0), (0.240, 0.130, 0.112, 0.0)], shaded(self.hat, -46), 10)

    def _chest(self, m: MeshBuilder) -> None:
        coat = self.coat
        _tube(m, [(0.42, 0.06, 0.09, 0.0), (0.385, 0.105, 0.185, 0.0), (0.27, 0.142, 0.200, 0.008), (0.12, 0.122, 0.168, 0.004), (-0.05, 0.116, 0.156, 0.0)], coat)
        inside = (-3, 0, 0)
        if isinstance(coat[0], tuple):
            return
        m.face([(0.124, 0.39, -0.060), (0.124, 0.39, 0.060), (0.156, 0.24, 0.078), (0.136, -0.04, 0.070), (0.136, -0.04, -0.070), (0.156, 0.24, -0.078)], self.shirt, inside=inside)
        if self.apron:
            m.face([(0.150, 0.33, -0.085), (0.150, 0.33, 0.085), (0.168, 0.20, 0.110), (0.146, -0.05, 0.115), (0.146, -0.05, -0.115), (0.168, 0.20, -0.110)], self.apron, inside=inside)
        else:
            for y in (0.02, 0.11, 0.20, 0.28):
                m.box((0.142 + 0.02 * (0.1 < y < 0.3), y, -0.008), (0.156 + 0.02 * (0.1 < y < 0.3), y + 0.016, 0.008), GOLD)
        if self.scarf and not self.is_masked:
            _tube(m, [(0.440, 0.066, 0.076, 0.004), (0.395, 0.096, 0.112, 0.008)], self.scarf)
            m.prism([(0.115, 0.385, -0.055), (0.115, 0.385, 0.055), (0.125, 0.385, 0.055), (0.125, 0.385, -0.055)], [(0.160, 0.285, -0.005), (0.160, 0.285, 0.005), (0.168, 0.285, 0.005), (0.168, 0.285, -0.005)], self.scarf)
        if self.star:
            points = [(0.170 - 0.02 * abs(math.sin(i)), 0.265 + math.cos(i * math.pi / 5) * (0.044 if i % 2 == 0 else 0.019), -0.105 + math.sin(i * math.pi / 5) * (0.044 if i % 2 == 0 else 0.019)) for i in range(10)]
            for i in range(10):
                m.face([(0.172, 0.265, -0.105), points[i], points[(i + 1) % 10]], GOLD, 0, 0.3, inside=(-3, 0, 0))

    def _pelvis(self, m: MeshBuilder) -> None:
        if self.skirt:
            _tube(m, [(0.12, 0.112, 0.150, 0.0), (0.0, 0.150, 0.180, 0.0), (-0.40, 0.270, 0.290, 0.0), (-0.80, 0.350, 0.360, 0.0)], self.coat, 12)
            _tube(m, [(-0.70, 0.352, 0.362, 0.0), (-0.74, 0.362, 0.372, 0.0)], self.shirt, 12)
            return
        _tube(m, [(0.13, 0.116, 0.158, 0.0), (0.02, 0.126, 0.172, 0.0), (-0.07, 0.128, 0.180, 0.0), (-0.13, 0.09, 0.13, 0.0)], self.pants)
        _tube(m, [(0.055, 0.136, 0.182, 0.0), (0.0, 0.140, 0.186, 0.0)], LEATHER)
        m.box((0.128, 0.004, -0.030), (0.150, 0.050, 0.030), GOLD)
        m.box((-0.045, -0.20, 0.172), (0.045, 0.02, 0.220), LEATHER, narrower=0.004)          # the holster
        if self.tails:
            for x in (1, -1):
                for side in (-1, 1) if x > 0 else (0,):
                    a, b = ((side * 0.06, side * 0.20) if side else (-0.20, 0.20))
                    m.prism([(x * 0.215, -0.62, a * 1.25), (x * 0.215, -0.62, b * 1.25), (x * 0.195, -0.62, b * 1.25), (x * 0.195, -0.62, a * 1.25)],
                            [(x * 0.140, 0.13, a), (x * 0.140, 0.13, b * 0.86), (x * 0.115, 0.13, b * 0.86), (x * 0.115, 0.13, a)], self.coat)
        if self.apron:
            m.prism([(0.190, -0.48, -0.16), (0.190, -0.48, 0.16), (0.180, -0.48, 0.16), (0.180, -0.48, -0.16)], [(0.146, 0.12, -0.12), (0.146, 0.12, 0.12), (0.136, 0.12, 0.12), (0.136, 0.12, -0.12)], self.apron)

    def _upper_arm(self, m: MeshBuilder) -> None:
        sleeve = self.coat if self.tails or self.skirt or self.star or self.kepi else self.shirt
        _tube(m, [(0.055, 0.046, 0.046, 0.0), (0.0, 0.074, 0.070, 0.0), (-0.14, 0.068, 0.064, 0.0), (-UPPER_ARM - 0.03, 0.060, 0.056, 0.0)], sleeve)

    def _forearm(self, m: MeshBuilder) -> None:
        n, sleeve = FOREARM, self.coat if self.tails or self.skirt or self.star or self.kepi else self.shirt
        _tube(m, [(0.04, 0.052, 0.050, 0.0), (-0.05, 0.062, 0.058, 0.0), (-n + 0.06, 0.054, 0.050, 0.0)], sleeve)
        _tube(m, [(-n + 0.09, 0.036, 0.035, 0.0), (-n, 0.034, 0.033, 0.0)], self.skin)

    def _hand(self, m: MeshBuilder) -> None:
        _tube(m, [(0.02, 0.032, 0.033, 0.0), (-0.03, 0.044, 0.036, 0.004), (-0.09, 0.048, 0.036, 0.006), (-0.125, 0.036, 0.028, 0.006)], self.skin, 6)

    def _thigh(self, m: MeshBuilder) -> None:
        n = THIGH
        _tube(m, [(0.05, 0.070, 0.070, 0.0), (0.0, 0.106, 0.096, 0.0), (-0.16, 0.100, 0.090, 0.003), (-n, 0.074, 0.070, 0.0), (-n - 0.05, 0.055, 0.055, 0.0)], self.pants)

    def _shin(self, m: MeshBuilder) -> None:
        n = SHIN
        _tube(m, [(0.05, 0.05, 0.05, 0.0), (0.0, 0.074, 0.070, 0.0), (-0.10, 0.076, 0.072, -0.006)], self.pants)
        _tube(m, [(-0.07, 0.084, 0.080, -0.006), (-0.16, 0.080, 0.075, -0.008), (-n, 0.055, 0.050, 0.0)], self.boots)

    def _foot(self, m: MeshBuilder) -> None:
        m.prism([(-0.075, -0.088, -0.038), (0.085, -0.088, -0.048), (0.185, -0.088, -0.016), (0.185, -0.088, 0.016), (0.085, -0.088, 0.048), (-0.075, -0.088, 0.038)],
                [(-0.060, 0.030, -0.038), (0.045, 0.030, -0.040), (0.170, -0.045, -0.012), (0.170, -0.045, 0.012), (0.045, 0.030, 0.040), (-0.060, 0.030, 0.038)], self.boots)
        for side in (-1, 1):
            m.cone((-0.06, -0.02, side * 0.03), (-0.115, -0.025, 0), 0.007, 0.007, STEEL, 0, 4)
        m.blob((-0.125, -0.025, 0), 0.022, STEEL, detail=0)


OUTFITS = {
    "red": Outfit(TAN, (70, 42, 30), (124, 82, 52), (92, 62, 46), (206, 184, 150), (82, 84, 104), scarf=(200, 44, 40), is_masked=True),
    "brown": Outfit(SKIN, (44, 32, 28), (74, 52, 42), (146, 96, 56), (120, 134, 142), (112, 88, 66), scarf=(56, 92, 150), beard="full"),
    "black": Outfit(TAN, (28, 24, 26), (40, 36, 42), (58, 54, 62), (164, 60, 50), (48, 46, 54), scarf=(236, 226, 206), is_masked=True, tails=True),
    "clerk": Outfit(SKIN, (120, 82, 48), None, (236, 232, 218), (236, 232, 218), (74, 78, 92), (44, 38, 40), apron=(94, 132, 104)),
    "banker": Outfit(SKIN, (196, 192, 184), None, (92, 88, 100), (240, 236, 224), (74, 70, 82), (32, 30, 34), scarf=(150, 40, 46), beard="short"),
    "lady": Outfit(SKIN, (150, 84, 44), (240, 228, 200), (92, 124, 176), (244, 238, 222), (92, 124, 176), skirt=True),
    "sheriff": Outfit(SKIN, (96, 62, 38), (196, 156, 104), (128, 88, 56), (226, 212, 178), (72, 82, 112), scarf=(178, 46, 40), star=True),
    "crow": Outfit(shaded(SKIN, -14), (176, 172, 168), (26, 24, 30), (34, 32, 40), (120, 116, 124), (44, 42, 50), (24, 22, 26), scarf=(98, 20, 28), beard="long", tails=True)}

STRIPES = ((232, 226, 212), (58, 60, 72))
OUTFITS |= {
    "guard": Outfit(SKIN, (70, 48, 34), (44, 56, 96), (48, 62, 108), (222, 214, 196), (62, 70, 98), (30, 28, 32), kepi=True, beard="short"),
    "warden": Outfit(SKIN, (168, 164, 158), (36, 42, 74), (38, 46, 84), (222, 214, 196), (44, 48, 70), (30, 28, 32), kepi=True, beard="full", tails=True),
    "convict": Outfit(TAN, (84, 58, 40), None, STRIPES, STRIPES, STRIPES, (60, 44, 36)),
    "conductor": Outfit(SKIN, (150, 146, 140), (52, 92, 66), (56, 98, 70), (236, 230, 214), (46, 52, 56), (30, 28, 32), kepi=True, beard="long"),
    "mary": Outfit(SKIN, (162, 62, 34), (40, 34, 38), (150, 40, 42), (236, 226, 204), (54, 46, 52), (30, 26, 28), scarf=(236, 196, 84), tails=True),
    "pete": Outfit(TAN, (120, 86, 54), (176, 142, 98), (150, 122, 84), (188, 170, 138), (112, 96, 78), scarf=(128, 142, 92), beard="full"),
    "doc": Outfit(SKIN, (60, 44, 36), (54, 46, 62), (92, 58, 102), (240, 234, 220), (60, 56, 70), (28, 26, 30), scarf=(214, 180, 74), beard="short", tails=True),
    "lopez": Outfit(DARK, (30, 24, 24), (214, 178, 108), (176, 74, 46), (240, 228, 200), (70, 62, 60), scarf=(60, 132, 92), beard="long"),
    "ash": Outfit(SKIN, (206, 200, 196), (92, 94, 106), (112, 116, 132), (58, 60, 74), (74, 76, 90), (40, 38, 44), scarf=(196, 60, 84), tails=True),
    "preacher": Outfit(shaded(SKIN, 8), (24, 22, 26), (22, 20, 24), (26, 24, 30), (236, 234, 230), (28, 26, 32), (18, 16, 20), beard="full", tails=True)}



SHEET = (222, 226, 236)
OUTFITS |= {
    "miner": Outfit(TAN, (62, 44, 34), (126, 98, 52), (104, 92, 78), (146, 74, 56), (74, 78, 96), (48, 38, 34), beard="full", kind="lamp"),
    "otto": Outfit(SKIN, (190, 104, 52), (92, 92, 104), (72, 62, 60), (176, 60, 48), (62, 60, 70), (36, 32, 32), beard="full", kind="lamp"),
    "sailor": Outfit(TAN, (74, 50, 34), (232, 230, 222), ((232, 230, 222), (52, 76, 122)), (232, 230, 222), (48, 60, 92), (34, 32, 36), kepi=True, beard="short"),
    "gambler": Outfit(SKIN, (34, 28, 28), (44, 44, 54), (74, 116, 104), (240, 236, 224), (52, 48, 58), (28, 26, 30), scarf=(226, 184, 80), beard="long"),
    "duval": Outfit(SKIN, (52, 40, 36), (32, 40, 70), (34, 44, 82), (240, 234, 220), (226, 220, 204), (28, 26, 30), scarf=(200, 44, 40), beard="full", tails=True, kepi=True),
    "ghost": Outfit(SHEET, SHEET, None, SHEET, SHEET, SHEET, SHEET, skirt=True, kind="sheet"),
    "mirage": Outfit(SKIN, (30, 24, 34), (30, 26, 38), (98, 44, 122), (240, 236, 228), (46, 40, 56), (24, 22, 28), scarf=(214, 52, 70), beard="long", tails=True, kind="top")}


OUTFITS |= {
    "belle": Outfit(SKIN, (156, 62, 34), (236, 226, 200), (46, 104, 92), (244, 238, 222), (46, 104, 92), skirt=True),
    "marshal": Outfit(SKIN, (156, 62, 34), (236, 226, 200), (46, 104, 92), (244, 238, 222), (46, 104, 92), skirt=True, star=True),
    "judge": Outfit(shaded(SKIN, 6), (214, 210, 204), (30, 28, 34), (44, 36, 46), (244, 240, 230), (40, 36, 44), (24, 22, 26), scarf=(120, 30, 38), beard="full", tails=True, kind="top"),
    "jailed": Outfit(shaded(SKIN, 6), (214, 210, 204), None, STRIPES, STRIPES, STRIPES, (60, 44, 36), beard="full")}


def sewn(key: str) -> Outfit:
    """What a wanted poster describes."""
    hat, scarf, coat, face = key.removeprefix("look:").split("|")
    return Outfit(SKIN, (84, 56, 36), bounty.HATS[hat], bounty.COATS[coat], (214, 204, 182), (88, 84, 92), scarf=bounty.SCARVES[scarf], beard=bounty.FACES[face], tails=True)


def gun_mesh(m: MeshBuilder, end: float = 0.300, thick: float = 1.0, steel=STEEL, dark=STEEL_DARK, trim=GOLD, wood=(134, 76, 42), rib: bool = False) -> None:
    """The barrel points along x, the grip down. As long as a hand and a half. end: of the barrel; thick: of barrel and drum."""
    m.cone((0.075, 0.052, 0), (end, 0.052, 0), 0.0135 * thick, 0.0125 * thick, steel, 0, 8)
    m.box((0.075, 0.026, -0.008), (end - 0.015, 0.040, 0.008), dark)
    m.box((end - 0.012, 0.062, -0.003), (end - 0.002, 0.066 + 0.012 * thick, 0.003), dark)
    if rib:
        m.box((0.070, 0.064, -0.006), (end - 0.004, 0.074, 0.006), steel)
        m.cone((0.074, 0.030, -0.018), (0.074, 0.030, 0.018), 0.010, 0.010, trim, 0, 8)
    m.box((-0.022, 0.012, -0.014), (0.082, 0.030, 0.014), trim if thick > 1.1 else steel)
    m.box((-0.022, 0.030, -0.012), (0.004, 0.082, 0.012), steel)
    m.box((0.004, 0.056 + 0.018 * thick, -0.009), (0.080, 0.066 + 0.018 * thick, 0.009), steel)
    drum = 0.029 * (1 + (thick - 1) * 0.7)
    m.cone((0.008, 0.050, 0), (0.072, 0.050, 0), drum, drum, dark, 0, 12)
    for i in range(6):
        a = i * math.tau / 6
        m.cone((0.004, 0.050 + 0.62 * drum * math.cos(a), 0.62 * drum * math.sin(a)), (0.008, 0.050 + 0.62 * drum * math.cos(a), 0.62 * drum * math.sin(a)), 0.0065, 0.0065, GOLD, 0, 6)
    m.prism([(-0.040, 0.070, -0.006), (-0.020, 0.070, -0.006), (-0.020, 0.070, 0.006), (-0.040, 0.070, 0.006)], [(-0.056, 0.104, -0.006), (-0.040, 0.100, -0.006), (-0.040, 0.100, 0.006), (-0.056, 0.104, 0.006)], dark)
    _grip(m, trim, wood)


def _grip(m: MeshBuilder, trim, wood) -> None:
    for a, b in (((0.018, 0.012), (0.020, -0.014)), ((0.020, -0.014), (0.050, -0.016)), ((0.050, -0.016), (0.062, 0.012))):
        m.cone((*a, 0), (*b, 0), 0.0035, 0.0035, trim, 0, 5)
    m.prism([(-0.082, -0.092, -0.017), (-0.036, -0.100, -0.017), (-0.036, -0.100, 0.017), (-0.082, -0.092, 0.017)], [(-0.026, 0.034, -0.013), (0.010, 0.016, -0.013), (0.010, 0.016, 0.013), (-0.026, 0.034, 0.013)], wood)


def _coach_mesh(m: MeshBuilder) -> None:
    """Two barrels side by side, cut short."""
    wood = (112, 62, 36)
    for side in (-1, 1):
        m.cone((0.060, 0.052, side * 0.0175), (0.430, 0.050, side * 0.0165), 0.0185, 0.0165, STEEL_DARK, 0, 10)
        m.cone((0.430, 0.050, side * 0.0165), (0.432, 0.050, side * 0.0165), 0.0115, 0.0115, BLACK, 0, 8)
        m.prism([(-0.030, 0.066, side * 0.012 - 0.004), (-0.012, 0.066, side * 0.012 - 0.004), (-0.012, 0.066, side * 0.012 + 0.004), (-0.030, 0.066, side * 0.012 + 0.004)], [(-0.050, 0.098, side * 0.014 - 0.004), (-0.036, 0.096, side * 0.014 - 0.004), (-0.036, 0.096, side * 0.014 + 0.004), (-0.050, 0.098, side * 0.014 + 0.004)], STEEL)
    m.box((0.070, 0.064, -0.004), (0.425, 0.072, 0.004), STEEL)
    m.blob((0.420, 0.075, 0), 0.005, GOLD, detail=0)
    m.box((-0.024, 0.014, -0.026), (0.070, 0.074, 0.026), STEEL)
    m.box((0.090, 0.012, -0.024), (0.260, 0.036, 0.024), wood, narrower=0.004)
    _grip(m, STEEL, wood)


def _yellow_mesh(m: MeshBuilder) -> None:
    """Brass between a long barrel and a short stock."""
    wood = (142, 78, 40)
    m.cone((0.130, 0.060, 0), (0.560, 0.060, 0), 0.0130, 0.0120, (84, 92, 116), 0, 8)
    m.cone((0.130, 0.034, 0), (0.535, 0.034, 0), 0.0105, 0.0105, (84, 92, 116), 0, 8)
    m.box((0.548, 0.070, -0.003), (0.556, 0.084, 0.003), GOLD)
    m.box((-0.026, 0.010, -0.016), (0.150, 0.080, 0.016), GOLD)
    m.box((0.040, 0.030, 0.016), (0.090, 0.050, 0.019), (150, 112, 48))
    m.box((0.150, 0.020, -0.017), (0.330, 0.052, 0.017), wood, narrower=0.003)
    m.box((0.330, 0.020, -0.018), (0.342, 0.070, 0.018), GOLD)
    m.prism([(-0.036, 0.074, -0.005), (-0.018, 0.074, -0.005), (-0.018, 0.074, 0.005), (-0.036, 0.074, 0.005)], [(-0.052, 0.104, -0.005), (-0.038, 0.102, -0.005), (-0.038, 0.102, 0.005), (-0.052, 0.104, 0.005)], STEEL_DARK)
    for a, b in (((0.052, 0.010), (0.040, -0.040)), ((0.040, -0.040), (-0.010, -0.075)), ((-0.010, -0.075), (-0.040, -0.060))):
        m.cone((*a, 0), (*b, 0), 0.0045, 0.0045, STEEL_DARK, 0, 5)
    _grip(m, GOLD, wood)


# how each gun is built, and how far in front its muzzle is
ARM_LOOKS = {
    "colt": (gun_mesh, 0.33), "schofield": (lambda m: gun_mesh(m, 0.330, 1.0, (190, 194, 204), (126, 130, 144), STEEL, (58, 40, 34), True), 0.35),
    "navies": (lambda m: gun_mesh(m, 0.320, 0.95, (84, 92, 116), (58, 62, 82), GOLD, (232, 222, 196)), 0.34),
    "dragoon": (lambda m: gun_mesh(m, 0.375, 1.45, (104, 104, 112), (66, 66, 76), GOLD, (92, 50, 30)), 0.40),
    "coach": (_coach_mesh, 0.45), "yellow": (_yellow_mesh, 0.58)}


def held_gun_mesh(m: MeshBuilder) -> None:
    """As a hand holds it: the hand points along -y."""
    raw = MeshBuilder()
    gun_mesh(raw)
    f = MeshBuilder.FLOATS
    for i in range(0, len(raw.data), f):
        x, y, z, nx, ny, nz, *look = raw.data[i:i + f]
        m.data.extend((y - 0.005, -x - 0.075, z, ny, -nx, nz, *look))


def _pointed(bone, person: Person, eye: Vector3):
    """The hand with the gun, turned to the player."""
    aiming, kick = person.state is State.AIMS, 0.0
    t = min(1.0, person.time / 0.28) if aiming else 1.0
    if not aiming:
        kick = math.exp(-person.time * 7) * 0.7
    way = (eye - bone.place).normalize()
    way = (way + Vector3(0, kick, 0)).normalize()
    up = (bone.up * (1 - t) - way * t).normalize()        # the hand points along -up
    right = up.cross(Vector3(0, 1, 0)).normalize()
    right = right if right.dot(bone.right) > 0 else -right
    forward = up.cross(right)
    return replace(bone, up=up, right=right, forward=forward if forward.y > 0 else -forward)


class Figures:
    def __init__(self, stage: Stage) -> None:
        self._stage, self._meshes = stage, {}
        for key, outfit in OUTFITS.items():
            self._sew(key, outfit)
        gun = MeshBuilder()
        held_gun_mesh(gun)
        self._gun = Mesh(stage, gun)

    def _sew(self, key: str, outfit: Outfit) -> None:
        for part, build in outfit.parts().items():
            if outfit.skirt and part in ("thigh", "shin"):
                continue
            builder = MeshBuilder()
            build(builder)
            if builder.count:
                self._meshes[key, part] = Mesh(self._stage, builder)

    def place(self, people: list[Person], drawn: bool = True, eye: Vector3 | None = None) -> None:
        for person in people:
            if (person.outfit, "head") not in self._meshes:
                self._sew(person.outfit, sewn(person.outfit))
        data, guns = {name: array("f") for name in self._meshes}, array("f")
        for person in people:
            if person.is_smashed or person.state is State.GONE or person.role.how == "appear" and person.state in (State.WAITS, State.HIDES) or person.state is State.WAITS and person.role.how not in ("stand", "sit"):
                continue
            body, key, hands = person.body, person.outfit, 0
            is_holstered = not drawn and person.role.how == "stand" and not person.is_friend and person.role.aim == 99
            for bone in body.bones:
                if bone.part == "hand" and hands == 1 and eye and person.shows_gun and person.state in (State.AIMS, State.SHOT) and not is_holstered and not person.role.throws:
                    bone = _pointed(bone, person, getattr(person, "target", None) or eye)
                look = placed(bone.place, bone.forward * body.size, bone.up * body.size, bone.right * body.size)
                if (key, bone.part) in data:
                    data[key, bone.part].extend(look)
                if bone.part == "head" and person.has_hat and (key, "cap") in data:
                    data[key, "cap"].extend(look)
                if bone.part == "hand":
                    hands += 1
                    if hands == 2 and person.shows_gun and not is_holstered:
                        fallen = max(0.0, min(1.0, (person.time - 0.35) / 0.3)) if person.state is State.FALLS else 0.0
                        if fallen:        # it slips out of the hand and lies on the ground
                            floor = person.place.y + 0.03
                            place = Vector3(bone.place.x, bone.place.y + (floor - bone.place.y) * fallen ** 2, bone.place.z)
                            look = placed(place, person.way, Vector3(-person.way.z, 0, person.way.x), Vector3(0, 1, 0))
                        guns.extend(look)
                if bone.part == "pelvis" and is_holstered and person.has_gun:
                    guns.extend(placed(bone.place + (bone.up * 0.10 + bone.right * 0.196) * body.size, bone.forward, bone.up, bone.right))
        for name, mesh in self._meshes.items():
            mesh.place(data[name])
        self._gun.place(guns)

    def cap(self, outfit: str) -> Mesh | None:
        return self._meshes.get((outfit, "cap"))

    def draw(self) -> None:
        for mesh in (*self._meshes.values(), self._gun):
            mesh.draw()

    def draw_shadow(self) -> None:
        for mesh in (*self._meshes.values(), self._gun):
            mesh.draw_shadow()
