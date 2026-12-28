"""The view from the pilot's seat: frames, walls, dials that work, and the aircraft around it."""
from __future__ import annotations

import math
from functools import lru_cache

from pygame import Vector3

from ..config import FEET, KMH, MPH
from ..flight import Aircraft, Battle
from ..history import PLANES, Side
from .air import Air
from .mesh import MeshBuilder
from .planes import PROPELLERS, canopy_of, plane_parts, propeller
from .stage import Eye, Mesh, Stage, flatten, placed

UP = Vector3(0, 1, 0)
WHITE, BLACK, RED, GLOW = (236, 236, 224), (22, 23, 26), (226, 60, 44), 0.55


class Seat:
    """Where things are in the cockpit of one type, in the coordinates of the aircraft."""

    def __init__(self, key: str) -> None:
        self.front, self.back, self.sill, self.width, self.height, self.steps = canopy_of(key)
        self.hoop = self.front + (self.back - self.front) / self.steps      # the frame behind the windscreen
        self.eye = Vector3(self.hoop - 0.23, self.sill + self.height * 0.62, 0)
        self.panel = min(self.front - 0.10, self.eye.x + 0.72)


# name, sideways, below the sill, radius, numbers on the dial, share of the circle that they take
DIALS = (("power", -0.255, 0.00, 0.045, (0, 2, 4, 6, 8, 10), 0.75), ("speed", -0.13, -0.005, 0.062, None, 0.85), ("horizon", 0.0, -0.005, 0.062, (), 1.0),
         ("climb", 0.13, -0.005, 0.062, (), 1.0), ("damage", 0.255, 0.00, 0.045, (), 0.5), ("height", -0.13, -0.140, 0.062, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9), 1.0),
         ("compass", 0.0, -0.140, 0.062, (), 1.0), ("load", 0.13, -0.140, 0.062, (0, 1, 2, 3, 4, 5, 6, 7, 8), 0.8), ("fuel", 0.255, -0.120, 0.045, (), 0.5))
SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
STROKES = {"a": ((0, 2), (1, 2)), "b": ((1, 2), (1, 1)), "c": ((1, 1), (1, 0)), "d": ((0, 0), (1, 0)), "e": ((0, 1), (0, 0)), "f": ((0, 2), (0, 1)), "g": ((0, 1), (1, 1))}
LETTERS = {"N": (((0, 0), (0, 2)), ((0, 2), (1, 0)), ((1, 0), (1, 2))), "E": (((0, 0), (0, 2)), ((0, 2), (1, 2)), ((0, 1), (1, 1)), ((0, 0), (1, 0))),
           "S": (((1, 2), (0, 2)), ((0, 2), (0, 1)), ((0, 1), (1, 1)), ((1, 1), (1, 0)), ((1, 0), (0, 0))), "W": (((0, 2), (0.2, 0)), ((0.2, 0), (0.5, 1.2)), ((0.5, 1.2), (0.8, 0)), ((0.8, 0), (1, 2)))}


