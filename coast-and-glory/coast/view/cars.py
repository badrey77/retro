"""Car models: a body stretched over cross-sections, with details that differ from model to model."""
from __future__ import annotations

import math
from dataclasses import dataclass

from pygame import Vector3

from ..drive.vehicles import Vehicle
from .mesh import MeshBuilder
from .stage import Eye, Mesh, Stage, flatten, placed

Color = tuple[int, int, int]
GLASS, DARK, SILVER = (30, 40, 56), (24, 26, 32), (170, 176, 188)


@dataclass(frozen=True)
class BodyShape:
    """Proportions of a car."""

    cabin: tuple[float, float] = (0.24, 0.43)     # where it starts from the tail, how long it is
    stripes: tuple[float, ...] = (-0.11, 0.11)    # sideways positions, 0 is the middle
    height: float = 1.0
    waist: float = 0.0                            # how much narrower the nose is
    wing: float = 3.4                             # height of the rear wing above the tail, 0 for none
    wing_depth: float = 3.2
    fenders: bool = False
    scoop: bool = False
    trim: Color = (248, 248, 244)                 # stripes
    accent: Color | None = None                   # wing and bumpers of special cars
    plough: bool = False
    rack: bool = False


BODIES = {
    Vehicle.ROADSTER: BodyShape((0.30, 0.38), (), 0.90, 0.12, 0),
    Vehicle.SPEAR: BodyShape((0.30, 0.38), (), 0.80, 0.30, 0),
    Vehicle.SIDEWINDER: BodyShape((0.30, 0.38), (-0.13, 0.13), 0.94, 0.08, 5.0, 4.6, fenders=True, scoop=True, trim=(30, 32, 40), accent=(30, 32, 40)),
    Vehicle.BISON: BodyShape((0.30, 0.38), (), 1.32, 0.0, 0),
    Vehicle.SCARAB: BodyShape((0.30, 0.38), (), 1.12, 0.26, 0),
    Vehicle.HOPPER: BodyShape((0.30, 0.38), (), 0.98, 0.04, 0),
    Vehicle.BOLT: BodyShape((0.30, 0.38), (), 0.82, 0.20, 2.2, 3.0),
    Vehicle.CHRONO: BodyShape((0.30, 0.38), (0.0,), 0.90, 0.10, 0, trim=(214, 218, 230)),
    Vehicle.HATCH: BodyShape((0.12, 0.48), (), 1.10, 0.04, 0),
    Vehicle.SALOON: BodyShape((0.22, 0.44), (), 1.02, 0.05, 0),
    Vehicle.COUPE: BodyShape((0.18, 0.46), (0.0,), 0.92, 0.12, 0),
    Vehicle.WAGON: BodyShape((0.05, 0.62), (), 1.14, 0.0, 0),
    Vehicle.POLICE: BodyShape((0.22, 0.44), (), 1.06, 0.04, 0),
}


