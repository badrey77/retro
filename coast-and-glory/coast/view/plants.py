"""Plants, rocks and houses, one unit in radius. White parts take the colour of the instance."""
from __future__ import annotations

import math
from functools import lru_cache

from ..road import PlantKind
from .mesh import MeshBuilder

LEAF, DARK, TRUNK = (255, 255, 255), (208, 212, 208), (104, 76, 54)
LIT = -1.0    # glow of a window that is lit at night


@lru_cache(maxsize=None)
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


def _house(m: MeshBuilder) -> None:
    """A white cube with a tiled roof, a door and windows."""
    m.box((-0.75, -0.6, -0.6), (0.75, 0.95, 0.6), (255, 255, 255), 1)
    roof = (206, 96, 64)
    m.prism([(-0.88, 0.95, -0.72), (0.88, 0.95, -0.72), (0.88, 0.95, 0.72), (-0.88, 0.95, 0.72)],
            [(-0.5, 1.45, -0.04), (0.5, 1.45, -0.04), (0.5, 1.45, 0.04), (-0.5, 1.45, 0.04)], roof)
    m.box((0.35, 1.0, 0.15), (0.55, 1.62, 0.35), (240, 236, 226), 1)
    glass, door = (70, 116, 150), (60, 104, 140)
    for x in (-0.48, 0.0, 0.48):
        for z in (-0.61, 0.61):
            low = 0.0 if x == 0 else 0.35
            m.face([(x - 0.13, low, z), (x + 0.13, low, z), (x + 0.13, 0.72, z), (x - 0.13, 0.72, z)], door if x == 0 else glass, 0, 0 if x == 0 else LIT, (x, 0.4, 0))
    for x in (-0.76, 0.76):
        for z in (-0.28, 0.28):
            m.face([(x, 0.35, z - 0.13), (x, 0.35, z + 0.13), (x, 0.72, z + 0.13), (x, 0.72, z - 0.13)], glass, 0, LIT, (0, 0.4, z))


def _parasol(m: MeshBuilder) -> None:
    m.cone((0, -0.2, 0), (0, 1.5, 0), 0.04, 0.04, (236, 232, 222), sides=5)
    rim = [(math.cos(i * math.tau / 10), math.sin(i * math.tau / 10)) for i in range(10)]
    for i, (c, s) in enumerate(rim):
        d, e = rim[(i + 1) % 10]
        m.face([(0, 1.62, 0), (c, 1.18, s), (d, 1.18, e)], (255, 255, 255), i % 2)
    m.box((-0.3, -0.2, 0.7), (1.3, 0.12, 1.15), (250, 250, 246), 0)


def _bare(m: MeshBuilder) -> None:
    limbs = (((0, -0.1, 0), (0.05, 1.0, 0), .13, .09), ((0.05, 1.0, 0), (-.5, 1.9, .2), .08, .02), ((0.05, 1.0, 0), (.5, 2.0, -.2), .08, .02),
             ((-.2, 1.4, .1), (-.75, 1.5, -.2), .04, .01), ((.25, 1.45, -.1), (.8, 1.7, .25), .04, .01), ((.05, 1.0, 0), (.1, 2.2, .3), .06, .01),
             ((.02, .7, 0), (.2, 1.2, -.6), .05, .01))
    for a, b, thick, thin in limbs:
        m.cone(a, b, thick, thin, LEAF, 1, sides=5)


def _tower(m: MeshBuilder) -> None:
    """A block of flats or offices, one unit wide and two high; instances are stretched."""
    m.box((-0.5, -0.4, -0.5), (0.5, 2.0, 0.5), (255, 255, 255), 1)
    m.box((-0.3, 2.0, -0.3), (0.3, 2.14, 0.3), (190, 190, 200), 1)
    colors = ((255, 214, 140), (255, 236, 190), (120, 226, 250), (255, 120, 190))
    for i in range(9):
        y = 0.16 + i * 0.2
        for j in range(4):
            if (i * 7 + j * 5 + i * j) % 4 == 0:
                continue    # nobody at home
            a, color = -0.42 + j * 0.22, colors[(i * 3 + j) % 7 % 4]
            for x in (-0.505, 0.505):
                m.face([(x, y, a), (x, y, a + 0.15), (x, y + 0.11, a + 0.15), (x, y + 0.11, a)], color, 0, 0.8, (0, y, a))
            for z in (-0.505, 0.505):
                m.face([(a, y, z), (a + 0.15, y, z), (a + 0.15, y + 0.11, z), (a, y + 0.11, z)], color, 0, 0.8, (a, y, 0))