class Panel:
    """Draws flat things on a wall that faces the pilot: y is up and z to the right."""

    def __init__(self, mesh: MeshBuilder, x: float, takes_tint: bool = False) -> None:
        self.mesh, self.x, self.takes_tint = mesh, x, takes_tint

    def face(self, points, color, lift: float = 0.0, glow: float = GLOW) -> None:
        x, look = self.x - lift, (-1.0, 0.0, 0.0, *(c / 255 for c in color), 1.0 if self.takes_tint else 0.0, glow)
        for a, b in zip(points[1:], points[2:]):    # written directly, because the marks are tiny
            for py, pz in (points[0], a, b):
                self.mesh.data.extend((x, py, pz, *look))

    def disc(self, y: float, z: float, r: float, color, lift: float, glow: float = GLOW) -> None:
        self.face([(y + r * math.cos(i * math.tau / 28), z + r * math.sin(i * math.tau / 28)) for i in range(28)], color, lift, glow)

    def line(self, a, b, wide: float, color, lift: float) -> None:
        (ya, za), (yb, zb) = a, b
        long = math.hypot(yb - ya, zb - za) or 1
        dy, dz = -(zb - za) / long * wide / 2, (yb - ya) / long * wide / 2
        self.face([(ya + dy, za + dz), (yb + dy, zb + dz), (yb - dy, zb - dz), (ya - dy, za - dz)], color, lift)

    def text(self, text: str, y: float, z: float, size: float, color, lift: float) -> None:
        wide = size * 0.5
        left = z - (len(text) * wide * 1.45 - wide * 0.45) / 2
        for n, sign in enumerate(text):
            lines = LETTERS[sign] if sign in LETTERS else [STROKES[s] for s in SEGMENTS[sign]]
            for (ax, ay), (bx, by) in lines:
                at = left + n * wide * 1.45
                self.line((y + (ay / 2 - 0.5) * size, at + ax * wide), (y + (by / 2 - 0.5) * size, at + bx * wide), size * 0.17, color, lift)


def way_of(share: float, part: float) -> float:
    """The angle on a dial, clockwise from the top. An incomplete circle is open at the bottom."""
    return share * math.tau if part >= 1 else (share - 0.5) * part * math.tau