class CarBuilder:
    """White faces take the paint of the car."""

    # from tail to nose: place, then width and height of the lower edge, the widest point and the upper edge
    SECTIONS = ((-23.0, (0.80, 2.2), (0.95, 4.6), (0.84, 6.5)), (-20.0, (0.92, 1.5), (1.00, 4.6), (0.90, 7.1)),
                (-7.0, (0.94, 1.4), (1.00, 4.5), (0.90, 7.0)), (7.0, (0.94, 1.4), (1.00, 4.3), (0.90, 6.5)),
                (16.0, (0.92, 1.4), (0.99, 3.9), (0.84, 5.5)), (21.0, (0.84, 1.5), (0.92, 3.3), (0.74, 4.6)),
                (23.0, (0.70, 1.8), (0.78, 2.9), (0.60, 3.8)))
    WHEELS = ((-14.0, 9.7), (14.0, 9.5))    # along and across
    WHEEL_RADIUS = 3.7

    def __init__(self, shape: BodyShape, width: float = 23, length: float = 46) -> None:
        self._shape, self._half, self._length = shape, width / 2, length
        self.mesh = MeshBuilder()

    def build(self) -> MeshBuilder:
        self._body()
        self._cabin()
        self._tail()
        self._nose()
        self._extras()
        return self.mesh

    def _section(self, index: int) -> tuple[float, list[tuple[float, float]]]:
        x, *edges = self.SECTIONS[index]
        narrow = 1 - self._shape.waist * max(0.0, x - 2) / 21
        rise = self._shape.height
        return x, [(width * self._half * narrow, 1.4 + (y - 1.4) * rise) for width, y in edges]

    def _top(self, x: float) -> float:
        """Height of the upper side."""
        for i in range(len(self.SECTIONS) - 1):
            (x0, a), (x1, b) = self._section(i), self._section(i + 1)
            if x0 <= x <= x1:
                return a[2][1] + (b[2][1] - a[2][1]) * (x - x0) / (x1 - x0)
        return self._section(-1 if x > 0 else 0)[1][2][1]

    def _body(self) -> None:
        mesh, inside = self.mesh, (0, 4, 0)
        for i in range(len(self.SECTIONS) - 1):
            (x0, a), (x1, b) = self._section(i), self._section(i + 1)
            for side in (-1, 1):
                for edge, level in ((0, 150), (1, 226)):
                    mesh.face([(x0, a[edge][1], a[edge][0] * side), (x1, b[edge][1], b[edge][0] * side),
                               (x1, b[edge + 1][1], b[edge + 1][0] * side), (x0, a[edge + 1][1], a[edge + 1][0] * side)],
                              (level,) * 3, 1, inside=inside)
            mesh.face([(x0, a[2][1], -a[2][0]), (x1, b[2][1], -b[2][0]), (x1, b[2][1], b[2][0]), (x0, a[2][1], a[2][0])], (255,) * 3, 1)
            for stripe in self._shape.stripes:
                z, w = stripe * self._half * 2, 1.15
                mesh.face([(x0, a[2][1] + .12, z - w), (x1, b[2][1] + .12, z - w), (x1, b[2][1] + .12, z + w), (x0, a[2][1] + .12, z + w)],
                          self._shape.trim)
        for index, level in ((0, 190), (-1, 200)):
            x, e = self._section(index)
            mesh.face([(x, y, z) for z, y in e] + [(x, y, -z) for z, y in reversed(e)], (level,) * 3, 1, inside=inside)

    def _cabin(self) -> None:
        shape, mesh = self._shape, self.mesh
        start, length = shape.cabin
        x0 = -self._length / 2 + start * self._length
        x1 = x0 + length * self._length
        roof = self._top((x0 + x1) / 2) + 3.7 * shape.height
        z0, z1 = self._half * 0.82, self._half * 0.60
        foot = [(x0, self._top(x0) - .3, -z0), (x1, self._top(x1) - .3, -z0), (x1, self._top(x1) - .3, z0), (x0, self._top(x0) - .3, z0)]
        slope = length * self._length
        top = [(x0 + slope * .20, roof, -z1), (x1 - slope * .36, roof, -z1), (x1 - slope * .36, roof, z1), (x0 + slope * .20, roof, z1)]
        mesh.prism(foot, top, GLASS, top_color=GLASS)
        a, b = top[0][0], top[1][0]
        mesh.box((a - .3, roof - .15, -z1 - .15), (b + .3, roof + .45, z1 + .15), (250,) * 3, 1)
        for stripe in shape.stripes:
            z = stripe * self._half * 2
            if abs(z) < z1 - 1:
                mesh.box((a - .3, roof + .3, z - 1.1), (b + .3, roof + .6, z + 1.1), shape.trim)
        for side in (-1, 1):    # pillars, a glint on the rear window and the mirrors
            for f, t in ((foot[0], top[0]), (foot[1], top[1])):
                mesh.cone((f[0], f[1], z0 * side), (t[0], t[1], z1 * side), .42, .42, (200,) * 3, 1, 4)
            mesh.box((x1 - 5, self._top(x1) + .6, side * (z0 + 1.2) - .9), (x1 - 3.2, self._top(x1) + 2.0, side * (z0 + 1.2) + .9), (205,) * 3, 1)
        glint = [Vector3(foot[0]).lerp(Vector3(foot[3]), t) for t in (.12, .30)], [Vector3(top[0]).lerp(Vector3(top[3]), t) for t in (.30, .48)]
        mesh.face([p + Vector3(-.12, .06, 0) for p in (glint[0][0], glint[0][1], glint[1][1], glint[1][0])], (78, 100, 130), inside=(x1, 4, 0))
        if shape.rack:
            for x in (a + 1.5, a + 8):
                mesh.cone((x + 2, roof + .3, 0), (x + 2, roof + 2.6, 0), 3.2, 3.2, DARK, sides=10)
                mesh.cone((x + 2, roof + 2.5, 0), (x + 2, roof + 2.9, 0), 1.2, 1.2, shape.accent, sides=8)

    def _plate(self, x: float, y0: float, y1: float, z0: float, z1: float, color, glow: float = 0.0, tint: float = 0.0) -> None:
        """An upright rectangle facing backwards at the tail or forwards at the nose."""
        self.mesh.face([(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)], color, tint, glow, (0, 3, 0))

    def _tail(self) -> None:
        shape, half, mesh = self._shape, self._half, self.mesh
        x, edges = self._section(0)
        low, high = edges[1][1], edges[2][1]
        self._plate(x - .08, low - .2, high - .5, -half * .86, half * .86, (40, 26, 32))
        for side in (-1, 1):
            a, b = sorted((side * half * .44, side * half * .84))
            self._plate(x - .16, low + .1, low + 1.0, a, b, (255, 62, 52), 1)
            for z in (.34, .52):
                mesh.cone((x - 1.0, 2.5, side * half * z), (x + .5, 2.5, side * half * z), .75, .75, SILVER, sides=8)
                self._plate(x - 1.05, 2.1, 2.9, side * half * z - .4, side * half * z + .4, (14, 14, 18))
        self._plate(x - .08, 1.6, low - .7, -half * .74, half * .74, (30, 32, 40))
        self._plate(x - .16, low - .6, low + .9, -half * .19, half * .19, (246, 246, 240))
        for stripe in shape.stripes:
            z = stripe * half * 2
            self._plate(x - .12, high - .5, high + .1, z - 1.15, z + 1.15, shape.trim)
        if shape.wing:
            y, front = self._top(-20) + shape.wing, -22.5 + shape.wing_depth
            color, tint = (shape.accent, 0) if shape.accent else ((200,) * 3, 1)
            for z in (-.55, .55):
                mesh.box((-21.4, self._top(-20) - .5, z * half - .35), (-20.0, y, z * half + .35), (140,) * 3, 1)
            mesh.prism([(-22.8, y, -half), (front, y - .5, -half), (front, y - .5, half), (-22.8, y, half)],
                       [(-22.8, y + .8, -half), (front, y + .1, -half), (front, y + .1, half), (-22.8, y + .8, half)], color, tint)
            for side in (-1, 1):
                mesh.box((-23.2, y - 1.0, side * half - .3), (front + .4, y + 1.4, side * half + .3), color, tint)

    def _nose(self) -> None:
        half, x, edges = self._half, *self._section(-1)
        narrow = 1 - self._shape.waist
        self._plate(x + .08, edges[0][1] + .1, edges[1][1], -half * .42 * narrow, half * .42 * narrow, (22, 24, 30))
        _, before = self._section(-2)
        for side in (-1, 1):    # lamps on the slope between nose and hood
            inner, outer = .46 * half * narrow, .86 * half * narrow
            corners = [(x + .1, edges[1][1] + .1, inner), (x - .4, edges[1][1] + .1, min(outer, edges[1][0])),
                       (20.9, before[1][1] + .9, before[1][0] + .05), (21.6, before[2][1] - .4, inner * 1.15)]
            self.mesh.face([(a, b + .12, c * side) for a, b, c in corners], (255, 246, 206), glow=1, inside=(0, 3, 0))

    def _extras(self) -> None:
        shape, half, mesh = self._shape, self._half, self.mesh
        if shape.fenders:
            for x, z in self.WHEELS:
                for side in (-1, 1):
                    y = 1.4 + 5.6 * shape.height
                    mesh.prism([(x - 6, 2.6, side * (half - 1)), (x + 6, 2.6, side * (half - 1)), (x + 6, 2.6, side * (half + 1.5)), (x - 6, 2.6, side * (half + 1.5))],
                               [(x - 4, y, side * (half - 2)), (x + 4, y, side * (half - 2)), (x + 4, y - .8, side * (half + 1)), (x - 4, y - .8, side * (half + 1))], (186,) * 3, 1)
        if shape.scoop:
            mesh.box((9.5, self._top(12) - .6, -2.6), (15, self._top(10) + 1.0, 2.6), (34, 38, 46), narrower=.5)
        if shape.plough:
            mesh.prism([(22, .8, -half - 1), (25.5, .8, -half - 1), (25.5, .8, half + 1), (22, .8, half + 1)],
                       [(22, 6, -half - 1), (23.4, 6.4, -half - 1), (23.4, 6.4, half + 1), (22, 6, half + 1)], shape.accent)
            mesh.box((-24.4, 1.4, -half * .9), (-23, 3.6, half * .9), shape.accent)