def _lamp(m: MeshBuilder) -> None:
    """Its arm reaches over the road."""
    m.cone((0, -0.2, 0), (0, 1.75, 0), 0.045, 0.03, (92, 98, 112), sides=5)
    m.box((-0.02, 1.72, -0.025), (0.62, 1.77, 0.025), (92, 98, 112))
    m.box((0.34, 1.66, -0.07), (0.66, 1.72, 0.07), (255, 255, 255), 1, 1)


def _windmill(m: MeshBuilder) -> None:
    m.cone((0, -0.4, 0), (0, 1.7, 0), 0.42, 0.28, (255, 255, 255), 1, sides=9)
    m.cone((0, 1.7, 0), (0, 2.1, 0), 0.32, 0, (170, 84, 66), sides=9)
    m.box((0.2, 1.55, -0.05), (0.48, 1.65, 0.05), TRUNK)
    for i in range(4):
        a = i * math.tau / 4 + 0.35
        c, s = math.cos(a), math.sin(a)
        spots = ((0.05, 0.0), (1.25, 0.0), (1.25, 0.24), (0.25, 0.24))
        m.face([(0.47, 1.6 + c * r - s * w, s * r + c * w) for r, w in spots], (232, 222, 204), 0, 0.15, (-1, 1.6, 0))
    m.face([(0.43, 0.0, -0.1), (0.43, 0.0, 0.1), (0.38, 0.45, 0.1), (0.38, 0.45, -0.1)], (120, 80, 56), inside=(0, 0.2, 0))


def _lighthouse(m: MeshBuilder) -> None:
    for i in range(5):
        r = 0.36 - i * 0.03
        m.cone((0, -0.5 + i * 0.6, 0), (0, 0.1 + i * 0.6, 0), r, r - 0.03, (255, 255, 255) if i % 2 else (222, 54, 48), sides=10)
    m.cone((0, 2.5, 0), (0, 2.58, 0), 0.32, 0.32, (60, 64, 76), sides=10)
    m.blob((0, 2.76, 0), 0.19, (255, 236, 160), 0, 1)
    m.cone((0, 2.92, 0), (0, 3.2, 0), 0.26, 0, (222, 54, 48), sides=10)


def _hedge(m: MeshBuilder) -> None:
    """A piece of a long row along the road."""
    m.prism([(-1.6, -0.1, -0.42), (1.6, -0.1, -0.42), (1.6, -0.1, 0.42), (-1.6, -0.1, 0.42)],
            [(-1.6, 0.5, -0.2), (1.6, 0.5, -0.2), (1.6, 0.5, 0.2), (-1.6, 0.5, 0.2)], DARK, 1, top_color=LEAF)


def _lava(m: MeshBuilder) -> None:
    m.blob((0, 0, 0), 0.62, (255, 255, 255), 1, 1, detail=1, squash=0.10)
    m.blob((0.6, 0, 0.3), 0.36, (255, 230, 190), 1, 1, detail=0, squash=0.10)
    m.blob((-0.5, 0, -0.42), 0.40, (255, 210, 170), 1, 1, detail=0, squash=0.10)


def _sheep(m: MeshBuilder) -> None:
    dark = (58, 52, 54)
    for x in (-0.42, 0.42):
        for z in (-0.24, 0.24):
            m.box((x - 0.07, -0.2, z - 0.07), (x + 0.07, 0.4, z + 0.07), dark)
    m.blob((0, 0.72, 0), 0.66, LEAF, 1, squash=0.72)
    m.blob((0.45, 0.86, 0), 0.34, DARK, 1, detail=0)
    m.blob((0.82, 0.92, 0), 0.24, dark, detail=0)


