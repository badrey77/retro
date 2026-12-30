"""The mine, the shaft, the river, Hollow Creek and the siege. Walls come from the boxes that stop the bullets."""
from __future__ import annotations

import math
from array import array
from random import Random

from pygame import Vector3

from ..game import far_places as far
from .mesh import MeshBuilder
from .stage import HOME, Mesh, Stage, placed
from .town import PLANK, PLANK_DARK, Board, Town, _desert, shaded

ROCK, ROCK_FLOOR, SILVER, IRON = (122, 108, 100), (104, 92, 84), (186, 214, 240), (92, 92, 104)
WHITE, TRIM, WATER, GRASS = (236, 230, 214), (168, 48, 44), (54, 92, 112), (84, 104, 66)
GREY, GREY_DARK, CURTAIN = (134, 124, 112), (92, 84, 78), (150, 30, 40)


def _bump(p: Vector3, size: float, period: float = 0.0) -> Vector3:
    """The same place is always moved in the same way, so that neighbours fit together."""
    z = p.z % period if period else p.z
    a = math.sin(p.x * 12.99 + p.y * 78.23 + z * 37.72) * 43758.5
    b = math.sin(p.x * 39.35 + p.y * 11.13 + z * 83.15) * 24634.6
    c = math.sin(p.x * 73.16 + p.y * 52.24 + z * 9.15) * 17654.3
    return p + Vector3(a % 1.0 - 0.5, b % 1.0 - 0.5, c % 1.0 - 0.5) * size


def rough(m: MeshBuilder, r: Random, low, high, color, cell: float = 1.3, size: float = 0.42, period: float = 0.0, glow: float = 0.0) -> None:
    """A box of rock."""
    low, high = Vector3(low), Vector3(high)
    middle = (low + high) / 2
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        nu, nv = max(1, round((high[u] - low[u]) / cell)), max(1, round((high[v] - low[v]) / cell))
        for end in (low, high):
            def at(i: int, k: int) -> Vector3:
                p = Vector3()
                p[axis], p[u], p[v] = end[axis], low[u] + (high[u] - low[u]) * i / nu, low[v] + (high[v] - low[v]) * k / nv
                return _bump(Vector3(round(p.x, 3), round(p.y, 3), round(p.z, 3)), size, period)
            inside = Vector3(end)
            inside[axis] = middle[axis] + (middle[axis] - end[axis]) * 3
            for i in range(nu):
                for k in range(nv):
                    a, b, c, d = at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)
                    inside[u], inside[v] = a[u], a[v]
                    shade = shaded(color, r.randint(-12, 10))
                    m.face((a, b, c), shade, 0, glow, inside)
                    m.face((a, c, d), shaded(shade, r.randint(-6, 6)), 0, glow, inside)


def _floor(m: MeshBuilder, r: Random, x0: float, x1: float, z0: float, z1: float, color, y: float = 0.0, cell: float = 1.5) -> None:
    nx, nz = max(1, round((x1 - x0) / cell)), max(1, round((z1 - z0) / cell))
    for i in range(nx):
        for k in range(nz):
            a, b, c, d = (x0 + (x1 - x0) * i / nx, y, z0 + (z1 - z0) * k / nz), (x0 + (x1 - x0) * (i + 1) / nx, y, z0 + (z1 - z0) * k / nz), (x0 + (x1 - x0) * (i + 1) / nx, y, z0 + (z1 - z0) * (k + 1) / nz), (x0 + (x1 - x0) * i / nx, y, z0 + (z1 - z0) * (k + 1) / nz)
            m.face((a, b, c, d), shaded(color, r.randint(-8, 8)))


def _rails(m: MeshBuilder, r: Random, x: float, z0: float, z1: float) -> None:
    for i in range(round((z1 - z0) / 0.8)):
        m.box((x - 0.75, 0.0, z0 + i * 0.8), (x + 0.75, 0.05, z0 + i * 0.8 + 0.22), shaded(PLANK_DARK, r.randint(-14, 8)))
    for side in (-0.45, 0.45):
        m.box((x + side - 0.035, 0.05, z0), (x + side + 0.035, 0.14, z1), (134, 132, 140))


def _frame(m: MeshBuilder, r: Random, wide: float, high: float, z: float) -> None:
    """Timber that holds the roof."""
    for x in (-wide, wide):
        m.box((x - 0.13, 0, z - 0.13), (x + 0.13, high, z + 0.13), shaded(PLANK, r.randint(-16, 4)))
    m.box((-wide - 0.3, high - 0.02, z - 0.15), (wide + 0.3, high + 0.26, z + 0.15), shaded(PLANK_DARK, r.randint(-8, 10)))
    for side in (-1, 1):
        m.prism([(side * (wide - 0.1), high - 0.9, z - 0.07), (side * (wide - 0.1), high - 0.7, z - 0.07), (side * (wide - 0.1), high - 0.7, z + 0.07), (side * (wide - 0.1), high - 0.9, z + 0.07)],
                [(side * (wide - 0.9), high - 0.02, z - 0.07), (side * (wide - 0.7), high - 0.02, z - 0.07), (side * (wide - 0.7), high - 0.02, z + 0.07), (side * (wide - 0.9), high - 0.02, z + 0.07)], PLANK_DARK)