class RoadsterBuilder(CarBuilder):
    """Open to the sky, with two people in it."""

    SEATS = (55, 38, 34)

    def _cabin(self) -> None:
        mesh = self.mesh
        top = self._top(0)
        mesh.box((-8.5, top - 0.2, -8.2), (6.5, top + 0.14, 8.2), (34, 30, 34))                       # the dark inside
        mesh.box((-11.5, top - 0.5, -8.8), (-8.2, top + 1.2, 8.8), (236,) * 3, 1, narrower=0.5)         # folded roof
        low, high = (8.0, top), (3.6, top + 3.9)
        for z0, z1 in ((-8.4, 0), (0, 8.4)):
            mesh.face([(low[0], low[1], z0), (low[0], low[1], z1), (high[0], high[1], z1 * .86), (high[0], high[1], z0 * .86)], GLASS, inside=(0, 3, 0))
        mesh.cone((high[0], high[1], -7.3), (high[0], high[1], 7.3), 0.35, 0.35, SILVER, sides=4)
        for side in (-1, 1):
            mesh.cone((low[0], low[1], 8.4 * side), (high[0], high[1], 7.3 * side), 0.38, 0.38, SILVER, sides=4)
            mesh.box((4.6, top + 0.6, 9.6 * side - 0.9), (6.2, top + 1.9, 9.6 * side + 0.9), (225,) * 3, 1)
            mesh.box((-7.6, top - 0.2, 4.3 * side - 2.5), (-5.4, top + 3.0, 4.3 * side + 2.5), self.SEATS, narrower=0.4)
        self._person(-4.3, (250, 250, 246), (74, 46, 32), False)
        self._person(4.3, (255, 196, 60), (238, 196, 92), True)

    def _person(self, z: float, shirt: Color, hair: Color, is_long: bool) -> None:
        mesh, top, skin = self.mesh, self._top(0), (232, 178, 142)
        mesh.box((-5.2, top - 0.2, z - 2.0), (-2.6, top + 2.2, z + 2.0), shirt, narrower=0.5)
        mesh.blob((-3.7, top + 3.7, z), 1.45, skin)
        mesh.blob((-4.25, top + 4.25, z), 1.5, hair)
        if is_long:
            mesh.prism([(-5.2, top + 4.6, z - 1.2), (-5.2, top + 4.6, z + 1.2), (-5.2, top + 3.0, z + 1.2), (-5.2, top + 3.0, z - 1.2)],
                       [(-8.8, top + 4.4, z - .6), (-8.8, top + 4.4, z + .6), (-8.8, top + 3.5, z + .6), (-8.8, top + 3.5, z - .6)], hair)
        mesh.cone((-2.0, top + 2.4, z - 1.2 if z < 0 else z), (1.6, top + 1.4, z), 0.5, 0.4, skin, sides=5)


class SpearBuilder(RoadsterBuilder):
    """Low and pointed, with a fin behind the driver."""

    def _extras(self) -> None:
        m, top = self.mesh, self._top(-15)
        m.prism([(-23, top - 1, -0.7), (-10, top, -0.7), (-10, top, 0.7), (-23, top - 1, 0.7)], [(-25, top + 8, -0.4), (-19, top + 7.6, -0.4), (-19, top + 7.6, 0.4), (-25, top + 8, 0.4)], (255,) * 3, 1)
        for z in (-4.3, 4.3):
            m.blob((-12.5, top + 0.6, z), 2.6, (236,) * 3, 1, squash=0.8)
        for side in (-1, 1):
            m.box((-8, 3.4, side * 11.0 - 0.3), (9, 4.8, side * 11.0 + 0.3), (246, 246, 250))
        m.cone((22, 3, 0), (26, 2.6, 0), 2.6, 0.4, (246, 246, 250), sides=8)


