"""The body of a fighter, cut from flat faces, one mesh for every part."""
from __future__ import annotations

import math
from array import array
from collections.abc import Iterable

from pygame import Vector3

from ..fight.skeleton import FOREARM, SHIN, THIGH, UPPER_ARM, Body
from ..fight.style import Style
from .mesh import MeshBuilder
from .stage import Mesh, Stage, placed

SKIN, SKIN_DARK = (226, 172, 132), (206, 148, 112)
HAIR, WHITE, BLACK = (44, 34, 32), (244, 242, 236), (36, 34, 40)
CLOTH = (255, 255, 255)      # takes the colour of the fighter


def _tube(m: MeshBuilder, rings: list, color, tint: float = 0.0, sides: int = 8) -> None:
    """Rings from top to bottom: height, half depth, half width, how far in front."""
    points = [[Vector3(ahead + depth * math.cos(a), y, width * math.sin(a)) for a in ((i + 0.5) * math.tau / sides for i in range(sides))]
              for y, depth, width, ahead in rings]
    for upper, lower in zip(points, points[1:]):
        m.prism(lower, upper, color, tint)


# --- Ren: a karate suit and a headband ---

def _head(m: MeshBuilder) -> None:
    _tube(m, [(0.07, 0.055, 0.058, 0.0), (-0.05, 0.065, 0.07, 0.0)], SKIN_DARK)
    _tube(m, [(0.27, 0.075, 0.07, 0.0), (0.215, 0.108, 0.088, 0.0), (0.13, 0.108, 0.086, 0.008), (0.065, 0.088, 0.066, 0.018), (0.03, 0.055, 0.042, 0.032)], SKIN)
    _tube(m, [(0.305, 0.055, 0.05, -0.012), (0.272, 0.108, 0.094, -0.010), (0.225, 0.122, 0.100, -0.012)], HAIR)
    m.box((-0.13, 0.09, -0.088), (-0.02, 0.24, 0.088), HAIR, narrower=0.012)
    _tube(m, [(0.232, 0.120, 0.099, 0.0), (0.200, 0.120, 0.099, 0.0)], CLOTH, 1)          # the headband and its ends
    for z, drop in ((-0.018, 0.10), (0.022, 0.03)):
        m.face([(-0.12, 0.225, z), (-0.12, 0.20, z), (-0.27, drop, z * 3), (-0.28, drop + 0.04, z * 3)], CLOTH, 1, inside=(-0.15, 0.15, 1))
        m.face([(-0.12, 0.225, z), (-0.12, 0.20, z), (-0.27, drop, z * 3), (-0.28, drop + 0.04, z * 3)], CLOTH, 1, inside=(-0.15, 0.15, -1))
    m.prism([(0.105, 0.105, -0.018), (0.105, 0.105, 0.018), (0.142, 0.112, 0.0)], [(0.104, 0.17, -0.009), (0.104, 0.17, 0.009), (0.112, 0.17, 0.0)], SKIN)
    for side in (-1, 1):
        m.box((0.098, 0.152, side * 0.038 - 0.017), (0.114, 0.172, side * 0.038 + 0.017), WHITE)
        m.box((0.106, 0.152, side * 0.036 - 0.007), (0.117, 0.172, side * 0.036 + 0.007), BLACK)
        m.box((0.098, 0.178, side * 0.040 - 0.022), (0.118, 0.190, side * 0.040 + 0.022), HAIR)
        m.box((-0.02, 0.12, side * 0.092 - 0.010), (0.022, 0.175, side * 0.092 + 0.010), SKIN_DARK)
    m.box((0.090, 0.070, -0.026), (0.110, 0.079, 0.026), (150, 78, 68))


def _chest(m: MeshBuilder) -> None:
    """Starts 0.10 above the hips."""
    _tube(m, [(0.42, 0.06, 0.09, 0.0), (0.385, 0.105, 0.19, 0.0), (0.27, 0.142, 0.205, 0.008), (0.12, 0.118, 0.165, 0.004), (-0.05, 0.112, 0.152, 0.0)], CLOTH, 1)
    front = (3, 0, 0)
    for corners, color, tint in (([(0.118, 0.39, -0.055), (0.118, 0.39, 0.055), (0.1575, 0.25, 0.0), (0.1575, 0.25, 0.0)], SKIN, 0),
                                 ([(0.121, 0.395, -0.080), (0.121, 0.395, -0.052), (0.161, 0.235, 0.012), (0.161, 0.215, -0.008)], WHITE, 0),
                                 ([(0.122, 0.395, 0.080), (0.122, 0.395, 0.052), (0.162, 0.235, -0.012), (0.162, 0.200, 0.004)], WHITE, 0)):
        m.face([Vector3(c) + Vector3(0.004, 0, 0) for c in corners], color, tint, inside=-Vector3(front))


def _pelvis(m: MeshBuilder) -> None:
    _tube(m, [(0.13, 0.112, 0.155, 0.0), (0.02, 0.125, 0.172, 0.0), (-0.07, 0.128, 0.180, 0.0), (-0.13, 0.09, 0.13, 0.0)], CLOTH, 1)
    _tube(m, [(0.105, 0.128, 0.170, 0.0), (0.045, 0.132, 0.177, 0.0)], BLACK)
    m.box((0.118, 0.045, -0.035), (0.155, 0.110, 0.035), BLACK, narrower=0.004)
    for z in (-0.05, 0.03):
        m.prism([(0.150, -0.15, z * 1.6), (0.150, -0.15, z * 1.6 + 0.035), (0.162, -0.15, z * 1.6 + 0.035), (0.162, -0.15, z * 1.6)],
                [(0.130, 0.07, z), (0.130, 0.07, z + 0.03), (0.142, 0.07, z + 0.03), (0.142, 0.07, z)], BLACK)
    for x, sign in ((0.128, 1), (-0.128, -1)):      # the skirt of the jacket
        m.prism([(x * 1.18, -0.19, -0.165), (x * 1.18, -0.19, 0.165), (x * 1.08, -0.19, 0.165), (x * 1.08, -0.19, -0.165)],
                [(x, 0.05, -0.15), (x, 0.05, 0.15), (x * 0.9, 0.05, 0.15), (x * 0.9, 0.05, -0.15)], CLOTH, 1)