@lru_cache(maxsize=None)
def interior(key: str) -> dict[str, MeshBuilder]:
    plane, seat = PLANES[key], Seat(key)
    is_raf = plane.side is Side.RAF
    wall, dark = ((104, 124, 94), (74, 90, 68)) if is_raf else ((78, 84, 92), (56, 60, 68))
    frame = tuple(int(c * 0.85) for c in wall)
    parts = {name: MeshBuilder() for name in ("room", "glass", "needle", "ball", "card", "stick", "lever")}
    m, y, w, x = parts["room"], seat.sill, seat.width, seat.panel
    rear, low = seat.eye.x - 0.34, y - 0.67
    for s in (-1, 1):    # walls with ribs, and the rails that the hood slides on
        m.box((rear, low, s * w - 0.012), (x + 0.02, y, s * w + 0.012), wall)
        for i in range(5):
            at = rear + 0.05 + i * (x - rear) / 5
            m.box((at, low, s * (w - 0.022) - 0.012), (at + 0.025, y - 0.02, s * (w - 0.022) + 0.012), dark)
        m.box((rear, y - 0.02, s * w - 0.025), (seat.front, y + 0.012, s * w + 0.025), frame)
        m.box((rear + 0.1, low + 0.02, s * 0.24 - 0.02), (seat.eye.x + 0.25, low + 0.30, s * 0.24 + 0.02), dark)
    m.box((rear, low - 0.02, -w), (x + 0.02, low, w), dark)
    m.box((rear - 0.03, low, -w), (rear, y - 0.02, w), dark)
    m.box((rear - 0.02, y - 0.02, -0.115), (rear + 0.02, seat.eye.y + 0.02, 0.115), dark)    # armour behind the head
    m.box((rear + 0.02, seat.eye.y - 0.12, -0.075), (rear + 0.07, seat.eye.y, 0.075), (92, 62, 44))
    for s in (-1, 1):    # room for the feet, and the pedals
        m.box((x, low, s * w - 0.012), (x + 0.6, y - 0.20, s * w + 0.012), dark)
        m.box((x + 0.30, low + 0.10, s * 0.13 - 0.05), (x + 0.33, low + 0.24, s * 0.13 + 0.05), (120, 124, 128))
    m.box((x, low - 0.02, -w), (x + 0.6, low, w), dark)
    m.box((x, y - 0.22, -w), (x + 0.6, y - 0.20, w), dark)
    m.box((x + 0.58, low, -w), (x + 0.6, y - 0.20, w), (40, 44, 46))
    # the windscreen and the hood
    rails = []
    for i in range(seat.steps + 1):
        h = seat.height * (0.02 if i == 0 else 1.0 if i < seat.steps else 0.25)
        wide = w * (0.8 if i in (0, seat.steps) else 1.0)
        at = seat.front + (seat.back - seat.front) * i / seat.steps
        rails.append([Vector3(at, y, -wide), Vector3(at, y + h, -wide * 0.55), Vector3(at, y + h, wide * 0.55), Vector3(at, y, wide)])
    for i, points in enumerate(rails):
        thick = 0.017 if i == 1 else 0.011
        for a, b in zip(points, points[1:]):
            if a.distance_to(b) > 0.03:
                m.cone(a, b, thick, thick, frame, sides=6)
    for i, (a, b) in enumerate(zip(rails, rails[1:])):
        for j in (1, 2):
            m.cone(a[j], b[j], 0.014 if i == 0 else 0.009, 0.014 if i == 0 else 0.009, frame, sides=6)
    # the board with the dials, and its hood
    top = y + 0.075
    board = Panel(m, x)
    board.face([(y - 0.22, -w), (top - 0.03, -w), (top, -w * 0.72), (top, w * 0.72), (top - 0.03, w), (y - 0.22, w)], (44, 46, 50), 0.0, 0.1)
    m.box((x - 0.05, top, -w * 0.74), (seat.front + 0.06, top + 0.012, w * 0.74), (38, 38, 40))
    for name, z, below, r, numbers, part in DIALS:
        cy = y + below
        board.disc(cy, z, r * 1.10, (96, 98, 102), 0.002, 0.2)
        board.disc(cy, z, r, BLACK, 0.004)
        if name == "speed":
            numbers = (0, 1, 2, 3, 4, 5) if is_raf else tuple(range(0, 10, 1))
        count = len(numbers)
        gaps = count if part >= 1 else count - 1
        for i in range(gaps * 2 + 1 if count else 0):
            a = way_of(i / (gaps * 2), part)
            inner = 0.80 if i % 2 == 0 else 0.88
            board.line((cy + math.cos(a) * r * inner, z + math.sin(a) * r * inner), (cy + math.cos(a) * r * 0.97, z + math.sin(a) * r * 0.97), r * 0.045, WHITE, 0.005)
        for i, number in enumerate(numbers):
            a = way_of(i / gaps, part)
            board.text(str(number), cy + math.cos(a) * r * 0.60, z + math.sin(a) * r * 0.62, r * 0.27, WHITE, 0.005)
        if name in ("damage", "fuel"):    # red on the left, full on the right
            for i in range(9):
                a = way_of(i / 8, part)
                board.line((cy + math.cos(a) * r * 0.75, z + math.sin(a) * r * 0.75), (cy + math.cos(a) * r * 0.95, z + math.sin(a) * r * 0.95), r * 0.07, RED if i < 3 else WHITE, 0.005)
        if name == "climb":    # level points to the left
            for i in range(-6, 7):
                a = -math.pi / 2 + i * math.pi / 7.5
                board.line((cy + math.cos(a) * r * (0.72 if i % 3 == 0 else 0.84), z + math.sin(a) * r * (0.72 if i % 3 == 0 else 0.84)), (cy + math.cos(a) * r * 0.95, z + math.sin(a) * r * 0.95), r * 0.05, WHITE, 0.005)
    # the gun sight
    m.box((x - 0.06, top, -0.045), (x + 0.02, top + 0.05, 0.045), BLACK)
    for s in (-1, 1):
        m.box((x - 0.035, top + 0.05, s * 0.052 - 0.003), (x - 0.020, seat.eye.y + 0.055, s * 0.052 + 0.003), BLACK)
    parts["glass"].face([(x - 0.028, top + 0.05, -0.05), (x - 0.028, top + 0.05, 0.05), (x - 0.028, seat.eye.y + 0.055, 0.05), (x - 0.028, seat.eye.y + 0.055, -0.05)], (196, 226, 214), 0, 0.6, inside=(x + 1, y, 0))
    # what moves, one unit in size; it is drawn at the place where it belongs
    needle = Panel(parts["needle"], 0.0, True)
    needle.face([(-0.18, -0.045), (0.80, -0.02), (0.92, 0.0), (0.80, 0.02), (-0.18, 0.045)], (255, 255, 255))
    needle.disc(0, 0, 0.09, (255, 255, 255), 0.0005)
    ball = Panel(parts["ball"], 0.0)
    ring = [(math.cos(i * math.tau / 28), math.sin(i * math.tau / 28)) for i in range(28)]
    ball.face([p for p in ring if p[0] >= -1e-6], (92, 150, 206))
    ball.face([p for p in ring if p[0] <= 1e-6], (122, 88, 56))
    ball.line((0, -1), (0, 1), 0.06, WHITE, 0.0005)
    card = Panel(parts["card"], 0.0)
    for i in range(12):
        a = i * math.tau / 12
        sign = {0: "N", 3: "E", 6: "S", 9: "W"}.get(i)
        if sign:
            card.text(sign, math.cos(a) * 0.68, math.sin(a) * 0.68, 0.34, (255, 214, 72) if i == 0 else WHITE, 0.0005)
        else:
            card.line((math.cos(a) * 0.66, math.sin(a) * 0.66), (math.cos(a) * 0.9, math.sin(a) * 0.9), 0.05, WHITE, 0.0)
    stick = parts["stick"]
    stick.cone((0, 0, 0), (-0.03, 0.42, 0), 0.016, 0.013, (120, 124, 128), sides=7)
    if is_raf:    # the British spade grip is a ring
        points = [Vector3(-0.03, 0.49 + 0.065 * math.sin(a), 0.065 * math.cos(a)) for a in (i * math.tau / 12 for i in range(12))]
        for a, b in zip(points, points[1:] + points[:1]):
            stick.cone(a, b, 0.012, 0.012, BLACK, sides=6)
        stick.box((-0.045, 0.52, -0.05), (-0.035, 0.54, -0.03), RED)
    else:
        stick.cone((-0.03, 0.42, 0), (-0.015, 0.55, 0), 0.022, 0.019, BLACK, sides=8)
        stick.box((-0.045, 0.525, -0.008), (-0.03, 0.545, 0.008), RED)
    parts["lever"].cone((0, 0, 0), (0, 0.13, 0), 0.008, 0.007, (150, 152, 156), sides=6)
    parts["lever"].blob((0, 0.145, 0), 0.021, BLACK)
    return parts