class SidewinderBuilder(RoadsterBuilder):
    def _extras(self) -> None:
        super()._extras()
        m = self.mesh
        m.prism([(20, 1.0, -12), (25.5, 1.0, -9), (25.5, 1.0, 9), (20, 1.0, 12)], [(20, 1.8, -12), (25.5, 1.8, -9), (25.5, 1.8, 9), (20, 1.8, 12)], DARK)
        for side in (-1, 1):
            m.cone((-7, 2.2, side * 11.6), (7, 2.2, side * 11.6), 1.1, 1.1, SILVER, sides=7)


class BisonBuilder(RoadsterBuilder):
    """An open lorry in small, with a bar for bulls and a rack full of lamps."""

    def _extras(self) -> None:
        m, top = self.mesh, self._top(0)
        for z in (-6, 6):
            m.cone((24.6, 1.4, z), (23.4, 8.0, z), 0.8, 0.8, SILVER, sides=6)
            m.cone((23.4, 7.8, z), (15, self._top(15) - 0.4, z), 0.7, 0.7, SILVER, sides=6)
            m.cone((24.4, 2.4, z), (18, 3.0, z), 0.7, 0.7, SILVER, sides=6)
        for y, x in ((2.2, 24.5), (5, 24.0), (7.8, 23.4)):
            m.cone((x, y, -8.6), (x, y, 8.6), 0.8, 0.8, SILVER, sides=6)
        for side in (-1, 1):
            m.cone((-10.5, top - 1, side * 9), (-10.5, top + 7.6, side * 7.4), 0.9, 0.9, DARK, sides=6)
            m.cone((-10.5, top + 7, side * 7.4), (-19, top - 0.4, side * 8.6), 0.7, 0.7, DARK, sides=6)
            m.box((-22, top - 0.4, side * 10 - 0.8), (-12, top + 1.6, side * 10 + 0.8), (228,) * 3, 1)
            m.box((-9, 2.6, side * 12.2 - 1.4), (9, 3.6, side * 12.2 + 1.4), DARK)
        m.cone((-10.5, top + 7.6, -7.8), (-10.5, top + 7.6, 7.8), 0.9, 0.9, DARK, sides=6)
        for z in (-5.4, -1.8, 1.8, 5.4):
            m.blob((-9.6, top + 8.9, z), 1.1, (255, 246, 206), 0, 1, detail=0)
        m.box((-20.5, top - 0.3, -7), (-13, top + 3.0, -0.5), (176, 128, 84)), m.cone((-17, top + 1.8, 0.8), (-17, top + 1.8, 7), 2.2, 2.2, (196, 70, 60), sides=8)


class ScarabBuilder(RoadsterBuilder):
    """A buggy: a round shell, a cage, and the engine at the back in the open."""

    def _extras(self) -> None:
        m, top = self.mesh, self._top(0)
        for side in (-1, 1):
            for a, b in (((-11, top - 1, 9), (-8, top + 7.4, 7)), ((-8, top + 7.4, 7), (4.4, top + 6.8, 6.6)), ((4.4, top + 6.8, 6.6), (10.5, top - 0.6, 8.4)), ((-8, top + 7.4, 7), (-20, top - 1, 6))):
                m.cone((a[0], a[1], a[2] * side), (b[0], b[1], b[2] * side), 0.7, 0.7, (60, 64, 76), sides=5)
            for x, z in self.WHEELS:
                m.prism([(x - 6.5, 8.0, side * 8.6), (x + 6.5, 8.0, side * 8.6), (x + 6.5, 8.0, side * 13), (x - 6.5, 8.0, side * 13)], [(x - 4, 10.4, side * 8.6), (x + 4, 10.4, side * 8.6), (x + 4, 10.0, side * 12.6), (x - 4, 10.0, side * 12.6)], (240,) * 3, 1)
            m.cone((-19, 6, side * 3.4), (-25, 10.6, side * 4.6), 0.9, 1.2, SILVER, sides=6)
            m.blob((20.6, self._top(20.6) + 0.9, side * 4.4), 1.4, (255, 246, 206), 0, 1)
        for x in (-8, 4.4):
            m.cone((x, top + 7.2, -7), (x, top + 7.2, 7), 0.7, 0.7, (60, 64, 76), sides=5)
        m.box((-22, self._top(-20) - 0.4, -4.6), (-14.5, self._top(-18) + 2.6, 4.6), (70, 74, 86), narrower=0.6)
        m.cone((14, self._top(14) + 0.2, 0), (14, self._top(14) + 1.6, 0), 4.4, 4.4, (22, 22, 26), sides=12), m.cone((14, self._top(14) + 1.5, 0), (14, self._top(14) + 2.0, 0), 2.2, 2.2, SILVER, sides=10)


class HopperBuilder(RoadsterBuilder):
    """The fifties saw the future like this."""

    def _extras(self) -> None:
        m, chrome = self.mesh, (222, 226, 236)
        for side in (-1, 1):
            low = self._top(-14)
            m.prism([(-24, low - 1.6, side * 10.6), (-4, low - 0.6, side * 10.6), (-4, low - 0.6, side * 9.4), (-24, low - 1.6, side * 9.4)],
                    [(-26, low + 6.8, side * 11.2), (-20, low + 5.4, side * 11.0), (-20, low + 5.4, side * 10.2), (-26, low + 6.8, side * 10.4)], (255,) * 3, 1)
            m.cone((-22, 5.4, side * 8.6), (-25.6, 5.4, side * 8.6), 1.5, 1.9, chrome, sides=10), m.cone((-25.6, 5.4, side * 8.6), (-26.0, 5.4, side * 8.6), 1.4, 0.7, (120, 230, 255), sides=10)
            m.box((-20, 4.0, side * 11.55 - 0.2), (20, 4.8, side * 11.55 + 0.2), chrome)
            m.blob((-25.2, low + 3.4, side * 10.8), 1.1, (255, 62, 52), 0, 1, detail=0)
            for x, _ in self.WHEELS:    # the springs
                m.cone((x, 0.8, side * 6), (x, 3.2, side * 6), 1.9, 1.9, (120, 230, 255), sides=8)
        m.box((22.6, 1.6, -9.6), (24.2, 2.9, 9.6), chrome), m.cone((21.5, 5.2, 0), (25.2, 5.4, 0), 1.0, 0.3, chrome, sides=6)