def _upper_arm(m: MeshBuilder) -> None:
    n = UPPER_ARM
    _tube(m, [(0.055, 0.050, 0.050, 0.0), (0.01, 0.082, 0.080, 0.0), (-0.11, 0.080, 0.078, 0.0), (-0.20, 0.088, 0.088, 0.0)], CLOTH, 1)
    _tube(m, [(-0.17, 0.056, 0.054, 0.0), (-n, 0.045, 0.045, 0.0), (-n - 0.03, 0.032, 0.032, 0.0)], SKIN)


def _forearm(m: MeshBuilder) -> None:
    n = FOREARM
    _tube(m, [(0.03, 0.034, 0.034, 0.0), (-0.01, 0.050, 0.050, 0.0), (-0.08, 0.058, 0.054, 0.0), (-n + 0.09, 0.045, 0.042, 0.0)], SKIN)
    _tube(m, [(-n + 0.11, 0.054, 0.052, 0.0), (-n, 0.048, 0.050, 0.0)], CLOTH, 1)


def _hand(m: MeshBuilder) -> None:
    """A fist in a glove."""
    _tube(m, [(0.02, 0.044, 0.046, 0.0), (-0.03, 0.062, 0.058, 0.004), (-0.09, 0.068, 0.060, 0.008), (-0.125, 0.050, 0.046, 0.008)], CLOTH, 1, 6)
    m.box((0.040, -0.100, -0.030), (0.085, -0.045, 0.030), WHITE, narrower=0.008)


def _thigh(m: MeshBuilder) -> None:
    n = THIGH
    _tube(m, [(0.05, 0.070, 0.070, 0.0), (0.0, 0.108, 0.098, 0.0), (-0.14, 0.108, 0.096, 0.004), (-0.32, 0.086, 0.080, 0.002), (-n, 0.074, 0.070, 0.0), (-n - 0.05, 0.05, 0.05, 0.0)], CLOTH, 1)


def _shin(m: MeshBuilder) -> None:
    n = SHIN
    _tube(m, [(0.05, 0.05, 0.05, 0.0), (0.0, 0.076, 0.072, 0.0), (-0.13, 0.090, 0.082, -0.012), (-n + 0.09, 0.094, 0.090, -0.006)], CLOTH, 1)
    _tube(m, [(-n + 0.12, 0.044, 0.042, 0.0), (-n, 0.042, 0.040, 0.0)], SKIN)


def _foot(m: MeshBuilder) -> None:
    m.prism([(-0.075, -0.088, -0.036), (0.085, -0.088, -0.048), (0.175, -0.088, -0.030), (0.175, -0.088, 0.034), (0.085, -0.088, 0.046), (-0.075, -0.088, 0.036)],
            [(-0.055, 0.020, -0.034), (0.045, 0.020, -0.036), (0.165, -0.052, -0.024), (0.165, -0.052, 0.026), (0.045, 0.020, 0.036), (-0.055, 0.020, 0.034)], SKIN)


REN = dict(head=_head, chest=_chest, pelvis=_pelvis, upper_arm=_upper_arm, forearm=_forearm, hand=_hand, thigh=_thigh, shin=_shin, foot=_foot)


def _face(m: MeshBuilder, skin, dark, brow, lips, wide: float = 1.0) -> None:
    _tube(m, [(0.07, 0.055, 0.056 * wide, 0.0), (-0.05, 0.065, 0.068 * wide, 0.0)], dark)
    _tube(m, [(0.285, 0.05, 0.045, -0.01), (0.262, 0.094, 0.078, 0.0), (0.215, 0.108, 0.088, 0.0), (0.13, 0.106, 0.084 * wide, 0.008), (0.065, 0.086, 0.064 * wide, 0.018), (0.03, 0.055, 0.042 * wide, 0.030)], skin)
    m.prism([(0.105, 0.105, -0.017), (0.105, 0.105, 0.017), (0.139, 0.112, 0.0)], [(0.104, 0.17, -0.008), (0.104, 0.17, 0.008), (0.111, 0.17, 0.0)], skin)
    for side in (-1, 1):
        m.box((0.098, 0.152, side * 0.038 - 0.017), (0.114, 0.172, side * 0.038 + 0.017), WHITE)
        m.box((0.106, 0.152, side * 0.036 - 0.007), (0.117, 0.172, side * 0.036 + 0.007), BLACK)
        m.box((0.098, 0.179, side * 0.040 - 0.022), (0.118, 0.189, side * 0.040 + 0.022), brow)
        m.box((-0.02, 0.12, side * 0.092 - 0.010), (0.022, 0.175, side * 0.092 + 0.010), dark)
    m.box((0.090, 0.069, -0.026), (0.111, 0.080, 0.026), lips)


# --- Mara: top and shorts, bandages, shin guards, a ponytail ---

BROWN, BROWN_DARK, RED_HAIR = (178, 118, 82), (156, 100, 70), (112, 40, 30)


