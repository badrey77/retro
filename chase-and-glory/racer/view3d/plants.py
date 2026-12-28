"""Plants, rocks and houses, one unit in radius. White parts take the colour of the instance."""
from __future__ import annotations

import math

from ..track.theme import PlantKind
from .mesh import MeshBuilder

LEAF, DARK, TRUNK = (255, 255, 255), (208, 212, 208), (104, 76, 54)


def plant_mesh(kind: PlantKind) -> MeshBuilder:
    mesh = MeshBuilder()
    _PAINTERS[kind](mesh)
    return mesh


def _leafy(m: MeshBuilder) -> None:
    m.cone((0, -0.1, 0), (0, 1.1, 0), 0.13, 0.09, TRUNK, sides=5)
    m.blob((0.05, 1.45, 0), 0.72, LEAF, 1)
    m.blob((-0.42, 1.15, 0.28), 0.50, DARK, 1)
    m.blob((0.40, 1.12, -0.32), 0.52, DARK, 1)
    m.blob((0.0, 2.02, 0.05), 0.46, LEAF, 1)


def _pine(m: MeshBuilder) -> None:
    m.cone((0, -0.1, 0), (0, 0.6, 0), 0.12, 0.10, TRUNK, sides=5)
    for foot, radius, color in ((0.45, 0.85, DARK), (1.05, 0.66, LEAF), (1.65, 0.46, LEAF)):
        m.cone((0, foot, 0), (0, foot + 1.15, 0), radius, 0, color, 1, sides=8)


def _palm(m: MeshBuilder) -> None:
    spots = [(0.30 * (i / 5) ** 2, 2.7 * i / 5, 0) for i in range(6)]
    for i, (a, b) in enumerate(zip(spots, spots[1:])):
        m.cone((a[0], a[1] - 0.05, 0), b, 0.13 - i * 0.012, 0.10 - i * 0.012, TRUNK if i % 2 else (124, 92, 64), sides=6)
    x, y = 0.30, 2.7
    for i in range(8):
        angle = i * math.tau / 8 + 0.2
        c, s = math.cos(angle), math.sin(angle)
        across = (-s * 0.17, c * 0.17)
        ribs = [(0.0, 0.0, 0.3), (0.45, 0.22, 1.0), (0.9, 0.02, 0.8), (1.25, -0.42, 0.05)]    # reach, height, width
        color = LEAF if i % 2 else DARK
        for (r0, h0, w0), (r1, h1, w1) in zip(ribs, ribs[1:]):
            for side in (-1, 1):
                m.face([(x + c * r0, y + h0, s * r0), (x + c * r1, y + h1, s * r1),
                        (x + c * r1 + across[0] * w1 * side, y + h1 - 0.10, s * r1 + across[1] * w1 * side),
                        (x + c * r0 + across[0] * w0 * side, y + h0 - 0.10, s * r0 + across[1] * w0 * side)], color, 1)
    m.blob((x + 0.1, y - 0.08, 0.08), 0.10, (120, 84, 50), detail=0)


def _cactus(m: MeshBuilder) -> None:
    def limb(a, b, radius) -> None:
        m.cone(a, b, radius, radius * 0.9, LEAF, 1, sides=7)
        m.blob(b, radius * 0.92, LEAF, 1)

    limb((0, -0.1, 0), (0, 1.7, 0), 0.24)
    limb((0, 0.70, 0), (0, 0.75, 0.62), 0.15)
    limb((0, 0.75, 0.62), (0, 1.35, 0.62), 0.15)
    limb((0, 0.95, 0), (0, 1.0, -0.56), 0.14)
    limb((0, 1.0, -0.56), (0, 1.45, -0.56), 0.14)


def _rock(m: MeshBuilder) -> None:
    m.blob((0, 0.15, 0), 0.86, (214, 212, 208), 1, squash=0.72)
    m.blob((0.45, 0.05, 0.40), 0.46, (190, 188, 186), 1, detail=0, squash=0.8)
    m.blob((-0.40, 0.0, -0.42), 0.40, (230, 228, 224), 1, detail=0)


def _building(m: MeshBuilder) -> None:
    height, half = 4.2, 0.68
    m.box((-half, -0.4, -half), (half, height, half), (255, 255, 255), 1)
    m.box((-half - 0.04, height, -half - 0.04), (half + 0.04, height + 0.10, half + 0.04), (150, 150, 158), 1)
    m.box((-0.3, height, -0.2), (0.2, height + 0.4, 0.3), (180, 180, 186), 1)
    out = half + 0.012
    for row in range(9):
        for column in range(4):
            y, at = 0.35 + row * 0.42, -0.50 + column * 0.28
            for face in range(4):
                is_lit = (row * 3 + column * 5 + face * 7) % 5 < 2
                color = ((255, 214, 110), (120, 224, 232), (250, 140, 180))[(row + face * 2 + column) % 7 % 3] if is_lit else (44, 50, 68)
                corners = [(at, y), (at + 0.17, y), (at + 0.17, y + 0.24), (at, y + 0.24)]
                shape = [{0: (out, h, a), 1: (-out, h, a), 2: (a, h, out), 3: (a, h, -out)}[face] for a, h in corners]
                m.face(shape, color, glow=0.95 if is_lit else 0.0, inside=(0, y, 0))


def _bare(m: MeshBuilder) -> None:
    limbs = (((0, -0.1, 0), (0.05, 1.0, 0), .13, .09), ((0.05, 1.0, 0), (-.5, 1.9, .2), .08, .02), ((0.05, 1.0, 0), (.5, 2.0, -.2), .08, .02),
             ((-.2, 1.4, .1), (-.75, 1.5, -.2), .04, .01), ((.25, 1.45, -.1), (.8, 1.7, .25), .04, .01), ((.05, 1.0, 0), (.1, 2.2, .3), .06, .01),
             ((.02, .7, 0), (.2, 1.2, -.6), .05, .01))
    for a, b, thick, thin in limbs:
        m.cone(a, b, thick, thin, LEAF, 1, sides=5)


_PAINTERS = {PlantKind.LEAFY: _leafy, PlantKind.PINE: _pine, PlantKind.PALM: _palm, PlantKind.CACTUS: _cactus,
             PlantKind.ROCK: _rock, PlantKind.BUILDING: _building, PlantKind.BARE: _bare}