def _crystals(m: MeshBuilder, r: Random, place, out, count: int = 5) -> None:
    """Silver that grows out of the rock."""
    place, out = Vector3(place), Vector3(out).normalize()
    for _ in range(count):
        shift = Vector3(r.uniform(-0.26, 0.26), r.uniform(-0.20, 0.26), r.uniform(-0.26, 0.26))
        shift -= out * shift.dot(out)
        way, start = (out + shift * 2.0).normalize(), place + shift - out * 0.25
        long, wide = r.uniform(0.40, 0.75), r.uniform(0.06, 0.11)
        color = shaded(SILVER, r.randint(-26, 14))
        m.cone(start, start + way * long * 0.72, wide, wide * 0.9, color, 0, 6, 0.30)
        m.cone(start + way * long * 0.72, start + way * long, wide * 0.9, 0.0, shaded(color, 20), 0, 6, 0.40)


class Place:
    """What all of them have in common."""

    def __init__(self, stage: Stage) -> None:
        self._stage, self._fixed = stage, []
        self._boards: list[Board] = []

    def _add(self, builder: MeshBuilder) -> Mesh:
        mesh = Mesh(self._stage, builder)
        mesh.place(HOME)
        self._fixed.append(mesh)
        return mesh

    def update(self, dt: float, eye: Vector3) -> None: ...

    def inside(self, eye: Vector3) -> float:
        return 0.0

    def draw(self, time: float, noon: float = 1.0) -> None:
        for mesh in self._fixed:
            mesh.draw()
        for board in self._boards:
            board.draw(self._stage)

    def draw_shadow(self) -> None:
        for mesh in self._fixed[:1]:
            mesh.draw_shadow()

    def draw_air(self, time: float, lamps: list) -> None: ...

    @property
    def flames(self) -> list[tuple[Vector3, float]]:
        """Lights that belong to the place, and how far they reach."""
        return []


class Mine(Place):
    def __init__(self, stage: Stage) -> None:
        super().__init__(stage)
        r, wood, rock = Random(21), MeshBuilder(), MeshBuilder()
        for box in far.MINE_WALLS["rock"]:
            rough(rock, r, box.low, box.high, ROCK)
        for box in far.MINE_WALLS["pillar"]:
            rough(rock, r, box.low, box.high, shaded(ROCK, 8), 0.8, 0.5)
        _floor(rock, r, -5.4, 5.4, 10, 34.4, ROCK_FLOOR)
        _floor(rock, r, -12.6, 12.6, -30.6, 10, ROCK_FLOOR)
        _floor(rock, r, -3.6, 3.6, -47, -30.6, ROCK_FLOOR)
        _rails(wood, r, 0.0, -46, 34)
        for z in (31.5, 27.0, 21.4, 14.2, 10.6):
            _frame(wood, r, 2.15, 2.85, z)
        for z in (-31.0, -36.0, -41.0):
            _frame(wood, r, 2.7, 4.2, z)
        for box in far.MINE_WALLS["ledge"]:
            (x0, y0, z0), (x1, y1, z1) = box.low, box.high
            for i in range(round((z1 - z0) / 0.5)):
                wood.box((x0, y0 + 0.1, z0 + i * 0.5 + 0.02), (x1, y1, z0 + i * 0.5 + 0.48), shaded(PLANK, r.randint(-16, 6)))
            edge = x1 - 0.2 if x0 < 0 else x0 + 0.2
            for k in range(4):
                z = z0 + 0.3 + (z1 - z0 - 0.6) * k / 3
                wood.box((edge - 0.13, 0, z - 0.13), (edge + 0.13, y0 + 0.1, z + 0.13), PLANK_DARK)
        for _ in range(26):         # stone that hangs from the roof, and stones on the ground
            x, z, long = r.uniform(-10.5, 10.5), r.uniform(-28, 8), r.uniform(0.5, 1.9)
            rock.cone((x, far.CAVE_HIGH + 0.2, z), (x, far.CAVE_HIGH - long, z), r.uniform(0.2, 0.45), 0.0, shaded(ROCK, r.randint(-20, 0)), 0, 7)
        for _ in range(60):
            x, z = r.uniform(3.4, 11.4) * r.choice((-1, 1)), r.uniform(-29, 9)
            rock.blob((x, 0, z), r.uniform(0.08, 0.42), shaded(ROCK, r.randint(-16, 14)), detail=0, squash=0.7)
        for place, out in (((-11.8, 5.2, -9), (1, 0, 0)), ((-11.8, 1.4, 2), (1, 0.3, 0)), ((11.8, 6.0, -3), (-1, 0, 0)), ((11.8, 1.2, -4), (-1, 0.3, 0)), ((-6.5, 6.4, -29.8), (0, 0, 1)), ((7.4, 3.2, -29.8), (0, 0, 1)), ((-7.6, 1.0, -29.8), (0, 0.3, 1)),
                           ((-2.4, 1.5, 28.8), (1, 0, 0)), ((2.4, 2.1, 25.0), (-1, 0, 0)), ((-4.6, 1.2, 22.9), (1, 0, 0)), ((2.4, 0.9, 13.0), (-1, 0, 0)), ((-5.2, 5.0, -13.8), (0, 0, 1)), ((5.8, 4.0, -9.4), (0, 0, 1)), ((-2.4, 1.0, 12.6), (1, 0, 0))):
            _crystals(rock, r, place, out, 6)
        self._add(wood)
        self._add(rock)