class BoltBuilder(RoadsterBuilder):
    """Lines of light, and nothing that could make a noise."""

    def _extras(self) -> None:
        m, light = self.mesh, (90, 236, 255)
        for side in (-1, 1):
            m.box((-19, 2.5, side * 11.5 - 0.22), (19, 3.1, side * 11.5 + 0.22), light, 0, 1)
            m.face([(9, self._top(9) + 0.16, side * 6), (20.6, self._top(20.6) + 0.16, side * 3.4), (20.6, self._top(20.6) + 0.16, side * 4.4), (9, self._top(9) + 0.16, side * 7)], light, glow=1)
        low, high = self._section(0)[1][1][1], self._section(0)[1][2][1]
        self._plate(-23.2, low + 0.2, low + 0.8, -9.2, 9.2, (255, 60, 90), 1)
        t = self._top(12) + 0.2
        m.face([(18, t - 0.5, 1.2), (12.4, t, 2.8), (13, t, 0.6)], (255, 214, 60), glow=0.8), m.face([(9, t + 0.2, -1.2), (14.6, t, -2.6), (14, t, -0.2)], (255, 214, 60), glow=0.8)


class ChronoBuilder(RoadsterBuilder):
    """Behind the seats sits what bends time."""

    def _extras(self) -> None:
        m, violet = self.mesh, (190, 160, 255)
        y = self._top(-16) + 4.6
        for i in range(12):
            a, b = i * math.tau / 12, (i + 1) * math.tau / 12
            m.cone((-17, y + 4.6 * math.sin(a), 5.6 * math.cos(a)), (-17, y + 4.6 * math.sin(b), 5.6 * math.cos(b)), 0.8, 0.8, violet if i % 3 else (255, 255, 255), sides=5)
        m.cone((-17, y, 0), (-17, y + 3.4, 0), 0.4, 0.3, (255, 255, 255), sides=4), m.cone((-17, y, 0), (-17, y - 0.4, 3.4), 0.4, 0.3, (255, 255, 255), sides=4)
        m.blob((-17, y, 0), 1.2, violet, 0, 1, detail=1)
        for side in (-1, 1):
            for x in (-20.5, -17.5, -14.5):
                m.box((x, self._top(x) - 0.2, side * 8.2 - 1.8), (x + 1.4, self._top(x) + 1.2, side * 8.2 + 1.8), (70, 74, 88))
            m.box((-14, 2.4, side * 11.6 - 0.2), (14, 3.0, side * 11.6 + 0.2), violet, 0, 1)


OPEN = {Vehicle.ROADSTER: RoadsterBuilder, Vehicle.SPEAR: SpearBuilder, Vehicle.SIDEWINDER: SidewinderBuilder, Vehicle.BISON: BisonBuilder, Vehicle.SCARAB: ScarabBuilder,
        Vehicle.HOPPER: HopperBuilder, Vehicle.BOLT: BoltBuilder, Vehicle.CHRONO: ChronoBuilder}


def _tail_lights(m: MeshBuilder, x: float, width: float, low: float) -> None:
    for side in (-1, 1):
        a, b = sorted((side * width * 0.62, side * width * 0.92))
        m.face([(x, low, a), (x, low, b), (x, low + 2.4, b), (x, low + 2.4, a)], (255, 62, 52), glow=1, inside=(0, 5, 0))


def van_shape() -> MeshBuilder:
    m = MeshBuilder()
    m.box((-27, 1.8, -12), (13, 24, 12), (255,) * 3, 1, narrower=0.8)
    m.prism([(13, 1.8, -12), (27, 1.8, -11.4), (27, 1.8, 11.4), (13, 1.8, 12)], [(13, 22, -11), (17, 12, -11), (17, 12, 11), (13, 22, 11)], (235,) * 3, 1)
    m.prism([(17, 1.8, -11.5), (27, 1.8, -11), (27, 1.8, 11), (17, 1.8, 11.5)], [(17, 12, -11), (26, 9, -10.5), (26, 9, 10.5), (17, 12, 11)], (235,) * 3, 1)
    m.face([(17.2, 12.4, -9.8), (17.2, 12.4, 9.8), (13.3, 21, 9.4), (13.3, 21, -9.4)], GLASS, inside=(0, 5, 0))
    for side in (-1, 1):
        m.face([(4, 13, 12.02 * side), (12, 13, 12.02 * side), (11, 20.5, 11.6 * side), (4, 20.5, 11.6 * side)], GLASS, inside=(0, 10, 0))
        m.face([(-27.05, 13, side * 1), (-27.05, 13, side * 9.6), (-26.6, 20.5, side * 9.4), (-26.6, 20.5, side * 1)], GLASS, inside=(0, 10, 0))
        m.face([(27.05, 5, side * 6), (27.05, 5, side * 10), (26.4, 7.6, side * 10), (26.4, 7.6, side * 6)], (255, 246, 206), glow=1, inside=(0, 5, 0))
    _tail_lights(m, -27.1, 12, 6)
    return m