def _mara_head(m: MeshBuilder) -> None:
    _face(m, BROWN, BROWN_DARK, RED_HAIR, (158, 66, 66), 0.94)
    _tube(m, [(0.305, 0.055, 0.05, -0.014), (0.272, 0.106, 0.090, -0.014), (0.222, 0.116, 0.097, -0.018)], RED_HAIR)
    m.box((-0.125, 0.12, -0.084), (-0.03, 0.24, 0.084), RED_HAIR, narrower=0.012)
    m.cone((-0.11, 0.245, 0), (-0.165, 0.262, 0), 0.032, 0.030, CLOTH, 1)
    _tube(m, [(0.285, 0.030, 0.030, -0.175), (0.22, 0.050, 0.046, -0.215), (0.08, 0.044, 0.040, -0.240), (-0.10, 0.012, 0.012, -0.215)], RED_HAIR, sides=6)


def _mara_chest(m: MeshBuilder) -> None:
    _tube(m, [(0.42, 0.055, 0.078, 0.0), (0.388, 0.088, 0.160, 0.0), (0.28, 0.118, 0.176, 0.004), (0.12, 0.100, 0.138, 0.002), (-0.05, 0.100, 0.140, 0.0)], BROWN)
    _tube(m, [(0.345, 0.112, 0.178, 0.003), (0.27, 0.134, 0.182, 0.010), (0.17, 0.122, 0.160, 0.007), (0.115, 0.107, 0.145, 0.003)], CLOTH, 1)
    _tube(m, [(0.135, 0.114, 0.151, 0.004), (0.105, 0.108, 0.146, 0.003)], WHITE)
    for side in (-1, 1):
        m.prism([(-0.105, 0.33, side * 0.110 - 0.022), (0.110, 0.33, side * 0.110 - 0.022), (0.110, 0.33, side * 0.110 + 0.022), (-0.105, 0.33, side * 0.110 + 0.022)],
                [(-0.060, 0.408, side * 0.100 - 0.018), (0.060, 0.408, side * 0.100 - 0.018), (0.060, 0.408, side * 0.100 + 0.018), (-0.060, 0.408, side * 0.100 + 0.018)], CLOTH, 1)


def _mara_pelvis(m: MeshBuilder) -> None:
    _tube(m, [(0.13, 0.100, 0.138, 0.0), (0.05, 0.110, 0.150, 0.0)], BROWN)
    _tube(m, [(0.075, 0.120, 0.160, 0.0), (0.0, 0.128, 0.172, 0.0), (-0.08, 0.126, 0.176, 0.0), (-0.13, 0.09, 0.13, 0.0)], CLOTH, 1)
    _tube(m, [(0.088, 0.124, 0.164, 0.0), (0.050, 0.128, 0.168, 0.0)], WHITE)


def _mara_upper_arm(m: MeshBuilder) -> None:
    n = UPPER_ARM
    _tube(m, [(0.05, 0.040, 0.040, 0.0), (0.0, 0.066, 0.062, 0.0), (-0.12, 0.056, 0.052, 0.0), (-n, 0.042, 0.042, 0.0), (-n - 0.03, 0.030, 0.030, 0.0)], BROWN)


def _mara_forearm(m: MeshBuilder) -> None:
    n = FOREARM
    _tube(m, [(0.03, 0.032, 0.032, 0.0), (-0.01, 0.046, 0.046, 0.0), (-0.08, 0.052, 0.048, 0.0), (-n + 0.09, 0.041, 0.038, 0.0)], BROWN)
    _tube(m, [(-n + 0.13, 0.048, 0.046, 0.0), (-n, 0.046, 0.046, 0.0)], WHITE)


def _mara_thigh(m: MeshBuilder) -> None:
    n = THIGH
    _tube(m, [(0.05, 0.070, 0.070, 0.0), (0.0, 0.110, 0.100, 0.0), (-0.12, 0.112, 0.102, 0.003), (-0.20, 0.108, 0.100, 0.003)], CLOTH, 1)
    _tube(m, [(-0.185, 0.111, 0.103, 0.003), (-0.205, 0.110, 0.102, 0.003)], WHITE)
    _tube(m, [(-0.17, 0.092, 0.084, 0.003), (-0.32, 0.076, 0.070, 0.002), (-n, 0.060, 0.058, 0.0), (-n - 0.05, 0.045, 0.045, 0.0)], BROWN)


def _mara_shin(m: MeshBuilder) -> None:
    n = SHIN
    _tube(m, [(0.05, 0.045, 0.045, 0.0), (0.0, 0.062, 0.060, 0.0), (-0.12, 0.068, 0.062, -0.012), (-n + 0.08, 0.043, 0.041, -0.002), (-n, 0.041, 0.039, 0.0)], BROWN)
    _tube(m, [(-0.05, 0.062, 0.058, 0.012), (-0.13, 0.066, 0.060, 0.010), (-n + 0.08, 0.050, 0.046, 0.010)], CLOTH, 1)
    _tube(m, [(-n + 0.07, 0.048, 0.046, 0.0), (-n, 0.048, 0.046, 0.0)], WHITE)


def _bare_foot(m: MeshBuilder, color) -> None:
    m.prism([(-0.075, -0.088, -0.034), (0.085, -0.088, -0.046), (0.170, -0.088, -0.028), (0.170, -0.088, 0.032), (0.085, -0.088, 0.044), (-0.075, -0.088, 0.034)],
            [(-0.055, 0.020, -0.033), (0.045, 0.020, -0.035), (0.160, -0.054, -0.023), (0.160, -0.054, 0.025), (0.045, 0.020, 0.035), (-0.055, 0.020, 0.033)], color)