class Shaft(Place):
    """Twenty-four metres of tunnel, again and again."""
    LONG = 24.0

    def __init__(self, stage: Stage) -> None:
        super().__init__(stage)
        r, m = Random(22), MeshBuilder()
        w, h, half = far.SHAFT, far.SHAFT_HIGH, self.LONG / 2
        for side in (-1, 1):
            self._wall(m, r, lambda i, k, s=side: Vector3(s * w, h * i / 4, -half + k * 1.5), 4, Vector3(side * 40, 2, 0))
        self._wall(m, r, lambda i, k: Vector3(-w + 2 * w * i / 8, h, -half + k * 1.5), 8, Vector3(0, 40, 0))
        _floor(m, r, -w - 0.8, w + 0.8, -half, half, ROCK_FLOOR)
        for x in far.TRACKS:
            _rails(m, r, x, -half, half)
        for z in (-9.0, -3.0, 3.0, 9.0):
            _frame(m, r, w - 0.35, h - 0.5, z)
        for i, z in enumerate((-9.0, 3.0)):
            x = 1.5 if i else -1.5
            m.cone((x, h - 0.55, z), (x, h - 0.85, z), 0.012, 0.012, IRON, 0, 4)
            m.cone((x, h - 1.10, z), (x, h - 0.88, z), 0.09, 0.09, (255, 206, 120), 0, 8, 1.0)
            m.cone((x, h - 0.88, z), (x, h - 0.78, z), 0.15, 0.04, IRON, 0, 8)
        for z, side in ((-6, 1), (1, -1), (7, 1)):
            _crystals(m, r, (side * w, r.uniform(0.8, 2.6), z), (-side, 0, 0), 7)
        own = MeshBuilder()
        _cart(own)
        self._tunnel, self._own, self._gone = Mesh(stage, m), Mesh(stage, own), 0.0
        self._own.place(array("f", placed((0, 0, 0.15), (0, 0, -1), (0, 1, 0), (1, 0, 0))))

    def _wall(self, m: MeshBuilder, r: Random, at, count: int, outside: Vector3) -> None:
        for i in range(count):
            for k in range(round(self.LONG / 1.5)):
                p = [_bump(at(a, b), 0.45, self.LONG) for a, b in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))]
                m.face(p[:3], shaded(ROCK, r.randint(-14, 10)), 0, 0, outside)
                m.face((p[0], p[2], p[3]), shaded(ROCK, r.randint(-14, 10)), 0, 0, outside)

    def update(self, dt: float, eye: Vector3) -> None:
        self._gone += 15.0 * dt

    def draw(self, time: float, noon: float = 1.0) -> None:
        shift = self._gone % self.LONG
        self._tunnel.place(array("f", [v for k in range(-4, 2) for v in placed((0, 0, k * self.LONG + shift))]))
        self._tunnel.draw()
        self._own.draw()

    def draw_shadow(self) -> None:
        self._own.draw_shadow()

    @property
    def flames(self) -> list[tuple[Vector3, float]]:
        shift = self._gone % self.LONG
        return [(Vector3(x, 3.2, z), 9.5) for k in range(1, -3, -1) for x, at in ((1.5, 3.0), (-1.5, -9.0)) if -32 < (z := at + shift + k * self.LONG) < 9]


