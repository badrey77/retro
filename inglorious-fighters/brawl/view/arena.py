"""A place to fight: the ring, what stands around it, its light and its weather."""
from __future__ import annotations

import math
from array import array
from random import Random

from ..config import RING_HEIGHT
from ..places import TEMPLE, Place
from .light import Light
from .mesh import MeshBuilder
from .stage import HOME, Mesh, Stage, placed

STONE, STONE_DARK, WOOD = (176, 160, 150), (128, 116, 114), (112, 62, 46)
EDGE, GATE, ROOF = (176, 52, 44), (196, 58, 44), (62, 60, 78)
GROUND = -RING_HEIGHT


def at(angle: float, distance: float, aside: float = 0.0) -> tuple[float, float]:
    return distance * math.cos(angle) - aside * math.sin(angle), distance * math.sin(angle) + aside * math.cos(angle)


class Spot:
    """Builds at a place around the ring: x leads away from its middle, z to the side."""

    def __init__(self, m: MeshBuilder, angle: float, distance: float, y: float = GROUND, turn: float = 0.0) -> None:
        self.m, self._x, self._z = m, *at(angle, distance)
        self._y, self._cos, self._sin = y, math.cos(angle + turn), math.sin(angle + turn)

    def __call__(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        return self._x + x * self._cos - z * self._sin, self._y + y, self._z + x * self._sin + z * self._cos

    def box(self, low, high, color, glow: float = 0.0, narrower: float = 0.0) -> None:
        (x0, y0, z0), (x1, y1, z1), n = low, high, narrower
        self.m.prism([self(x0, y0, z0), self(x1, y0, z0), self(x1, y0, z1), self(x0, y0, z1)],
                     [self(x0 + n, y1, z0 + n), self(x1 - n, y1, z0 + n), self(x1 - n, y1, z1 - n), self(x0 + n, y1, z1 - n)], color, 0, glow)

    def cone(self, foot, top, radius: float, end: float, color, sides: int = 7, glow: float = 0.0) -> None:
        self.m.cone(self(*foot), self(*top), radius, end, color, 0, sides, glow)

    def blob(self, centre, radius: float, color, detail: int = 1, squash: float = 1.0, glow: float = 0.0) -> None:
        self.m.blob(self(*centre), radius, color, 0, glow, detail, squash)

    def front(self, z0: float, y0: float, z1: float, y1: float, x: float, color, glow: float = 0.0) -> None:
        """A flat piece that faces the ring."""
        self.m.face([self(x, y0, z0), self(x, y0, z1), self(x, y1, z1), self(x, y1, z0)], color, 0, glow, inside=self(x + 1, y0, z0))


def shaded(color, by: int) -> tuple:
    return tuple(max(0, min(255, c + by)) for c in color)


class Weather:
    """Small flat things that fall for ever: where each of them is follows from the time alone."""

    def __init__(self, stage: Stage, colors: tuple, count: int, size: float, falls: float, drift: float, glow: float = 0.25) -> None:
        bit = MeshBuilder()
        bit.face([(-1, 0, 0), (0, 0, -0.7), (1, 0, 0), (0, 0, 0.7)], (255, 255, 255), 1, glow)
        self._mesh, r = Mesh(stage, bit), Random(8)
        self._bits = [(r.uniform(-9, 9), r.uniform(0, 5.4), r.uniform(-9, 9), falls * r.uniform(0.7, 1.3), size * r.uniform(0.7, 1.3), r.uniform(0, math.tau), r.choice(colors)) for _ in range(count)]
        self._drift = drift

    def draw(self, time: float) -> None:
        data = array("f")
        for x, high, z, falls, size, phase, color in self._bits:
            y = (high - time * falls) % 5.4 - 0.7
            a, b = time * 1.7 + phase, math.sin(time * 1.3 + phase)
            c, s = math.cos(a) * size, math.sin(a) * size
            across = (x + time * self._drift + b * 0.25 + 9) % 18 - 9
            data.extend(placed((across, y, z + math.cos(time + phase) * 0.2), (c, s * 0.6, s), (0, 1, 0), (-s, b * size, c), color))
        self._mesh.draw_at(data)


class Arena:
    TILES = (222, 206, 178), (208, 190, 160)
    BORDER, CIRCLE, SIDE, FOOT = EDGE, EDGE, STONE, STONE_DARK
    TILES_ACROSS = 10
    light = Light()

    def __init__(self, stage: Stage, place: Place = TEMPLE) -> None:
        self.stage, self.place, self.ring = stage, place, place.ring
        near, far = MeshBuilder(), MeshBuilder()
        self._ring(near)
        self.build(near, far)
        self._near, self._far = Mesh(stage, near), Mesh(stage, far)
        self._near.place(HOME)
        self._far.place(HOME)
        self.weather: Weather | None = None
        self.furnish()

    def build(self, near: MeshBuilder, far: MeshBuilder) -> None:
        """What stands still. Only the near things throw shadows."""
        raise NotImplementedError

    def furnish(self) -> None:
        """What moves."""

    def excite(self, strength: float) -> None:
        """Something happened in the ring."""

    def draw(self, time: float) -> None:
        self._near.draw()
        self._far.draw()
        self.draw_moving(time)
        if self.weather:
            self.weather.draw(time)

    def draw_moving(self, time: float) -> None:
        pass

    def draw_shadow(self) -> None:
        self._near.draw_shadow()

    def _ring(self, m: MeshBuilder) -> None:
        n, ring = self.TILES_ACROSS, self.ring
        inner = ring - 0.45
        size = 2 * inner / n
        for i in range(n):
            for k in range(n):
                x, z = -inner + i * size, -inner + k * size
                m.face([(x, 0, z), (x + size, 0, z), (x + size, 0, z + size), (x, 0, z + size)], self.tile(i, k))
        self._border(m, inner)
        m.box((-ring, GROUND, -ring), (ring, -0.003, ring), self.SIDE)
        m.box((-ring - 0.10, GROUND, -ring - 0.10), (ring + 0.10, GROUND + 0.20, ring + 0.10), self.FOOT)
        for start, radius, color in ((0, 1.25, self.CIRCLE), (0.001, 1.10, self.TILES[0])):    # the circle in the middle
            m.disc(color, sides=28, centre=(0, 0.002 + start, 0), radius=radius)

    def tile(self, i: int, k: int) -> tuple:
        return self.TILES[(i + k) % 2]

    def _border(self, m: MeshBuilder, inner: float) -> None:
        ring = self.ring
        for a, b in (((-ring, -ring), (ring, -inner)), ((-ring, inner), (ring, ring)), ((-ring, -inner), (-inner, inner)), ((inner, -inner), (ring, inner))):
            m.face([(a[0], 0, a[1]), (b[0], 0, a[1]), (b[0], 0, b[1]), (a[0], 0, b[1])], self.BORDER)

    @staticmethod
    def _peaks(m: MeshBuilder, r: Random, rows: tuple, snow: float = 0.0, sides: int = 7) -> None:
        """Mountains all around. A row is distance, height, number and colour; snow is the share of a mountain that is white."""
        for distance, high, count, color in rows:
            for i in range(count):
                angle = (i + r.uniform(-0.3, 0.3)) * math.tau / count
                x, z = at(angle, distance)
                h, w, tone = high * r.uniform(0.55, 1.15), distance * r.uniform(0.24, 0.36), shaded(color, r.randint(-8, 8))
                peak, middle = (x + r.uniform(-0.2, 0.2) * w, h, z + r.uniform(-0.2, 0.2) * w), (x, -40, z)
                base = [(x + w * r.uniform(0.8, 1.15) * math.cos(a), -20, z + w * r.uniform(0.8, 1.15) * math.sin(a)) for a in (k * math.tau / sides for k in range(sides))]
                for p, q in zip(base, base[1:] + base[:1]):
                    m.face([p, q, peak], tone, inside=middle)
                    if snow:
                        s = snow * r.uniform(0.8, 1.2)
                        cap = [tuple(peak[j] + (c[j] - peak[j]) * s for j in range(3)) for c in (p, q)]
                        m.face([(c[0] * 0.995, c[1] + 0.4, c[2] * 0.995) for c in (*cap, peak)], (236, 242, 250), inside=middle)


class Temple(Arena):
    """High up in the mountains, in the evening."""

    def build(self, near: MeshBuilder, far: MeshBuilder) -> None:
        self._terrace(near)
        for quarter in range(4):
            self._gate(near, quarter * math.pi / 2)
            self._lantern(near, (quarter + 0.5) * math.pi / 2)
        self._trees(near)
        self._mountains(far)

    def furnish(self) -> None:
        self.weather = Weather(self.stage, ((244, 170, 192), (250, 196, 210)), 46, 0.035, 0.42, 0.5)

    def _terrace(self, m: MeshBuilder) -> None:
        y, r = -RING_HEIGHT, Random(5)
        sides = 16
        for i in range(sides):
            a, b = i * math.tau / sides, (i + 1) * math.tau / sides
            for k, (inner, outer) in enumerate(((0, 9), (9, 13), (13, 17))):
                shade = r.randint(-7, 7) - k * 5
                color = tuple(c + shade for c in STONE)
                m.face([(inner * math.cos(a), y, inner * math.sin(a)), (outer * math.cos(a), y, outer * math.sin(a)),
                        (outer * math.cos(b), y, outer * math.sin(b)), (inner * math.cos(b), y, inner * math.sin(b))], color)
            foot = [(17 * math.cos(a), y - 9, 17 * math.sin(a)), (17 * math.cos(b), y - 9, 17 * math.sin(b)), (16.4 * math.cos(b), y - 9, 16.4 * math.sin(b)), (16.4 * math.cos(a), y - 9, 16.4 * math.sin(a))]
            m.prism(foot, [(px, y + 0.45, pz) for px, _, pz in foot], STONE_DARK)

    def _beam(self, m: MeshBuilder, angle: float, distance: float, half: float, low: float, high: float, thick: float, color, wider: float = 0.0) -> None:
        def ring(width: float, y: float) -> list:
            return [(x, y, z) for x, z in (at(angle, distance + d, s) for d, s in ((-thick, -width), (thick, -width), (thick, width), (-thick, width)))]

        m.prism(ring(half, low), ring(half + wider, high), color)

    def _gate(self, m: MeshBuilder, angle: float) -> None:
        y, d = -RING_HEIGHT, 13.6
        for aside in (-2.3, 2.3):
            x, z = at(angle, d, aside)
            m.cone((x, y, z), (x * 0.995, y + 4.6, z * 0.995), 0.24, 0.20, GATE, sides=8)
            m.cone((x, y, z), (x, y + 0.45, z), 0.34, 0.30, ROOF, sides=8)
        self._beam(m, angle, d, 2.75, y + 3.55, y + 3.85, 0.13, GATE)
        self._beam(m, angle, d, 3.1, y + 4.5, y + 4.85, 0.20, GATE, 0.15)
        self._beam(m, angle, d, 3.3, y + 4.85, y + 5.08, 0.30, ROOF, 0.25)
        self._beam(m, angle, d, 0.35, y + 3.85, y + 4.5, 0.08, (232, 196, 96))

    def _lantern(self, m: MeshBuilder, angle: float) -> None:
        x, z = at(angle, 9.6)
        y = -RING_HEIGHT
        m.box((x - 0.34, y, z - 0.34), (x + 0.34, y + 0.22, z + 0.34), STONE_DARK, narrower=0.05)
        m.cone((x, y + 0.2, z), (x, y + 1.15, z), 0.17, 0.13, STONE, sides=6)
        m.box((x - 0.30, y + 1.15, z - 0.30), (x + 0.30, y + 1.27, z + 0.30), STONE_DARK)
        m.box((x - 0.20, y + 1.27, z - 0.20), (x + 0.20, y + 1.62, z + 0.20), (255, 214, 130), glow=0.9)
        m.prism([(x - 0.46, y + 1.62, z - 0.46), (x + 0.46, y + 1.62, z - 0.46), (x + 0.46, y + 1.62, z + 0.46), (x - 0.46, y + 1.62, z + 0.46)],
                [(x - 0.08, y + 1.98, z - 0.08), (x + 0.08, y + 1.98, z - 0.08), (x + 0.08, y + 1.98, z + 0.08), (x - 0.08, y + 1.98, z + 0.08)], ROOF)

    def _trees(self, m: MeshBuilder) -> None:
        r, y = Random(12), -RING_HEIGHT
        for i in range(8):
            angle = (i + 0.5) * math.tau / 8 + r.uniform(-0.1, 0.1)
            x, z = at(angle, 14.6 + r.uniform(-0.4, 0.5))
            top = r.uniform(2.3, 3.0)
            lean = r.uniform(-0.4, 0.4)
            m.cone((x, y, z), (x + lean, y + top, z - lean), 0.19, 0.10, WOOD, sides=6)
            for _ in range(5):
                shade = r.randint(-14, 10)
                m.blob((x + lean + r.uniform(-0.9, 0.9), y + top + r.uniform(-0.2, 0.9), z - lean + r.uniform(-0.9, 0.9)), r.uniform(0.65, 1.05),
                       (240 + shade, 158 + shade, 180 + shade), detail=1, squash=0.7)

    def _mountains(self, m: MeshBuilder) -> None:
        r = Random(3)
        for distance, high, count, color in ((330, 105, 15, (112, 92, 124)), (190, 52, 17, (92, 84, 104)), (95, 16, 19, (74, 88, 82))):
            for i in range(count):
                angle = (i + r.uniform(-0.3, 0.3)) * math.tau / count
                x, z = at(angle, distance)
                h, w, shade = high * r.uniform(0.55, 1.15), distance * r.uniform(0.24, 0.36), r.randint(-8, 8)
                tone = tuple(c + shade for c in color)
                peak, middle = (x + r.uniform(-0.2, 0.2) * w, h - 25, z + r.uniform(-0.2, 0.2) * w), (x, -40, z)
                base = [(x + w * r.uniform(0.8, 1.15) * math.cos(a), -45, z + w * r.uniform(0.8, 1.15) * math.sin(a)) for a in (k * math.tau / 7 for k in range(7))]
                for p, q in zip(base, base[1:] + base[:1]):
                    m.face([p, q, peak], tone, inside=middle)
                    if distance > 300 and h > 95:      # snow
                        s = 0.24
                        cap = [tuple(peak[j] + (c[j] - peak[j]) * s for j in range(3)) for c in (p, q)]
                        up = [(c[0] * 0.997, c[1] + 0.8, c[2] * 0.997) for c in (*cap, peak)]
                        m.face(up, (250, 236, 236), inside=middle)
        m.disc((196, 158, 150), centre=(0, -34, 0), radius=700, sides=32)      # a sea of clouds