def truck_shape() -> MeshBuilder:
    m, white = MeshBuilder(), (244, 244, 240)
    m.box((-59, 3, -9), (56, 7, 9), DARK)
    m.box((-59, 7, -14), (26, 40, 14), white)
    for side in (-1, 1):    # a broad band in the colour of the company
        m.face([(-56, 16, 14.05 * side), (23, 16, 14.05 * side), (23, 27, 14.05 * side), (-56, 27, 14.05 * side)], (255,) * 3, 1, inside=(0, 20, 0))
        m.face([(-59.05, 9, side * .5), (-59.05, 9, side * 12.6), (-59.05, 38, side * 12.6), (-59.05, 38, side * .5)], (226, 226, 222), inside=(0, 20, 0))
        m.face([(41, 17, 13.05 * side), (52, 17, 13.05 * side), (50, 26, 13.05 * side), (41, 26, 13.05 * side)], GLASS, inside=(45, 20, 0))
        m.face([(59.05, 6, side * 7), (59.05, 6, side * 12), (59.05, 9, side * 12), (59.05, 9, side * 7)], (255, 246, 206), glow=1, inside=(0, 5, 0))
    m.face([(-59.1, 22, -12), (-59.1, 22, 12), (-59.1, 26, 12), (-59.1, 26, -12)], (255,) * 3, 1, inside=(0, 20, 0))
    m.prism([(31, 4, -13), (59, 4, -13), (59, 4, 13), (31, 4, 13)], [(31, 31, -13), (55, 31, -13), (55, 31, 13), (31, 31, 13)], (255,) * 3, 1)
    m.face([(57.0, 17.5, -11.5), (57.0, 17.5, 11.5), (55.6, 28, 11.5), (55.6, 28, -11.5)], GLASS, inside=(40, 20, 0))
    _tail_lights(m, -59.15, 14, 3.6)
    return m


def bus_shape() -> MeshBuilder:
    m = MeshBuilder()
    m.box((-56, 3, -14), (56, 33, 14), (255,) * 3, 1, narrower=0.8)
    m.box((-40, 33, -8), (10, 35, 8), (214,) * 3, 1)
    for side in (-1, 1):
        for x in range(-52, 48, 14):
            m.face([(x, 17, 13.65 * side), (x + 12, 17, 13.65 * side), (x + 12, 27.5, 13.4 * side), (x, 27.5, 13.4 * side)], GLASS, inside=(0, 20, 0))
        m.face([(-54, 9, 13.95 * side), (54, 9, 13.95 * side), (54, 12, 13.9 * side), (-54, 12, 13.9 * side)], (250, 250, 246), inside=(0, 20, 0))
        m.face([(56.02, 6, side * 7), (56.02, 6, side * 12), (56.0, 9, side * 12), (56.0, 9, side * 7)], (255, 246, 206), glow=1, inside=(0, 5, 0))
    m.face([(55.8, 14, -12.4), (55.8, 14, 12.4), (55.4, 28, 12), (55.4, 28, -12)], GLASS, inside=(0, 20, 0))
    m.face([(-55.8, 17, -11.6), (-55.8, 17, 11.6), (-55.4, 28, 11.4), (-55.4, 28, -11.4)], GLASS, inside=(0, 20, 0))
    _tail_lights(m, -56.05, 14, 6)
    return m


def saucer_shape() -> MeshBuilder:
    """For hire, with a visitor at the wheel."""
    m = MeshBuilder()
    m.cone((0, 1, 0), (0, 5, 0), 9, 22, (120, 128, 150), sides=16)
    m.cone((0, 5, 0), (0, 7.4, 0), 22, 21.4, (255, 255, 255), 1, 16)
    m.cone((0, 7.4, 0), (0, 10.4, 0), 21.4, 10, (255, 255, 255), 1, 16)
    m.cone((0, 10, 0), (0, 11, 0), 9.4, 9, (40, 44, 60), sides=14)
    m.blob((0, 12.5, 0), 3, (122, 224, 120)), m.blob((0, 18, 0), 4.6, (122, 224, 120), squash=0.92)
    for side in (-1, 1):
        m.blob((3.2, 18.6, side * 2.2), 1.7, (20, 24, 40), squash=1.3)
        m.cone((0, 21, side * 1.6), (-1, 26, side * 3.4), 0.4, 0.3, (84, 172, 96), sides=4)
        m.blob((-1, 26.4, side * 3.6), 1.0, (255, 240, 130), 0, 1, detail=0)
    for i in range(10):
        a = i * math.tau / 10
        m.blob((21.2 * math.cos(a), 6.2, 21.2 * math.sin(a)), 1.5, ((255, 236, 150), (255, 110, 170))[i % 2], 0, 1, detail=0)
    m.box((-22.6, 7, -6), (-21.6, 11, 6), (250, 220, 80))    # the plate of the rental
    return m


def police_shape() -> MeshBuilder:
    m = CarBuilder(BODIES[Vehicle.POLICE], length=46).build()
    navy = (30, 48, 104)
    for side in (-1, 1):
        m.face([(-9, 2.6, 11.62 * side), (9, 2.6, 11.62 * side), (9, 6.6, 11.5 * side), (-9, 6.6, 11.5 * side)], navy, inside=(0, 4, 0))
    m.box((9, 6.4, -8), (20, 6.9, 8), navy)
    m.box((-4.4, 11.4, -6.4), (0.2, 12.6, 6.4), (40, 42, 52))
    for side, color in ((-1, (255, 50, 40)), (1, (60, 110, 255))):
        m.box((-4, 12.4, side * 3.6 - 2.4), (-0.2, 15.0, side * 3.6 + 2.4), color, 0, 0.55, 0.4)
    return m