MARA = dict(head=_mara_head, chest=_mara_chest, pelvis=_mara_pelvis, upper_arm=_mara_upper_arm, forearm=_mara_forearm, hand=_hand, thigh=_mara_thigh, shin=_mara_shin,
            foot=lambda m: _bare_foot(m, BROWN))

# --- Bruno: a wrestler with a bald head, a beard and boots ---

PALE, PALE_DARK, BEARD, GOLD = (236, 186, 154), (216, 160, 128), (92, 56, 34), (240, 200, 84)


def _bruno_head(m: MeshBuilder) -> None:
    _tube(m, [(0.09, 0.075, 0.080, -0.004), (-0.06, 0.092, 0.112, -0.006)], PALE_DARK)
    _face(m, PALE, PALE_DARK, BEARD, (170, 92, 80), 1.12)
    _tube(m, [(0.108, 0.094, 0.099, 0.010), (0.060, 0.104, 0.086, 0.020), (0.012, 0.072, 0.056, 0.034), (-0.035, 0.022, 0.020, 0.050)], BEARD)
    for side in (-1, 1):
        m.prism([(0.108, 0.070, side * 0.052 - 0.012), (0.122, 0.070, side * 0.052 - 0.012), (0.122, 0.070, side * 0.052 + 0.012), (0.108, 0.070, side * 0.052 + 0.012)],
                [(0.106, 0.108, side * 0.018 - 0.016), (0.128, 0.104, side * 0.018 - 0.016), (0.128, 0.104, side * 0.018 + 0.016), (0.106, 0.108, side * 0.018 + 0.016)], BEARD)
        m.box((-0.03, 0.115, side * 0.100 - 0.012), (0.024, 0.18, side * 0.100 + 0.012), PALE_DARK)


def _bruno_chest(m: MeshBuilder) -> None:
    _tube(m, [(0.45, 0.085, 0.115, -0.010), (0.40, 0.130, 0.235, -0.004), (0.29, 0.180, 0.262, 0.014), (0.12, 0.168, 0.222, 0.022), (-0.05, 0.160, 0.205, 0.016)], PALE)
    _tube(m, [(0.215, 0.186, 0.254, 0.022), (0.12, 0.180, 0.232, 0.026), (-0.05, 0.172, 0.215, 0.018)], CLOTH, 1)
    for side in (-1, 1):
        z, w = side * 0.120, 0.030
        for x0, x1, x2 in ((0.150, 0.205, 0.180), (-0.135, -0.160, -0.150)):      # the straps
            m.prism([(x2, 0.19, z - w), (x2 + 0.022 * (1 if x0 > 0 else -1), 0.19, z - w), (x2 + 0.022 * (1 if x0 > 0 else -1), 0.19, z + w), (x2, 0.19, z + w)],
                    [(x0 * 0.80, 0.405, z * 0.86 - w), (x0 * 0.98, 0.405, z * 0.86 - w), (x0 * 0.98, 0.405, z * 0.86 + w), (x0 * 0.80, 0.405, z * 0.86 + w)], CLOTH, 1)
        m.box((-0.13, 0.392, z * 0.86 - w), (0.145, 0.430, z * 0.86 + w), CLOTH, 1, narrower=0.012)


def _bruno_pelvis(m: MeshBuilder) -> None:
    _tube(m, [(0.13, 0.166, 0.208, 0.012), (0.02, 0.162, 0.208, 0.006), (-0.08, 0.152, 0.206, 0.0), (-0.14, 0.10, 0.15, 0.0)], CLOTH, 1)
    _tube(m, [(0.105, 0.178, 0.220, 0.012), (0.030, 0.174, 0.220, 0.008)], BLACK)
    m.prism([(0.176, 0.010, -0.062), (0.176, 0.010, 0.062), (0.200, 0.010, 0.050), (0.200, 0.010, -0.050)], [(0.180, 0.125, -0.062), (0.180, 0.125, 0.062), (0.206, 0.125, 0.050), (0.206, 0.125, -0.050)], GOLD)


def _bruno_upper_arm(m: MeshBuilder) -> None:
    n = UPPER_ARM
    _tube(m, [(0.075, 0.055, 0.055, 0.0), (0.01, 0.108, 0.104, 0.0), (-0.10, 0.092, 0.088, 0.0), (-0.18, 0.090, 0.084, 0.006), (-n, 0.060, 0.060, 0.0), (-n - 0.03, 0.042, 0.042, 0.0)], PALE)


def _bruno_forearm(m: MeshBuilder) -> None:
    n = FOREARM
    _tube(m, [(0.03, 0.045, 0.045, 0.0), (-0.02, 0.070, 0.068, 0.0), (-0.09, 0.076, 0.070, 0.0), (-n + 0.06, 0.054, 0.050, 0.0)], PALE)
    _tube(m, [(-n + 0.10, 0.066, 0.062, 0.0), (-n, 0.062, 0.060, 0.0)], CLOTH, 1)


def _bruno_hand(m: MeshBuilder) -> None:
    _tube(m, [(0.02, 0.048, 0.050, 0.0), (-0.04, 0.072, 0.056, 0.006), (-0.10, 0.076, 0.052, 0.012), (-0.140, 0.054, 0.040, 0.020)], PALE, sides=6)
    m.box((0.030, -0.085, -0.034), (0.092, -0.035, 0.022), PALE_DARK, narrower=0.010)