class Cockpit:
    def __init__(self, stage: Stage, key: str, has_yellow_nose: bool) -> None:
        self._stage, self._key, self.seat = stage, key, Seat(key)
        self._outside = {name: Mesh(stage, shape) for name, shape in plane_parts(key, has_yellow_nose, True).items()}
        self._parts = {name: Mesh(stage, shape) for name, shape in interior(key).items()}
        self._propeller = Mesh(stage, propeller())

    def readings(self, craft: Aircraft, battle: Battle) -> list[tuple[str, float, tuple, float]]:
        """The needles: dial, angle, colour and length."""
        is_raf = craft.side is Side.RAF
        speed = craft.speed * MPH / 500 if is_raf else craft.speed * KMH / 900
        height = craft.place.y * FEET if is_raf else craft.place.y
        climb = max(-1.0, min(1.0, craft.velocity.y / 60))
        dial = {name: part for name, _, _, _, _, part in DIALS}
        turn = lambda name, share: way_of(max(0.0, min(1.0, share)), dial[name])
        return [("power", turn("power", craft.throttle), WHITE, 0.9), ("speed", turn("speed", speed), WHITE, 1.0), ("climb", -math.pi / 2 + climb * math.pi * 0.8, WHITE, 1.0),
                ("damage", turn("damage", craft.condition), WHITE, 0.95), ("height", height / 1000 % 10 / 10 * math.tau, WHITE, 1.0),
                ("height", height / 10000 % 10 / 10 * math.tau, (255, 190, 80), 0.6), ("load", turn("load", craft.load / 8), WHITE, 1.0), ("fuel", turn("fuel", battle.fuel_share), WHITE, 0.95)]

    def draw(self, eye: Eye, craft: Aircraft, battle: Battle, air: Air, turn: float) -> None:
        """With the eye in the middle: so close, the usual numbers would be too coarse."""
        stage, seat = self._stage, self.seat
        f, u, r = craft.forward, craft.up, craft.right
        base = craft.place - eye.place

        def at(x: float, y: float, z: float) -> Vector3:
            return base + f * x + u * y + r * z

        stage.look(Eye(Vector3(), eye.forward, eye.fov, eye.top, 0.10, 80.0, 0.01), air)
        body = flatten([placed(base, f, u, r)])
        for name, mesh in self._outside.items():
            if craft.lost_wing != {"left": -1, "right": 1}.get(name, 9):
                mesh.draw_at(body)
        self._parts["room"].draw_at(body)
        spots = {name: (at(seat.panel - 0.006, seat.sill + below, z), size) for name, z, below, size, _, _ in DIALS}

        def turned(name: str, angle: float, size: float, lift: float, color=(255, 255, 255)) -> tuple:
            place, radius = spots[name]
            c, s, k = math.cos(angle), math.sin(angle), radius * size
            return placed(place - f * lift, f, (u * c + r * s) * k, (r * c - u * s) * k, color)

        self._parts["ball"].draw_at(flatten([turned("horizon", -craft.bank, 0.97, 0.0)]))
        rise = max(-0.75, min(0.75, craft.rise / math.radians(45))) * 0.062
        place, _ = spots["horizon"]
        heading = math.atan2(f.z, f.x)
        self._parts["card"].draw_at(flatten([turned("compass", -heading, 1.0, 0.0)]))
        needles = [turned(name, angle, size, 0.002 + 0.001 * i, color) for i, (name, angle, color, size) in enumerate(self.readings(craft, battle))]
        needles += [turned("compass", 0.0, 0.5, 0.002, (255, 214, 72))]
        for s in (-1, 1):    # the little aircraft in the artificial horizon: above the line when the nose is up
            needles.append(placed(place + u * rise + r * s * 0.012 - f * 0.003, f, r * s * 0.036, u * -s * 0.036, (255, 214, 72)))
        self._needles(needles)
        controls = craft.pilot.controls
        lean, push = max(-1.0, min(1.0, controls.roll)) * 0.28, max(-1.0, min(1.0, controls.pitch)) * -0.24
        up = (u + r * lean + f * push).normalize()
        right = f.cross(up).normalize()
        self._parts["stick"].draw_at(flatten([placed(at(seat.eye.x + 0.40, seat.sill - 0.66, 0), up.cross(right), up, right)]))
        push = (craft.throttle - 0.5) * 1.3
        up = (u + f * push).normalize()
        self._parts["lever"].draw_at(flatten([placed(at(seat.eye.x + 0.36, seat.sill - 0.22, -seat.width + 0.05), up.cross(r) * -1, up, r)]))
        stage.translucent()
        blades = []
        for x, y, z, size in PROPELLERS[self._key]:
            if not craft.lost_wing or z * craft.lost_wing <= 0:
                c, s = math.cos(turn), math.sin(turn)
                blades.append(placed(at(x, y, z), f, (u * c + r * s) * size, (r * c - u * s) * size, opacity=0.13))
        self._propeller.draw_at(flatten(blades))
        self._parts["glass"].draw_at(flatten([placed(base, f, u, r, opacity=0.16)]))

    def _needles(self, instances: list[tuple]) -> None:
        self._parts["needle"].draw_at(flatten(instances))