def _cart(m: MeshBuilder) -> None:
    """Runs along x."""
    c = (104, 98, 104)
    for a, b in (((-0.95, 0.35, -0.62), (0.95, 0.42, 0.62)), ((-0.95, 0.42, -0.70), (0.95, 1.06, -0.62)), ((-0.95, 0.42, 0.62), (0.95, 1.06, 0.70)), ((-0.95, 0.42, -0.70), (-0.87, 1.06, 0.70)), ((0.87, 0.42, -0.70), (0.95, 1.06, 0.70))):
        m.box(a, b, c)
    for y in (0.44, 0.98):
        m.box((-0.98, y, -0.74), (0.98, y + 0.08, -0.69), (66, 62, 70))
        m.box((-0.98, y, 0.69), (0.98, y + 0.08, 0.74), (66, 62, 70))
        m.box((0.94, y, -0.74), (0.99, y + 0.08, 0.74), (66, 62, 70))
        m.box((-0.99, y, -0.74), (-0.94, y + 0.08, 0.74), (66, 62, 70))
    for x in (-0.55, 0.55):
        for z in (-0.45, 0.45):
            m.cone((x, 0.25, z - 0.05), (x, 0.25, z + 0.05), 0.24, 0.24, (58, 56, 64), 0, 12)


def _boat(m: MeshBuilder) -> None:
    """A long, narrow boat along x."""
    wood, n = (134, 84, 50), 8
    for side in (-1, 1):
        for i in range(n):
            a, b = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
            w = lambda t: 0.42 * (1 - abs(t) ** 2.4)
            for (x0, w0), (x1, w1) in (((a * 1.9, w(a)), (b * 1.9, w(b))),):
                up0, up1 = 0.34 + 0.22 * abs(a) ** 3, 0.34 + 0.22 * abs(b) ** 3
                m.face([(x0, -0.05, side * w0 * 0.6), (x1, -0.05, side * w1 * 0.6), (x1, up1, side * w1), (x0, up0, side * w0)], shaded(wood, 8 * (i % 2)), inside=(0, 0.2, -side))
                m.face([(x0, up0, side * (w0 - 0.05)), (x1, up1, side * (w1 - 0.05)), (x1, up1 + 0.03, side * (w1 + 0.02)), (x0, up0 + 0.03, side * (w0 + 0.02))], (92, 56, 36))
    m.box((-1.4, 0.0, -0.26), (1.4, 0.05, 0.26), shaded(wood, -26))


