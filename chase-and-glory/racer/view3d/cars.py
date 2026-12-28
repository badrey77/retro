"""Car models: a body stretched over cross-sections, with details that differ from model to model."""
from __future__ import annotations

import math
from dataclasses import dataclass

from pygame import Vector3

from ..config import CarSpec
from ..entities import Car
from ..garage import CarModel
from .mesh import MeshBuilder
from .stage import Eye, Mesh, Stage, flatten, placed

Color = tuple[int, int, int]
GLASS, DARK, SILVER = (30, 40, 56), (24, 26, 32), (170, 176, 188)


@dataclass(frozen=True)
class BodyShape:
    """Proportions of a car model."""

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
    CarModel.ROOKIE: BodyShape(),
    CarModel.DART: BodyShape((0.20, 0.36), (0.0,), 0.90, 0.16, 2.2, 2.4),
    CarModel.FOX: BodyShape((0.18, 0.42), (-0.24,), 1.0, 0.06, 0),
    CarModel.BADGER: BodyShape((0.12, 0.54), (), 1.22, 0.0, 0, fenders=True),
    CarModel.HORNET: BodyShape((0.28, 0.34), (-0.23, 0.0, 0.23), 0.94, 0.08, scoop=True),
    CarModel.BISON: BodyShape((0.30, 0.30), (-0.17, 0.17), 1.16, 0.0, 0, fenders=True, scoop=True),
    CarModel.LYNX: BodyShape((0.24, 0.38), (0.0,), 0.96, 0.10, 2.6, scoop=True),
    CarModel.FALCON: BodyShape((0.30, 0.32), (0.0,), 0.84, 0.20, 4.2, 5.0),
    CarModel.MANTIS: BodyShape((0.36, 0.28), (-0.15, 0.15), 0.86, 0.26, 3.2, 4.0, fenders=True),
    CarModel.PHANTOM: BodyShape((0.26, 0.36), (-0.30, 0.30), 0.86, 0.12, 4.0, 5.4, fenders=True, scoop=True),
    CarModel.TITAN: BodyShape((0.36, 0.28), (), 1.34, 0.0, 0, fenders=True, accent=(250, 200, 40), plough=True),
    CarModel.MIDAS: BodyShape((0.24, 0.40), (-0.21, 0.0, 0.21), 0.94, 0.08, 3.4, 4.0, trim=(255, 208, 70), accent=(226, 168, 36)),
    CarModel.NOMAD: BodyShape((0.14, 0.50), (), 1.30, 0.0, 0, fenders=True, accent=(96, 78, 58), rack=True),
    CarModel.SPECTRE: BodyShape((0.22, 0.44), (0.0,), 0.84, 0.22, 3.0, 4.4, trim=(206, 196, 255), accent=(120, 104, 190)),
    CarModel.BOLT: BodyShape((0.32, 0.30), (-0.10, 0.10), 0.86, 0.24, 4.6, 5.6, trim=(255, 220, 60), accent=(40, 44, 56), scoop=True),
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

    def __init__(self, shape: BodyShape, spec: CarSpec = CarSpec()) -> None:
        self._shape, self._half, self._length = shape, spec.width / 2, spec.length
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
    """Draws any number of cars, each model in one go."""

    LEAN, DIVE = 0.045, 0.03    # of the body in corners and under braking

    def __init__(self, stage: Stage) -> None:
        self._stage = stage
        self._bodies: dict[CarModel, Mesh] = {}
        self._wheel = Mesh(stage, wheel_shape())
        self.clear()

    def clear(self) -> None:
        self._solid: dict[CarModel, list] = {}
        self._glassy: list[tuple[CarModel, tuple, list]] = []
        self._wheels: list[tuple] = []

    def add(self, model: CarModel, color, place: Vector3, axes, opacity: float = 1.0, steer: float = 0.0,
            roll: float = 0.0, lean: float = 0.0, dive: float = 0.0) -> None:
        forward, up, right = axes
        body_right = (right + up * lean).normalize()
        body_forward = (forward + up * dive).normalize()
        body_up = body_right.cross(body_forward)
        instance = placed(place, body_forward, body_up, body_right, color, opacity)
        wheels = self._wheels
        if opacity < 1:
            wheels = []
            self._glassy.append((model, instance, wheels))
        else:
            self._solid.setdefault(model, []).append(instance)
        c, s = math.cos(roll), math.sin(roll)
        for x, z in CarBuilder.WHEELS:
            f, r = forward, right
            if x > 0:
                a, b = math.cos(steer * .45), math.sin(steer * .45)
                f, r = forward * a + right * b, right * a - forward * b
            for side in (-1, 1):
                spot = place + forward * x + right * z * side + up * CarBuilder.WHEEL_RADIUS
                wheels.append(placed(spot, f * c - up * s, f * s + up * c, r, opacity=opacity))

    def _body(self, model: CarModel) -> Mesh:
        if model not in self._bodies:
            self._bodies[model] = Mesh(self._stage, CarBuilder(BODIES[model]).build())
        return self._bodies[model]

    def draw_solid(self) -> None:
        for model, instances in self._solid.items():
            self._body(model).draw_at(flatten(instances))
        self._wheel.draw_at(flatten(self._wheels))

    def draw_glassy(self) -> None:
        for model, instance, wheels in self._glassy:
            body = self._body(model)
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

    def portrait(self, color, model: CarModel, size: tuple[int, int] = (240, 130), turn: float = 38.0):
        """The car seen from the front or, beyond 90 degrees, from behind."""
        angle = math.radians(turn)
        spot = Vector3(math.cos(angle) * 78, 34, math.sin(angle) * 78)
        eye = Eye(spot, (Vector3(0, 3.6, 0) - spot).normalize(), 21 if size[0] / size[1] > 1.6 else 34)

        def draw() -> None:
            self._fleet.clear()
            self._fleet.add(model, color, Vector3(), (Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1)))
            self._fleet.draw_solid()

        return self._stage.portrait(size, eye, (color, model, size, round(turn)), draw)