def _bruno_thigh(m: MeshBuilder) -> None:
    n = THIGH
    _tube(m, [(0.05, 0.085, 0.085, 0.0), (0.0, 0.140, 0.126, 0.0), (-0.12, 0.140, 0.126, 0.004), (-0.22, 0.126, 0.114, 0.003)], CLOTH, 1)
    _tube(m, [(-0.20, 0.118, 0.106, 0.003), (-0.33, 0.098, 0.092, 0.002), (-n, 0.080, 0.078, 0.0)], PALE)
    _tube(m, [(-n + 0.10, 0.098, 0.090, 0.006), (-n + 0.02, 0.106, 0.096, 0.012), (-n - 0.05, 0.080, 0.076, 0.004)], BLACK)


def _bruno_shin(m: MeshBuilder) -> None:
    n = SHIN
    _tube(m, [(0.04, 0.06, 0.06, 0.0), (-0.02, 0.080, 0.076, 0.0), (-0.12, 0.092, 0.084, -0.010)], PALE)
    _tube(m, [(-0.10, 0.100, 0.092, -0.008), (-0.18, 0.096, 0.088, -0.008), (-n + 0.05, 0.068, 0.064, 0.0), (-n, 0.066, 0.062, 0.0)], BLACK)
    _tube(m, [(-0.095, 0.104, 0.096, -0.008), (-0.130, 0.105, 0.096, -0.008)], CLOTH, 1)


def _bruno_foot(m: MeshBuilder) -> None:
    m.prism([(-0.095, -0.088, -0.048), (0.090, -0.088, -0.062), (0.195, -0.088, -0.040), (0.195, -0.088, 0.044), (0.090, -0.088, 0.060), (-0.095, -0.088, 0.048)],
            [(-0.075, 0.035, -0.052), (0.060, 0.035, -0.052), (0.180, -0.034, -0.034), (0.180, -0.034, 0.038), (0.060, 0.035, 0.052), (-0.075, 0.035, 0.052)], BLACK)


BRUNO = dict(head=_bruno_head, chest=_bruno_chest, pelvis=_bruno_pelvis, upper_arm=_bruno_upper_arm, forearm=_bruno_forearm, hand=_bruno_hand, thigh=_bruno_thigh, shin=_bruno_shin, foot=_bruno_foot)

# --- Vera: short fair hair, vest, long shorts, boots and big gloves ---

FAIR, FAIR_DARK, BLOND = (240, 200, 172), (220, 174, 146), (226, 190, 104)


def _vera_head(m: MeshBuilder) -> None:
    _face(m, FAIR, FAIR_DARK, (176, 136, 70), (184, 86, 84), 1.0)
    _tube(m, [(0.312, 0.055, 0.05, -0.010), (0.280, 0.108, 0.092, -0.010), (0.225, 0.122, 0.104, -0.014)], BLOND)
    m.box((-0.134, 0.060, -0.100), (-0.028, 0.245, 0.100), BLOND, narrower=0.010)          # cut off at the neck
    m.prism([(0.090, 0.212, -0.085), (0.090, 0.212, 0.060), (0.122, 0.205, 0.040), (0.122, 0.205, -0.075)], [(0.060, 0.290, -0.070), (0.060, 0.290, 0.060), (0.100, 0.262, 0.045), (0.100, 0.262, -0.060)], BLOND)
    m.box((0.104, 0.118, -0.082), (0.112, 0.132, -0.040), (246, 236, 220))      # a plaster on the cheek


def _vera_chest(m: MeshBuilder) -> None:
    _tube(m, [(0.42, 0.058, 0.082, 0.0), (0.390, 0.094, 0.172, 0.0), (0.29, 0.124, 0.188, 0.004)], FAIR)
    _tube(m, [(0.345, 0.118, 0.172, 0.004), (0.27, 0.142, 0.192, 0.010), (0.12, 0.116, 0.156, 0.006), (-0.05, 0.112, 0.152, 0.0)], BLACK)
    for side in (-1, 1):
        m.prism([(-0.110, 0.33, side * 0.105 - 0.030), (0.118, 0.33, side * 0.105 - 0.030), (0.118, 0.33, side * 0.105 + 0.030), (-0.110, 0.33, side * 0.105 + 0.030)],
                [(-0.062, 0.414, side * 0.098 - 0.024), (0.062, 0.414, side * 0.098 - 0.024), (0.062, 0.414, side * 0.098 + 0.024), (-0.062, 0.414, side * 0.098 + 0.024)], BLACK)


def _vera_pelvis(m: MeshBuilder) -> None:
    _tube(m, [(0.13, 0.116, 0.156, 0.0), (0.03, 0.132, 0.176, 0.0), (-0.08, 0.134, 0.186, 0.0), (-0.14, 0.09, 0.13, 0.0)], CLOTH, 1)
    _tube(m, [(0.135, 0.122, 0.163, 0.0), (0.060, 0.132, 0.173, 0.0)], WHITE)


def _vera_upper_arm(m: MeshBuilder) -> None:
    n = UPPER_ARM
    _tube(m, [(0.058, 0.044, 0.044, 0.0), (0.0, 0.078, 0.074, 0.0), (-0.12, 0.068, 0.064, 0.004), (-n, 0.048, 0.048, 0.0), (-n - 0.03, 0.034, 0.034, 0.0)], FAIR)


def _vera_forearm(m: MeshBuilder) -> None:
    n = FOREARM
    _tube(m, [(0.03, 0.035, 0.035, 0.0), (-0.01, 0.052, 0.052, 0.0), (-0.08, 0.058, 0.054, 0.0), (-n + 0.09, 0.046, 0.043, 0.0)], FAIR)
    _tube(m, [(-n + 0.13, 0.060, 0.058, 0.0), (-n, 0.056, 0.056, 0.0)], WHITE)