class River(Place):
    LONG = 160.0

    def __init__(self, stage: Stage) -> None:
        super().__init__(stage)
        r, near, land = Random(23), MeshBuilder(), MeshBuilder()
        self._boat(near, r)
        self._raft(near, r)
        water, streaks, bank, wheel, tree = (MeshBuilder() for _ in range(5))
        water.box((-400, -0.6, -400), (400, 0.0, 400), WATER)
        for _ in range(260):
            x, z, w, long = r.uniform(-34, 34), r.uniform(-20, 20), r.uniform(0.02, 0.07), r.uniform(0.5, 2.6)
            streaks.face([(x - w, 0.012, z), (x, 0.012, z - long / 2), (x + w, 0.012, z), (x, 0.012, z + long / 2)], r.choice(((226, 178, 140), (120, 150, 164), (84, 122, 140))), 0, 0.25)
        for side in (-1, 1):
            for i in range(8):
                z0, z1 = -20 + i * 5, -15 + i * 5
                bank.face([(side * 36, -0.1, z0), (side * 40, 1.0, z0), (side * 40, 1.0, z1), (side * 36, -0.1, z1)], shaded((150, 122, 88), r.randint(-8, 8)))
                bank.face([(side * 40, 1.0, z0), (side * 300, 9.0, z0), (side * 300, 9.0, z1), (side * 40, 1.0, z1)], shaded(GRASS, r.randint(-8, 8)))
        for y, size in ((2.4, 1.5), (3.6, 1.9), (4.8, 1.4)):
            for k in range(4):
                tree.blob((r.uniform(-1.2, 1.2), y, r.uniform(-1.2, 1.2)), size, shaded((64, 88, 56), r.randint(-14, 14)), squash=0.7)
        tree.cone((0, 0, 0), (0, 3.4, 0), 0.32, 0.18, PLANK_DARK, 0, 7)
        for i in range(12):         # the paddles
            a = i * math.tau / 12
            c, s = math.cos(a), math.sin(a)
            wheel.prism([(-3.1, 1.85 * c - 0.03 * s, 1.85 * s + 0.03 * c), (3.1, 1.85 * c - 0.03 * s, 1.85 * s + 0.03 * c), (3.1, 1.85 * c + 0.03 * s, 1.85 * s - 0.03 * c), (-3.1, 1.85 * c + 0.03 * s, 1.85 * s - 0.03 * c)],
                        [(-3.1, 1.35 * c - 0.03 * s, 1.35 * s + 0.03 * c), (3.1, 1.35 * c - 0.03 * s, 1.35 * s + 0.03 * c), (3.1, 1.35 * c + 0.03 * s, 1.35 * s - 0.03 * c), (-3.1, 1.35 * c + 0.03 * s, 1.35 * s - 0.03 * c)], TRIM)
            for x in (-2.9, -1.0, 1.0, 2.9):
                b = a + math.tau / 12
                wheel.cone((x, 0, 0), (x, 1.8 * c, 1.8 * s), 0.05, 0.05, (120, 40, 36), 0, 4)
                wheel.cone((x, 1.72 * c, 1.72 * s), (x, 1.72 * math.cos(b), 1.72 * math.sin(b)), 0.05, 0.05, WHITE, 0, 4)
        wheel.cone((-3.4, 0, 0), (3.4, 0, 0), 0.12, 0.12, IRON, 0, 8)
        self._add(near)
        self._water, self._streaks, self._bank, self._wheel, self._tree = (Mesh(stage, m) for m in (water, streaks, bank, wheel, tree))
        self._water.place(HOME)
        self._trees = [(r.uniform(42, 86) * r.choice((-1, 1)), r.uniform(0, self.LONG * 2), r.uniform(0.9, 1.9)) for _ in range(70)]
        self._gone = 0.0
        self._boards = [Board(stage, "RIVER QUEEN", Vector3(-3.0, 3.36, -11.96), Vector3(6.0, 0, 0), 0.62, (236, 200, 110), (*TRIM, 255))]

    def _boat(self, m: MeshBuilder, r: Random) -> None:
        d, u, w = far.DECK, far.UPPER, far.BOAT
        for x, z in ((-1.5, -21.5), (-0.95, -22.8), (0.0, -23.3), (0.95, -22.8), (1.5, -21.5)):         # stools
            m.cone((x, d + 0.36, z), (x, d + 0.42, z), 0.22, 0.22, (120, 44, 46), 0, 12)
            m.cone((x, d, z), (x, d + 0.36, z), 0.16, 0.06, PLANK_DARK, 0, 8)
        for box in far.RIVER_WALLS["hull"]:
            m.box(box.low, (box.high[0], d - 0.04, box.high[2]), WHITE)
            m.box((-w - 0.06, d - 0.22, -46), (w + 0.06, d - 0.02, -10), TRIM)
        m.prism([(-w, -0.3, -46), (w, -0.3, -46), (0, -0.3, -53)], [(-w, d, -46), (w, d, -46), (0, d + 0.5, -54)], WHITE)
        for i in range(72):
            z = -46 + i * 0.5
            m.box((-w, d - 0.04, z + 0.01), (w, d, z + 0.49), shaded(PLANK, r.randint(-10, 8)))
            if -43 <= z < -12:
                m.box((-w, 4.0, z), (w, u - 0.03, z + 0.5), WHITE)
                m.box((-w, u - 0.03, z + 0.01), (w, u, z + 0.49), shaded(PLANK, r.randint(-10, 8)))
        m.box((-0.9, d, -40), (0.9, d + 0.012, -14.2), (150, 40, 46))         # a carpet
        for x in (-0.86, 0.80):
            m.box((x, d, -40), (x + 0.06, d + 0.018, -14.2), (226, 184, 80))
        for box in far.RIVER_WALLS["wall"]:
            m.box(box.low, box.high, WHITE)
            if box.high[1] <= 2.0:                # panels below the windows
                (x0, y0, z0), (x1, y1, z1) = box.low, box.high
                m.box((x0 - 0.03, y1 - 0.08, z0), (x1 + 0.03, y1, z1), TRIM)
        for s in (-1, 1):
            for z in [-14.0 - i * 1.9 for i in range(14)]:
                if not -27 < z < -25.4:
                    m.box((s * 3.2 - 0.09, 2.0, z - 0.06), (s * 3.2 + 0.09, 3.3, z + 0.06), WHITE)
            for i in range(17):                   # posts and rails outside
                z = -12.3 - i * 1.9
                m.cone((s * (w - 0.15), d, z), (s * (w - 0.15), 4.0, z), 0.05, 0.05, WHITE, 0, 6)
                m.cone((s * (w - 0.1), u, z), (s * (w - 0.1), u + 0.85, z), 0.035, 0.035, WHITE, 0, 6)
            m.box((s * (w - 0.1) - 0.04, u + 0.82, -42.8), (s * (w - 0.1) + 0.04, u + 0.90, -12.2), TRIM)
            m.box((s * (w - 0.1) - 0.02, u + 0.42, -42.8), (s * (w - 0.1) + 0.02, u + 0.47, -12.2), WHITE)
            for k in range(3):                    # bars along the walls inside
                m.box((s * 3.0 - 0.06, 2.0, -16 - k * 7.5), (s * 3.0 + 0.06, 2.9, -15.2 - k * 7.5), (70, 44, 34))
                m.box((s * 2.96 - 0.05, 2.08, -15.92 - k * 7.5), (s * 2.96 + 0.05, 2.82, -15.28 - k * 7.5), (226, 200, 130), 0, 0.25)
        for x in (-4.0, 4.0):
            m.cone((x, u, -12.2), (x, u + 0.9, -12.2), 0.05, 0.05, WHITE, 0, 6)
        for box in far.RIVER_WALLS["cabin"]:
            m.box(box.low, box.high, WHITE)
            m.box((-2.0, 6.9, -39.3), (2.0, 7.05, -35.7), TRIM)
            m.box((-1.2, 5.4, -36.02), (1.2, 6.4, -35.96), (255, 222, 150), 0, 0.7)
            for x in (-0.4, 0.36):
                m.box((x, 5.4, -36.0), (x + 0.05, 6.4, -35.93), WHITE)
        for x in (-3.0, 3.0):
            m.cone((x, u, -31), (x, 10.4, -31), 0.38, 0.38, (40, 38, 44), 0, 14)
            m.cone((x, 10.4, -31), (x, 11.0, -31), 0.40, 0.72, (40, 38, 44), 0, 14)
            for y in (6.2, 8.4):
                m.cone((x, y, -31), (x, y + 0.14, -31), 0.42, 0.42, TRIM, 0, 14)
        for x in (-3.35, 3.35):                   # what holds the wheel
            m.box((x - 0.08, 1.3, -10.2), (x + 0.08, 1.9, -7.3), WHITE)

    @staticmethod
    def _raft(m: MeshBuilder, r: Random) -> None:
        for i in range(9):
            x = 1.45 + i * 0.44
            m.cone((x, 0.10, 8.4 + r.uniform(-0.15, 0.15)), (x, 0.10, 13.6 + r.uniform(-0.15, 0.15)), 0.21, 0.21, shaded(PLANK_DARK, r.randint(-8, 14)), 0, 8)
        for z in (9.3, 12.6):
            m.box((1.2, 0.26, z), (5.2, 0.34, z + 0.18), PLANK)

    def update(self, dt: float, eye: Vector3) -> None:
        self._gone += 5.0 * dt

    def inside(self, eye: Vector3) -> float:
        return 0.9 if abs(eye.x) < 3.2 and -40 < eye.z < -14 and 1 < eye.y < 4 else 0.0

    def draw(self, time: float, noon: float = 1.0) -> None:
        super().draw(time)
        shift = self._gone % 40
        run = array("f", [v for k in range(-3, 3) for v in placed((0, 0, k * 40 + shift))])
        self._streaks.place(run)
        self._bank.place(array("f", [v for k in range(-6, 6) for v in placed((0, 0, k * 40 + shift))]))
        a = -self._gone / 1.6
        c, s = math.cos(a), math.sin(a)
        self._wheel.place(array("f", placed((0, 1.75, -7.5), (1, 0, 0), (0, c, s), (0, -s, c))))
        long = self.LONG * 2
        self._tree.place(array("f", [v for x, z, size in self._trees for v in placed((x, 1.0 + (abs(x) - 40) * 0.03, (z + self._gone) % long - long / 2), (size, 0, 0), (0, size, 0), (0, 0, size))]))
        for mesh in (self._water, self._streaks, self._bank, self._wheel, self._tree):
            mesh.draw()

    def draw_shadow(self) -> None:
        super().draw_shadow()
        self._wheel.draw_shadow()