def gangster_shape() -> MeshBuilder:
    """Long, black and from another time, with wheels in the open."""
    m, dark, chrome = MeshBuilder(), (24, 26, 32), (206, 210, 220)
    m.box((-22, 3.4, -8.6), (24, 8.6, 8.6), (255,) * 3, 1, narrower=0.6)
    m.prism([(-20, 8, -8.4), (5, 8, -8.4), (5, 8, 8.4), (-20, 8, 8.4)], [(-17, 14.6, -7.2), (2.4, 14.6, -7.2), (2.4, 14.6, 7.2), (-17, 14.6, 7.2)], (235,) * 3, 1)
    m.box((-17.4, 14.4, -7.4), (2.8, 15.4, 7.4), (255,) * 3, 1, narrower=0.8)
    for side in (-1, 1):
        for a, b in ((-15.5, -8), (-6.5, 1.6)):
            m.face([(a, 9.4, 8.35 * side), (b, 9.4, 8.35 * side), (b - .4, 13.6, 7.62 * side), (a + .4, 13.6, 7.62 * side)], GLASS, inside=(0, 10, 0))
        for x0, x1 in ((-25, -7.5), (8, 24.5)):    # fenders
            m.prism([(x0, 5, side * 9), (x1, 5, side * 9), (x1, 5, side * 11.6), (x0, 5, side * 11.6)], [(x0 + 4.5, 8.6, side * 8.6), (x1 - 4.5, 8.6, side * 8.6), (x1 - 4.5, 8.2, side * 11.2), (x0 + 4.5, 8.2, side * 11.2)], (150,) * 3, 1)
        m.box((-8, 3, side * 10.4 - 1.4), (8.4, 3.9, side * 10.4 + 1.4), dark)
        m.blob((23.6, 9.4, side * 6.4), 2.2, (255, 246, 206), 0, 1)
        m.cone((-24, 3.2, side * 6), (-26, 3.2, side * 6), 1, 1, chrome, sides=6)
    m.face([(5.1, 9, -7.6), (5.1, 9, 7.6), (2.9, 13.8, 6.8), (2.9, 13.8, -6.8)], GLASS, inside=(-5, 9, 0))
    m.face([(-20.1, 9.4, -4), (-20.1, 9.4, 4), (-17.7, 13, 3.6), (-17.7, 13, -3.6)], GLASS, inside=(-5, 9, 0))
    m.box((24, 3.6, -4.6), (25, 9.4, 4.6), chrome), m.box((25, 3, -10), (26, 4.4, 10), chrome), m.box((-25.4, 3, -10), (-24.4, 4.4, 10), chrome)
    m.cone((-24.6, 8, 0), (-22.6, 8, 0), 3.9, 3.9, dark, sides=12)
    _tail_lights(m, -24.6, 11, 5)
    return m


def hauler_shape() -> MeshBuilder:
    """A lorry whose rear doors have come open."""
    m, wall, rust = MeshBuilder(), (244, 244, 240), (120, 84, 60)
    m.box((-59, 3, -9), (56, 7, 9), DARK)
    m.box((-20, 7, -14), (26, 40, 14), wall)
    for low, high in (((-58, 7, -14), (-20, 8.4, 14)), ((-58, 38.6, -14), (-20, 40, 14)), ((-58, 8, -14), (-20, 39, -12.8)), ((-58, 8, 12.8), (-20, 39, 14))):
        m.box(low, high, wall)
    m.face([(-20.2, 8, -13), (-20.2, 8, 13), (-20.2, 39, 13), (-20.2, 39, -13)], (40, 40, 48), inside=(0, 20, 0))
    for side in (-1, 1):
        m.prism([(-58, 8, side * 14), (-59.5, 8, side * 14), (-59.5, 8, side * 27), (-58, 8, side * 27)], [(-58, 39, side * 14), (-59.5, 39, side * 14), (-59.5, 39, side * 27), (-58, 39, side * 27)], wall)
        m.face([(-56, 16, 14.05 * side), (23, 16, 14.05 * side), (23, 27, 14.05 * side), (-56, 27, 14.05 * side)], (255,) * 3, 1, inside=(0, 20, 0))
        m.face([(41, 17, 13.05 * side), (52, 17, 13.05 * side), (50, 26, 13.05 * side), (41, 26, 13.05 * side)], GLASS, inside=(45, 20, 0))
    for x, y, z, color in ((-50, 14, -7, (255, 206, 50)), (-50, 14, 7, (120, 220, 80)), (-34, 14, 0, (255, 140, 50)), (-36, 14, -9, (255, 206, 50)), (-36, 14, 9, (255, 206, 50)), (-44, 26, 1, (120, 220, 80))):
        m.cone((x, y - 6, z), (x, y + 6, z), 5.4, 5.4, color, sides=9)
    m.face([(-58.8, 8.6, -9), (-58.8, 8.6, 9), (-60.5, 2, 7), (-60.5, 2, -7)], (120, 230, 70), glow=0.6, inside=(0, 5, 0))
    m.prism([(31, 4, -13), (59, 4, -13), (59, 4, 13), (31, 4, 13)], [(31, 31, -13), (55, 31, -13), (55, 31, 13), (31, 31, 13)], (255,) * 3, 1)
    m.face([(57.0, 17.5, -11.5), (57.0, 17.5, 11.5), (55.6, 28, 11.5), (55.6, 28, -11.5)], GLASS, inside=(40, 20, 0))
    for side in (-1, 1):
        m.blob((40, 34, side * 6), 2.6, (255, 176, 40), 0, 1, detail=0)
    _tail_lights(m, -59.6, 14, 3.6)
    return m