def _vera_hand(m: MeshBuilder) -> None:
    _tube(m, [(0.025, 0.056, 0.058, 0.0), (-0.03, 0.090, 0.082, 0.008), (-0.10, 0.098, 0.086, 0.014), (-0.155, 0.070, 0.062, 0.014)], CLOTH, 1)
    m.box((0.046, -0.105, -0.092), (0.100, -0.020, -0.040), CLOTH, 1, narrower=0.012)


def _vera_thigh(m: MeshBuilder) -> None:
    n = THIGH
    _tube(m, [(0.05, 0.075, 0.075, 0.0), (0.0, 0.122, 0.112, 0.0), (-0.14, 0.126, 0.116, 0.003), (-0.31, 0.122, 0.114, 0.003)], CLOTH, 1)
    _tube(m, [(-0.285, 0.1245, 0.1165, 0.003), (-0.313, 0.124, 0.116, 0.003)], WHITE)
    _tube(m, [(-0.27, 0.082, 0.076, 0.002), (-n, 0.064, 0.061, 0.0), (-n - 0.05, 0.047, 0.047, 0.0)], FAIR)


def _vera_shin(m: MeshBuilder) -> None:
    n = SHIN
    _tube(m, [(0.05, 0.047, 0.047, 0.0), (0.0, 0.066, 0.063, 0.0), (-0.12, 0.074, 0.067, -0.012), (-0.22, 0.060, 0.056, -0.008)], FAIR)
    _tube(m, [(-0.185, 0.070, 0.066, -0.008), (-n + 0.06, 0.055, 0.053, 0.0), (-n, 0.055, 0.052, 0.0)], BLACK)
    _tube(m, [(-0.180, 0.073, 0.069, -0.008), (-0.205, 0.072, 0.067, -0.008)], CLOTH, 1)


def _shoe(m: MeshBuilder, color, sole) -> None:
    m.prism([(-0.085, -0.088, -0.042), (0.088, -0.088, -0.054), (0.182, -0.088, -0.034), (0.182, -0.088, 0.038), (0.088, -0.088, 0.052), (-0.085, -0.088, 0.042)],
            [(-0.085, -0.066, -0.042), (0.088, -0.066, -0.054), (0.182, -0.066, -0.034), (0.182, -0.066, 0.038), (0.088, -0.066, 0.052), (-0.085, -0.066, 0.042)], sole)
    m.prism([(-0.082, -0.066, -0.040), (0.086, -0.066, -0.052), (0.178, -0.066, -0.032), (0.178, -0.066, 0.036), (0.086, -0.066, 0.050), (-0.082, -0.066, 0.040)],
            [(-0.066, 0.030, -0.044), (0.052, 0.030, -0.044), (0.168, -0.044, -0.028), (0.168, -0.044, 0.030), (0.052, 0.030, 0.044), (-0.066, 0.030, 0.044)], color)


VERA = dict(head=_vera_head, chest=_vera_chest, pelvis=_vera_pelvis, upper_arm=_vera_upper_arm, forearm=_vera_forearm, hand=_vera_hand, thigh=_vera_thigh, shin=_vera_shin,
            foot=lambda m: _shoe(m, BLACK, WHITE))

# --- Nilo: bare chest, wide trousers with a rope for a belt, locks tied back ---

DARK, DARKER, LOCKS, ROPE, ROPE_END = (126, 82, 58), (104, 66, 46), (34, 26, 26), (70, 160, 84), (244, 206, 70)


def _nilo_head(m: MeshBuilder) -> None:
    _face(m, DARK, DARKER, LOCKS, (132, 70, 62), 1.0)
    _tube(m, [(0.312, 0.060, 0.055, -0.014), (0.280, 0.112, 0.096, -0.012), (0.226, 0.120, 0.101, -0.018)], LOCKS)
    _tube(m, [(0.246, 0.122, 0.103, -0.010), (0.222, 0.122, 0.103, -0.010)], ROPE)
    _tube(m, [(0.062, 0.080, 0.050, 0.030), (0.030, 0.058, 0.040, 0.034), (0.012, 0.030, 0.026, 0.042)], LOCKS)      # a short beard
    for i in range(7):
        z = (i - 3) * 0.031
        long = 0.17 + 0.03 * ((i * 3) % 4)
        m.cone((-0.105 + abs(z) * 0.35, 0.225, z), (-0.165 + abs(z) * 0.3, 0.225 - long, z * 1.25), 0.021, 0.013, LOCKS, sides=5)


def _nilo_chest(m: MeshBuilder) -> None:
    _tube(m, [(0.43, 0.062, 0.088, 0.0), (0.392, 0.108, 0.196, 0.0), (0.29, 0.146, 0.212, 0.010), (0.13, 0.112, 0.160, 0.006), (-0.05, 0.106, 0.146, 0.0)], DARK)
    for side in (-1, 1):        # breast and belly, just enough to catch the light
        m.prism([(0.128, 0.235, side * 0.020), (0.120, 0.235, side * 0.130), (0.112, 0.335, side * 0.140), (0.112, 0.350, side * 0.020)],
                [(0.166, 0.250, side * 0.028), (0.152, 0.250, side * 0.112), (0.140, 0.320, side * 0.115), (0.146, 0.330, side * 0.028)], DARK)
        for y in (0.045, 0.115):
            m.prism([(0.104, y, side * 0.008), (0.098, y, side * 0.060), (0.100, y + 0.056, side * 0.062), (0.108, y + 0.056, side * 0.008)],
                    [(0.126, y + 0.008, side * 0.014), (0.118, y + 0.008, side * 0.050), (0.121, y + 0.048, side * 0.052), (0.130, y + 0.048, side * 0.014)], DARK)
    m.cone((0.118, 0.372, -0.050), (0.176, 0.280, 0), 0.006, 0.006, ROPE_END, sides=4)
    m.cone((0.118, 0.372, 0.050), (0.176, 0.280, 0), 0.006, 0.006, ROPE_END, sides=4)