class Ghost(Place):
    def __init__(self, stage: Stage) -> None:
        super().__init__(stage)
        r, near, ground = Random(24), MeshBuilder(), MeshBuilder()
        _desert(ground, r, lambda x, z: not (-46 < x < -16 and 0 < z < 32))
        for box in far.GHOST_WALLS["ruin"]:
            self._ruin(near, r, box)
        self._graveyard(near, r)
        self._theatre(near, r)
        self._add(near)
        self._add(ground)
        streak = MeshBuilder()
        streak.box((-0.5, -0.012, -0.012), (0.5, 0.012, 0.012), (255, 255, 255), 1, 0.7)
        drop = MeshBuilder()
        drop.box((-0.006, -0.5, -0.006), (0.006, 0.5, 0.006), (190, 204, 230), 1, 0.6)
        self._streak, self._drop, self._eye = Mesh(stage, streak), Mesh(stage, drop), Vector3()
        self._grains = [(r.random(), r.random(), r.random(), r.uniform(0.7, 1.4)) for _ in range(420)]
        self.weather = ""
        self._boards = [Board(stage, "PALACE THEATRE", Vector3(-4.6, 4.3, -7.86), Vector3(9.2, 0, 0), 1.3, (214, 186, 120), (74, 34, 38, 255)), Board(stage, "HOLLOW CREEK HOTEL", Vector3(-6.94, 2.75, 21.0), Vector3(0, 0, -7.4), 0.8, (180, 168, 146), (72, 64, 60, 255))]

    @staticmethod
    def _ruin(m: MeshBuilder, r: Random, box) -> None:
        """Boards are missing, the roof is gone."""
        (x0, _, z0), (x1, high, z1) = box.low, box.high
        front = x1 if x1 < 0 else x0
        side = 1 if x1 < 0 else -1
        m.box((x0 + 0.1, 0, z0 + 0.1), (x1 - 0.1, high - 0.9, z1 - 0.1), (50, 44, 42))
        for i in range(round((z1 - z0) / 0.4)):
            z, top = z0 + i * 0.4, high - r.choice((0, 0, 0.1, 0.3, 0.9))
            low = r.choice((0, 0, 0, 0, 0.0, 0.7))
            a, b = sorted((front, front - side * 0.12))
            m.box((a, low, z + 0.015), (b, top, z + 0.385), shaded(GREY, r.randint(-16, 10)))
        for z in (z0, z1 - 0.12):
            for i in range(round((x1 - x0) / 0.5)):
                m.box((x0 + i * 0.5 + 0.015, 0, z), (x0 + i * 0.5 + 0.485, high - r.choice((0, 0.1, 0.4, 1.0)), z + 0.12), shaded(GREY_DARK, r.randint(-8, 12)))
        for k in range(2):          # windows, nailed up
            z = z0 + (z1 - z0) * (0.28 + 0.46 * k)
            a, b = sorted((front + side * 0.02, front - side * 0.03))
            m.box((a, 1.1, z - 0.6), (b, 2.3, z + 0.6), (34, 30, 32))
            for q in range(3):
                y, t = 1.2 + q * 0.38, r.uniform(-0.12, 0.12)
                a, b = sorted((front + side * 0.02, front + side * 0.07))
                m.prism([(a, y + t, z - 0.75), (b, y + t, z - 0.75), (b, y - t, z + 0.75), (a, y - t, z + 0.75)], [(a, y + t + 0.16, z - 0.75), (b, y + t + 0.16, z - 0.75), (b, y - t + 0.16, z + 0.75), (a, y - t + 0.16, z + 0.75)], shaded(GREY, r.randint(-22, 0)))

    @staticmethod
    def _graveyard(m: MeshBuilder, r: Random) -> None:
        for i in range(8):
            for k in range(6):
                x, z = -42 + i * 3, 4 + k * 4
                m.face([(x, 0.012, z), (x + 3, 0.012, z), (x + 3, 0.012, z + 4), (x, 0.012, z + 4)], shaded((112, 108, 92), r.randint(-8, 8)))
        for x, z in far.GRAVES:
            m.box((x - 2.1, 0.0, z - 0.42), (x - 0.2, 0.16, z + 0.42), (92, 78, 66), narrower=0.14)
        for i in range(46):         # the fence
            t = i / 46
            for a, b in (((-42 + 24 * t, 3.6), (-42 + 24 * (t + 1 / 46), 3.6)), ((-42 + 24 * t, 28.4), (-42 + 24 * (t + 1 / 46), 28.4)), ((-42.2, 3.6 + 24.8 * t), (-42.2, 3.6 + 24.8 * (t + 1 / 46)))):
                m.cone((a[0], 0, a[1]), (a[0], 1.35, a[1]), 0.02, 0.02, (44, 44, 52), 0, 4)
                m.cone((a[0], 1.35, a[1]), (a[0], 1.52, a[1]), 0.045, 0.0, (44, 44, 52), 0, 4)
                m.cone((a[0], 1.15, a[1]), (b[0], 1.15, b[1]), 0.018, 0.018, (44, 44, 52), 0, 4)
        for box in far.GHOST_WALLS["crypt"]:
            (x0, _, z0), (x1, high, z1) = box.low, box.high
            m.box(box.low, box.high, (126, 124, 130))
            m.box((x0 - 0.2, high, z0 - 0.2), (x1 + 0.25, high + 0.25, z1 + 0.25), (104, 102, 110))
            m.prism([(x0, high + 0.25, z0), (x1, high + 0.25, z0), (x1, high + 0.25, z1), (x0, high + 0.25, z1)], [(x0, high + 1.5, 14.45), (x1, high + 1.5, 14.45), (x1, high + 1.5, 14.55), (x0, high + 1.5, 14.55)], (112, 110, 118))
            m.box((x1 - 0.02, 0, 13.7), (x1 + 0.05, 2.3, 15.3), (40, 40, 48))
            for z in (11.3, 13.3, 15.6, 17.5):
                m.cone((x1 + 0.12, 0, z), (x1 + 0.12, high, z), 0.13, 0.11, (146, 144, 150), 0, 10)
        for x, z, high in ((-24.6, 24.6, 5.2), (-38.6, 24.0, 6.4), (-37.4, 6.2, 5.0), (-22.6, 5.6, 4.4)):      # dead trees
            m.cone((x, 0, z), (x + 0.2, high * 0.6, z), 0.24, 0.13, (62, 54, 52), 0, 7)
            for i in range(7):
                a, y = i * 2.4, high * (0.35 + 0.045 * i)
                end = Vector3(x + math.cos(a) * high * 0.33, y + high * 0.26, z + math.sin(a) * high * 0.33)
                m.cone((x + 0.1, y, z), end, 0.07, 0.03, (62, 54, 52), 0, 5)
                m.cone(end, end + Vector3(math.cos(a + 0.9) * 0.6, 0.5, math.sin(a + 0.9) * 0.6), 0.03, 0.008, (62, 54, 52), 0, 4)

    @staticmethod
    def _theatre(m: MeshBuilder, r: Random) -> None:
        t, s = far.THEATRE, far.STAGE
        for box in far.GHOST_WALLS["theatre"]:
            m.box(box.low, box.high, (112, 72, 66))
        for i in range(24):
            x = -t + i * 0.75
            if not -1.35 < x < 1.3:
                m.box((x + 0.02, 0, -7.99), (x + 0.73, 7.6, -7.93), shaded((122, 84, 76), r.randint(-10, 8)))
        m.box((-1.5, 2.9, -7.96), (1.5, 3.15, -7.86), (204, 176, 112))
        for x in (-1.5, 1.32):
            m.box((x, 0, -7.96), (x + 0.18, 2.95, -7.86), (204, 176, 112))
        for i in range(24):
            m.box((-t, 0.0, -22 + i * 0.6), (t, 0.02, -21.42 + i * 0.6), shaded((104, 72, 54), r.randint(-8, 8)))
        for row in range(3):       # benches
            z = -13.2 - row * 2.4
            for a, b in ((-7.6, -1.6), (1.6, 7.6)):
                m.box((a, 0.36, z), (b, 0.44, z + 0.45), (112, 46, 48))
                m.box((a, 0.44, z + 0.40), (b, 0.92, z + 0.48), (112, 46, 48))
                for x in (a + 0.1, b - 0.2):
                    m.box((x, 0, z + 0.05), (x + 0.1, 0.4, z + 0.4), PLANK_DARK)
        for i in range(36):
            m.box((-t + i * 0.5 + 0.01, s - 0.03, -32), (-t + i * 0.5 + 0.49, s + 0.004, -22), shaded((156, 108, 70), r.randint(-10, 8)))
        m.box((-t, 0, -22.02), (t, s - 0.02, -21.94), (134, 60, 52))
        for i in range(13):        # lights at the edge of the stage
            m.cone((-6 + i, s, -22.1), (-6 + i, s + 0.12, -22.1), 0.07, 0.09, (255, 214, 130), 0, 8, 0.9)
        for i in range(60):        # the curtain at the back, and pulled aside in front
            x = -t + i * 0.3
            m.box((x, s, -31.9), (x + 0.3, 7.2, -31.7 - 0.12 * (i % 2)), shaded(CURTAIN, -26 if i % 2 else -10))
        for side in (-1, 1):
            for i in range(7):
                x = side * (t - 0.15 - i * 0.28)
                m.box((x - 0.14, s, -22.5 - 0.10 * (i % 2)), (x + 0.14, 7.2, -22.3), shaded(CURTAIN, -18 if i % 2 else 8))
        for i in range(30):
            x = -t + i * 0.6
            m.box((x, 6.0 + 0.10 * (i % 2), -22.5), (x + 0.6, 7.3, -22.25), shaded(CURTAIN, -10 if i % 2 else 12))
            m.box((x, 5.95 + 0.10 * (i % 2), -22.5), (x + 0.6, 6.05 + 0.10 * (i % 2), -22.23), (226, 184, 80))

    def update(self, dt: float, eye: Vector3) -> None:
        self._eye = eye

    @property
    def flames(self) -> list[tuple[Vector3, float]]:
        return [(Vector3(x, 1.5, -21.2), 6.0) for x in (-5.6, -2.8, 0.0, 2.8, 5.6)] if self._eye.z < 6 and self._eye.x > -9 else []

    def draw_air(self, time: float, lamps: list) -> None:
        """Sand or rain around the camera."""
        e, data = self._eye, array("f")
        if self.weather == "sand":
            for a, b, c, pace in self._grains:
                x, y, z = (a * 24 + time * 13 * pace) % 24 - 12, b * 5.0, -c * 19 + 1
                data.extend(placed((e.x + x, max(0.1, e.y - 2 + y + 0.2 * math.sin(time * 3 + a * 40)), e.z + z), (0.65 * pace, 0.05, 0), color=(238, 208, 154), opacity=0.42))
            self._streak.draw_at(data)
        elif self.weather == "storm" and e.x < -9:
            for a, b, c, pace in self._grains:
                data.extend(placed((e.x + a * 24 - 14, (b * 9 - time * 13 * pace) % 9, e.z + c * 18 - 9), (1, 0, 0), (0.05, 0.75, 0), opacity=0.35))
            self._drop.draw_at(data)


class Siege:
    """Redwater again: the same houses."""

    def __init__(self, stage: Stage) -> None:
        if "town" not in stage.sets:
            stage.sets["town"] = Town(stage)
        self._town = stage.sets["town"]

    def __getattr__(self, name: str):
        return getattr(self._town, name)