SPECIAL = {Vehicle.SAUCER: saucer_shape, Vehicle.POLICE: police_shape, Vehicle.GANGSTER: gangster_shape, Vehicle.HAULER: hauler_shape,
           Vehicle.VAN: van_shape, Vehicle.TRUCK: truck_shape, Vehicle.BUS: bus_shape}


def vehicle_shape(vehicle: Vehicle) -> MeshBuilder:
    if vehicle in SPECIAL:
        return SPECIAL[vehicle]()
    if vehicle in OPEN:
        return OPEN[vehicle](BODIES[vehicle]).build()
    return CarBuilder(BODIES[vehicle]).build()


@dataclass(frozen=True)
class Axles:
    places: tuple[tuple[float, float], ...] = CarBuilder.WHEELS    # along and across
    size: float = 1.0


AXLES = {Vehicle.BISON: Axles(((-14, 10.4), (14, 10.4)), 1.28), Vehicle.SCARAB: Axles(((-14, 11.0), (14, 10.6)), 1.34),
         Vehicle.VAN: Axles(((-17, 10.4), (18, 10.2)), 1.15), Vehicle.TRUCK: Axles(((-44, 11.6), (-33, 11.6), (43, 11.2)), 1.5),
         Vehicle.HAULER: Axles(((-44, 11.6), (-33, 11.6), (43, 11.2)), 1.5), Vehicle.BUS: Axles(((-34, 12.2), (36, 12.2)), 1.5),
         Vehicle.SAUCER: Axles(()), Vehicle.GANGSTER: Axles(((-16, 10.6), (16.5, 10.6)), 1.12)}


def wheel_shape() -> MeshBuilder:
    mesh, r, w = MeshBuilder(), CarBuilder.WHEEL_RADIUS, 2.1
    mesh.cone((0, 0, -w), (0, 0, w), r, r, (22, 22, 26), sides=14)
    for side in (-1, 1):
        z = side * (w + .06)
        for i in range(5):
            a = i * math.tau / 5
            tip = [(math.cos(a + d) * r * k, math.sin(a + d) * r * k, z) for d, k in ((-.32, .70), (.32, .70), (.9, .16), (-.9, .16))]
            mesh.face(tip, (188, 194, 206), inside=(0, 0, 0))
    return mesh


class CarFleet:
    """Draws any number of cars, each kind in one go."""

    LEAN, DIVE = 0.045, 0.03    # of the body in corners and under braking

    def __init__(self, stage: Stage) -> None:
        self._stage = stage
        self._bodies: dict[Vehicle, Mesh] = {}
        self._wheel = Mesh(stage, wheel_shape())
        self.clear()

    def clear(self) -> None:
        self._solid: dict[Vehicle, list] = {}
        self._glassy: list[tuple[Vehicle, tuple, list]] = []
        self._wheels: list[tuple] = []

    def add(self, vehicle: Vehicle, color, place: Vector3, axes, opacity: float = 1.0, steer: float = 0.0,
            roll: float = 0.0, lean: float = 0.0, dive: float = 0.0) -> None:
        forward, up, right = axes
        body_right = (right + up * lean).normalize()
        body_forward = (forward + up * dive).normalize()
        body_up = body_right.cross(body_forward)
        instance = placed(place, body_forward, body_up, body_right, color, opacity)
        wheels = self._wheels
        if opacity < 1:
            wheels = []
            self._glassy.append((vehicle, instance, wheels))
        else:
            self._solid.setdefault(vehicle, []).append(instance)
        c, s = math.cos(roll), math.sin(roll)
        axles = AXLES.get(vehicle, Axles())
        k = axles.size
        for x, z in axles.places:
            f, r = forward, right
            if x > 0:
                a, b = math.cos(steer * .45), math.sin(steer * .45)
                f, r = forward * a + right * b, right * a - forward * b
            for side in (-1, 1):
                spot = place + forward * x + right * z * side + up * CarBuilder.WHEEL_RADIUS * k
                wheels.append(placed(spot, (f * c - up * s) * k, (f * s + up * c) * k, r * k, opacity=opacity))

    def _body(self, vehicle: Vehicle) -> Mesh:
        if vehicle not in self._bodies:
            self._bodies[vehicle] = Mesh(self._stage, vehicle_shape(vehicle))
        return self._bodies[vehicle]

    def draw_solid(self) -> None:
        for vehicle, instances in self._solid.items():
            self._body(vehicle).draw_at(flatten(instances))
        self._wheel.draw_at(flatten(self._wheels))

    def draw_glassy(self) -> None:
        for vehicle, instance, wheels in self._glassy:
            body = self._body(vehicle)
            body.place(flatten([instance]))
            self._wheel.place(flatten(wheels))
            with self._stage.depth_only():
                body.draw()
                self._wheel.draw()
            body.draw()
            self._wheel.draw()


class CarStudio:
    """Pictures of cars for the menus."""

    def __init__(self, stage: Stage) -> None:
        self._stage, self._fleet = stage, CarFleet(stage)

    def portrait(self, color, vehicle: Vehicle, size: tuple[int, int] = (240, 130), turn: float = 38.0):
        """The car seen from the front or, beyond 90 degrees, from behind."""
        angle = math.radians(turn)
        spot = Vector3(math.cos(angle) * 78, 34, math.sin(angle) * 78)
        eye = Eye(spot, (Vector3(0, 3.6, 0) - spot).normalize(), 21 if size[0] / size[1] > 1.6 else 34)

        def draw() -> None:
            self._fleet.clear()
            self._fleet.add(vehicle, color, Vector3(), (Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1)))
            self._fleet.draw_solid()

        return self._stage.portrait(size, eye, (color, vehicle, size, round(turn)), draw)