def _nilo_pelvis(m: MeshBuilder) -> None:
    _tube(m, [(0.13, 0.108, 0.148, 0.0), (0.07, 0.112, 0.156, 0.0)], DARK)
    _tube(m, [(0.085, 0.120, 0.164, 0.0), (0.0, 0.130, 0.180, 0.0), (-0.08, 0.132, 0.188, 0.0), (-0.14, 0.09, 0.13, 0.0)], CLOTH, 1)
    _tube(m, [(0.100, 0.127, 0.170, 0.0), (0.060, 0.131, 0.175, 0.0)], ROPE)
    for x, z, low in ((0.150, 0.070, -0.20), (0.142, 0.100, -0.14)):
        m.cone((0.128, 0.075, z), (x, low, z + 0.01), 0.013, 0.011, ROPE, sides=5)
        m.cone((x, low, z + 0.01), (x + 0.004, low - 0.05, z + 0.012), 0.016, 0.020, ROPE_END, sides=5)


def _nilo_upper_arm(m: MeshBuilder) -> None:
    n = UPPER_ARM
    _tube(m, [(0.062, 0.046, 0.046, 0.0), (0.0, 0.088, 0.082, 0.0), (-0.11, 0.076, 0.070, 0.004), (-n, 0.050, 0.050, 0.0), (-n - 0.03, 0.036, 0.036, 0.0)], DARK)


def _nilo_forearm(m: MeshBuilder) -> None:
    n = FOREARM
    _tube(m, [(0.03, 0.036, 0.036, 0.0), (-0.01, 0.054, 0.054, 0.0), (-0.08, 0.060, 0.055, 0.0), (-n, 0.038, 0.037, 0.0)], DARK)
    _tube(m, [(-n + 0.07, 0.046, 0.044, 0.0), (-n + 0.03, 0.044, 0.043, 0.0)], ROPE)


def _open_hand(m: MeshBuilder, skin, dark) -> None:
    """Flat, the thumb apart."""
    _tube(m, [(0.02, 0.036, 0.034, 0.0), (-0.03, 0.050, 0.024, 0.002), (-0.09, 0.050, 0.021, 0.002), (-0.165, 0.032, 0.013, 0.004)], skin, sides=6)
    m.cone((0.036, -0.030, 0), (0.078, -0.085, 0), 0.015, 0.011, dark, sides=5)


def _nilo_thigh(m: MeshBuilder) -> None:
    n = THIGH
    _tube(m, [(0.05, 0.075, 0.075, 0.0), (0.0, 0.118, 0.108, 0.0), (-0.16, 0.120, 0.110, 0.003), (-n + 0.04, 0.104, 0.098, 0.0), (-n - 0.06, 0.084, 0.082, 0.0)], CLOTH, 1)


def _nilo_shin(m: MeshBuilder) -> None:
    n = SHIN
    _tube(m, [(0.05, 0.060, 0.060, 0.0), (0.0, 0.092, 0.088, 0.0), (-0.16, 0.102, 0.096, -0.010), (-n + 0.13, 0.112, 0.106, -0.006)], CLOTH, 1)
    _tube(m, [(-n + 0.17, 0.050, 0.047, -0.002), (-n, 0.042, 0.040, 0.0)], DARK)


NILO = dict(head=_nilo_head, chest=_nilo_chest, pelvis=_nilo_pelvis, upper_arm=_nilo_upper_arm, forearm=_nilo_forearm, hand=lambda m: _open_hand(m, DARK, DARKER), thigh=_nilo_thigh, shin=_nilo_shin,
            foot=lambda m: _bare_foot(m, DARK))

# --- Madam Wen: a tunic with gold seams, grey hair in a knot with a pin ---

IVORY, IVORY_DARK, GREY, TROUSERS = (234, 194, 158), (212, 168, 134), (196, 198, 206), (46, 44, 58)


def _wen_head(m: MeshBuilder) -> None:
    _face(m, IVORY, IVORY_DARK, (150, 150, 158), (170, 84, 80), 0.96)
    _tube(m, [(0.308, 0.055, 0.05, -0.012), (0.276, 0.108, 0.092, -0.012), (0.222, 0.120, 0.100, -0.020)], GREY)
    m.box((-0.130, 0.10, -0.088), (-0.030, 0.24, 0.088), GREY, narrower=0.014)
    m.blob((-0.085, 0.330, 0), 0.062, GREY, squash=0.85)
    m.cone((-0.100, 0.322, -0.115), (-0.070, 0.350, 0.115), 0.007, 0.007, GOLD, sides=5)
    m.blob((-0.069, 0.351, 0.118), 0.015, (206, 52, 60), detail=0)
    for side in (-1, 1):       # lines beside the eyes, rings in the ears
        m.box((0.082, 0.140, side * 0.068 - 0.004), (0.100, 0.144, side * 0.068 + 0.004), IVORY_DARK)
        m.blob((0.0, 0.108, side * 0.098), 0.011, GOLD, detail=0)