def _balloon(m: MeshBuilder) -> None:
    """High above its place."""
    y = 6.0
    m.blob((0, y, 0), 1.0, LEAF, 1, 0.25, detail=1, squash=1.06)
    m.cone((0, y - 0.62, 0), (0, y - 1.45, 0), 0.86, 0.20, (250, 244, 226), 0.35, sides=10)
    m.box((-0.18, y - 1.98, -0.18), (0.18, y - 1.68, 0.18), (150, 98, 60))
    for x in (-0.16, 0.16):
        for z in (-0.16, 0.16):
            m.cone((x, y - 1.70, z), (x * 1.2, y - 1.42, z * 1.2), 0.012, 0.012, TRUNK, sides=3)


def _ruin(m: MeshBuilder) -> None:
    """Columns of long ago, some of them broken."""
    for x, tall in ((-0.8, 1.7), (-0.1, 1.7), (0.7, 0.9)):
        m.box((x - 0.24, -0.4, -0.24), (x + 0.24, 0.14, 0.24), DARK, 1)
        m.cone((x, 0.1, 0), (x, tall, 0), 0.17, 0.15, LEAF, 1, sides=8)
    m.box((-1.1, 1.7, -0.24), (0.2, 1.98, 0.24), LEAF, 1)
    m.cone((0.7, 0.05, 0.6), (1.4, 0.1, 0.9), 0.16, 0.15, DARK, 1, sides=8)


def _booth(m: MeshBuilder) -> None:
    """A striped stall that is open towards the road."""
    m.box((-0.7, -0.4, -0.45), (0.7, 0.42, 0.45), (250, 244, 232), 0)
    for i in range(5):
        m.box((-0.7 + i * 0.28, 0.0, -0.47), (-0.56 + i * 0.28, 0.42, 0.47), LEAF, 1)
    for x in (-0.66, 0.66):
        for z in (-0.4, 0.4):
            m.box((x - 0.04, 0.4, z - 0.04), (x + 0.04, 1.2, z + 0.04), (240, 236, 226))
    m.prism([(-0.95, 1.15, -0.7), (0.95, 1.15, -0.7), (0.95, 1.15, 0.7), (-0.95, 1.15, 0.7)], [(-0.1, 1.9, -0.1), (0.1, 1.9, -0.1), (0.1, 1.9, 0.1), (-0.1, 1.9, 0.1)], LEAF, 1, 0.15)
    for i in range(7):
        for z in (-0.72, 0.72):
            m.blob((-0.9 + i * 0.3, 1.12, z), 0.06, (255, 236, 160), 0, 1, detail=0)


def _crystal(m: MeshBuilder) -> None:
    for x, z, tall, wide, lean in ((0, 0, 1.9, 0.30, 0.1), (0.38, 0.2, 1.2, 0.22, 0.4), (-0.36, 0.1, 1.35, 0.22, -0.4), (0.05, -0.4, 0.9, 0.18, 0.1)):
        m.cone((x, -0.2, z), (x + lean * 0.7, tall * 0.7, z * 1.4), wide * 0.8, wide, DARK, 1, sides=5)
        m.cone((x + lean * 0.7, tall * 0.7, z * 1.4), (x + lean, tall, z * 1.6), wide, 0, LEAF, 1, sides=5)


_PAINTERS = {PlantKind.SHEEP: _sheep, PlantKind.BALLOON: _balloon, PlantKind.RUIN: _ruin, PlantKind.BOOTH: _booth, PlantKind.CRYSTAL: _crystal,
             PlantKind.LEAFY: _leafy, PlantKind.PINE: _pine, PlantKind.PALM: _palm, PlantKind.CACTUS: _cactus,
             PlantKind.ROCK: _rock, PlantKind.HOUSE: _house, PlantKind.PARASOL: _parasol, PlantKind.BARE: _bare, PlantKind.TOWER: _tower, PlantKind.LAMP: _lamp,
             PlantKind.WINDMILL: _windmill, PlantKind.LIGHTHOUSE: _lighthouse, PlantKind.HEDGE: _hedge, PlantKind.LAVA: _lava}