def _wen_chest(m: MeshBuilder) -> None:
    _tube(m, [(0.462, 0.062, 0.070, 0.0), (0.42, 0.064, 0.086, 0.0), (0.385, 0.100, 0.178, 0.0), (0.27, 0.136, 0.190, 0.007), (0.12, 0.116, 0.160, 0.004), (-0.05, 0.114, 0.154, 0.0)], CLOTH, 1)
    _tube(m, [(0.468, 0.066, 0.074, 0.0), (0.450, 0.067, 0.076, 0.0)], GOLD)
    seam = [(0.075, 0.425, 0.0), (0.118, 0.365, 0.045), (0.152, 0.270, 0.090), (0.132, 0.120, 0.100), (0.124, -0.03, 0.098)]
    for a, b in zip(seam, seam[1:]):
        m.cone(a, b, 0.008, 0.008, GOLD, sides=4)
    for x, y, z in ((0.128, 0.345, 0.055), (0.150, 0.255, 0.092), (0.136, 0.140, 0.099)):
        m.box((x - 0.006, y - 0.008, z - 0.030), (x + 0.010, y + 0.008, z + 0.012), GOLD)


def _wen_pelvis(m: MeshBuilder) -> None:
    _tube(m, [(0.13, 0.116, 0.158, 0.0), (0.02, 0.126, 0.172, 0.0), (-0.07, 0.130, 0.182, 0.0), (-0.13, 0.09, 0.13, 0.0)], CLOTH, 1)
    _tube(m, [(0.110, 0.123, 0.166, 0.0), (0.062, 0.128, 0.171, 0.0)], BLACK)
    for x, sign in ((0.130, 1), (-0.130, -1)):       # the tunic, open at the sides
        m.prism([(x * 1.30, -0.36, -0.150), (x * 1.30, -0.36, 0.150), (x * 1.20, -0.36, 0.150), (x * 1.20, -0.36, -0.150)], [(x, 0.06, -0.150), (x, 0.06, 0.150), (x * 0.9, 0.06, 0.150), (x * 0.9, 0.06, -0.150)], CLOTH, 1)
        m.prism([(x * 1.32, -0.375, -0.153), (x * 1.32, -0.375, 0.153), (x * 1.18, -0.375, 0.153), (x * 1.18, -0.375, -0.153)], [(x * 1.31, -0.345, -0.153), (x * 1.31, -0.345, 0.153), (x * 1.17, -0.345, 0.153), (x * 1.17, -0.345, -0.153)], GOLD)


def _wen_upper_arm(m: MeshBuilder) -> None:
    n = UPPER_ARM
    _tube(m, [(0.055, 0.046, 0.046, 0.0), (0.0, 0.076, 0.072, 0.0), (-0.14, 0.074, 0.070, 0.0), (-n - 0.03, 0.074, 0.070, 0.0)], CLOTH, 1)


def _wen_forearm(m: MeshBuilder) -> None:
    n = FOREARM
    _tube(m, [(0.04, 0.060, 0.058, 0.0), (-0.05, 0.080, 0.074, 0.0), (-n + 0.09, 0.094, 0.086, 0.0)], CLOTH, 1)
    _tube(m, [(-n + 0.112, 0.097, 0.089, 0.0), (-n + 0.082, 0.097, 0.089, 0.0)], GOLD)
    _tube(m, [(-n + 0.12, 0.040, 0.038, 0.0), (-n, 0.034, 0.033, 0.0)], IVORY)


def _wen_thigh(m: MeshBuilder) -> None:
    n = THIGH
    _tube(m, [(0.05, 0.070, 0.070, 0.0), (0.0, 0.110, 0.100, 0.0), (-0.16, 0.108, 0.098, 0.003), (-n, 0.084, 0.080, 0.0), (-n - 0.05, 0.060, 0.060, 0.0)], TROUSERS)


def _wen_shin(m: MeshBuilder) -> None:
    n = SHIN
    _tube(m, [(0.05, 0.055, 0.055, 0.0), (0.0, 0.080, 0.076, 0.0), (-0.15, 0.084, 0.078, -0.008), (-n + 0.13, 0.076, 0.072, -0.004)], TROUSERS)
    _tube(m, [(-n + 0.16, 0.056, 0.053, 0.0), (-n, 0.044, 0.042, 0.0)], WHITE)


WEN = dict(head=_wen_head, chest=_wen_chest, pelvis=_wen_pelvis, upper_arm=_wen_upper_arm, forearm=_wen_forearm, hand=lambda m: _open_hand(m, IVORY, IVORY_DARK), thigh=_wen_thigh, shin=_wen_shin,
           foot=lambda m: _shoe(m, BLACK, WHITE))
SHAPES = {"ren": REN, "mara": MARA, "bruno": BRUNO, "vera": VERA, "nilo": NILO, "wen": WEN}
Color = tuple[int, int, int]


def colors_of(styles: tuple[Style, Style]) -> tuple[Color, Color]:
    """The second player changes clothes if both are the same."""
    return styles[0].colors[0], styles[1].colors[styles[0] is styles[1]]


class Figures:
    """Draws all fighters together."""

    def __init__(self, stage: Stage, styles: Iterable[Style]) -> None:
        self._meshes: dict[tuple[str, str], Mesh] = {}
        for key in {style.key for style in styles}:
            for part, build in SHAPES[key].items():
                builder = MeshBuilder()
                build(builder)
                self._meshes[key, part] = Mesh(stage, builder)

    def place(self, figures: list[tuple[Body, Style, Color]]) -> None:
        data = {name: array("f") for name in self._meshes}
        for body, style, color in figures:
            for bone in body.bones:
                data[style.key, bone.part].extend(placed(bone.place, bone.forward * body.size, bone.up * body.size, bone.right * body.size, color))
        for name, mesh in self._meshes.items():
            mesh.place(data[name])

    def draw(self) -> None:
        for mesh in self._meshes.values():
            mesh.draw()

    def draw_shadow(self) -> None:
        for mesh in self._meshes.values():
            mesh.draw_shadow()
