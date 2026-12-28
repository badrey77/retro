"""Shapes of the aircraft, in metres. Every type is built from hulls and wings, in the colours of its time."""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

from pygame import Vector3

from ..history import PLANES, Side
from .mesh import MeshBuilder

GLASS, STEEL, BLACK, WHITE = (150, 190, 206), (70, 72, 78), (30, 31, 34), (240, 240, 236)
RED, BLUE, YELLOW = (190, 44, 44), (30, 52, 120), (246, 196, 40)


@dataclass(frozen=True)
class Paint:
    first: tuple
    second: tuple
    belly: tuple

    def top(self, x: float, z: float) -> tuple:
        wave = math.sin(x * 0.95 + z * 0.75) + math.sin(z * 1.15 - x * 0.45 + 1.0)
        return self.first if wave > 0 else self.second


BRITISH = Paint((112, 92, 62), (72, 84, 52), (178, 204, 200))       # dark earth and dark green over sky
FIGHTER = Paint((78, 92, 62), (124, 128, 104), (164, 192, 206))     # RLM 71 and 02 over 65
LATE_BRITISH = Paint((74, 86, 62), (104, 112, 120), (158, 168, 176))      # dark green and ocean grey over sea grey
LATE_GERMAN = Paint((88, 96, 106), (120, 126, 130), (166, 182, 194))      # RLM 74 and 75 over 76
NAVY = Paint((78, 88, 72), (98, 106, 104), (176, 200, 196))
BOMBER = Paint((58, 74, 58), (80, 94, 66), (164, 192, 206))         # RLM 70 and 71 over 65


class Builder:
    """Puts one type together: the body and both wings are separate, because wings can break off."""

    def __init__(self, paint: Paint, hole: tuple | None = None) -> None:
        self.paint, self.hole = paint, hole    # the hole is the canopy, left open for the view from inside
        self.glass: tuple | None = None
        self.parts = {"body": MeshBuilder(), "left": MeshBuilder(), "right": MeshBuilder()}

    @property
    def body(self) -> MeshBuilder:
        return self.parts["body"]

    def _color(self, x: float, z: float, is_top: bool, own) -> tuple:
        return own or (self.paint.top(x, z) if is_top else self.paint.belly)

    def hull(self, sections: Sequence[tuple[float, float, float, float]], aside: float = 0.0, color=None, part: str = "body", sides: int = 10, painter=None) -> None:
        """Rings along x: (x, middle, half width, half height)."""
        opens = self.hole and not aside and part == "body"
        if opens:
            sections = self._cut(sections)
        rings = []
        for x, y, w, h in sections:
            rings.append([Vector3(x, y + h * math.sin(a), aside + w * math.cos(a)) for a in ((i + 0.5) * math.tau / sides for i in range(sides))])
        mesh = self.parts[part]
        for (xa, ya, _, _), (xb, yb, _, _), a, b in zip(sections, sections[1:], rings, rings[1:]):
            inside = Vector3((xa + xb) / 2, (ya + yb) / 2, aside)
            is_open = opens and self.hole[1] < (xa + xb) / 2 < self.hole[0]
            for i in range(sides):
                j = (i + 1) % sides
                rise = math.sin((i + 1) * math.tau / sides)
                if is_open and rise > 0.2:
                    continue
                paint = painter((xa + xb) / 2, rise) if painter else None
                mesh.face((a[i], a[j], b[j], b[i]), paint or self._color((xa + xb) / 2, aside + rise, rise > -0.35, color), inside=inside)
        for ring, (x, y, _, _), way in ((rings[0], sections[0], -1), (rings[-1], sections[-1], 1)):
            mesh.face(ring, color or self.paint.belly, inside=Vector3(x + way * (sections[1][0] - sections[0][0]) * 0.2, y, aside))

    def _cut(self, sections: Sequence[tuple]) -> list[tuple]:
        """Extra rings where the open part begins and ends."""
        result = [sections[0]]
        for a, b in zip(sections, sections[1:]):
            for x in sorted(self.hole[:2]):
                if a[0] < x < b[0]:
                    t = (x - a[0]) / (b[0] - a[0])
                    result.append(tuple(p + (q - p) * t for p, q in zip(a, b)))
            result.append(b)
        return result

    def wing(self, stations: Sequence[tuple[float, float, float, float, float]], part: str | None = None, color=None) -> None:
        """From root to tip: (z, leading edge, trailing edge, height, thickness). Built on both sides."""
        for side in (-1, 1):
            mesh = self.parts[part or ("right" if side > 0 else "left")]
            for a, b in zip(stations, stations[1:]):
                def rib(s):
                    z, front, back, y, thick = s
                    chord = front - back
                    return [Vector3(front, y, z * side), Vector3(front - chord * 0.28, y + thick * 0.6, z * side), Vector3(front - chord * 0.65, y + thick * 0.4, z * side),
                            Vector3(back, y, z * side), Vector3(front - chord * 0.35, y - thick * 0.4, z * side)]
                p, q = rib(a), rib(b)
                inside = (p[0] + p[3] + q[0] + q[3]) / 4
                for i, j, is_top in ((0, 1, True), (1, 2, True), (2, 3, True), (3, 4, False), (4, 0, False)):
                    middle = (p[i] + p[j] + q[i] + q[j]) / 4
                    mesh.face((p[i], p[j], q[j], q[i]), self._color(middle.x, middle.z, is_top, color), inside=inside)

    def fin(self, outline: Sequence[tuple[float, float]], aside: float = 0.0, thick: float = 0.10, color=None) -> None:
        """An upright surface, given in x and y."""
        z = aside
        color = color or self.paint.top(outline[0][0], 0.0)
        self.body.prism([(x, y, z - thick / 2) for x, y in outline], [(x, y, z + thick / 2) for x, y in outline], color)

    def canopy(self, front: float, back: float, y: float, width: float, height: float, steps: int = 3) -> None:
        """A glass house with frames."""
        self.glass = front, back, y, width, height, steps
        if self.hole:
            return
        points = []
        for i in range(steps + 1):
            t = i / steps
            x = front + (back - front) * t
            h = height * (0.02 if i == 0 else 1.0 if i < steps else 0.25)
            points.append((x, h, width * (0.8 if i in (0, steps) else 1.0)))
        for (xa, ha, wa), (xb, hb, wb) in zip(points, points[1:]):
            inside = Vector3((xa + xb) / 2, y - 0.3, 0)
            top = [(xa, y + ha, -wa * 0.55), (xa, y + ha, wa * 0.55), (xb, y + hb, wb * 0.55), (xb, y + hb, -wb * 0.55)]
            self.body.face(top, GLASS, glow=0.25, inside=inside)
            for s in (-1, 1):
                self.body.face([(xa, y, wa * s), (xa, y + ha, wa * 0.55 * s), (xb, y + hb, wb * 0.55 * s), (xb, y, wb * s)], GLASS, glow=0.15, inside=inside)
            self.body.box((xb - 0.03, y, -wb * 0.6), (xb + 0.03, y + hb + 0.02, wb * 0.6), self.paint.first)

    def spinner(self, x: float, y: float, radius: float, length: float, color, aside: float = 0.0, part: str = "body") -> None:
        self.parts[part].cone((x, y, aside), (x + length, y, aside), radius, radius * 0.12, color, sides=9)

    # --- markings ---

    def _patch(self, part: str, points: Sequence[Vector3], color, away: Vector3) -> None:
        self.parts[part].face(points, color, inside=sum(points, Vector3()) / len(points) - away)

    def roundel(self, part: str, centre, radius: float, away, rings: Sequence[tuple[float, tuple]]) -> None:
        away, centre = Vector3(away).normalize(), Vector3(centre)
        side = Vector3(1, 0, 0)
        other = away.cross(side)
        for n, (share, color) in enumerate(rings):
            self._patch(part, [centre + away * 0.012 * n + (side * math.cos(a) + other * math.sin(a)) * radius * share
                               for a in (i * math.tau / 16 for i in range(16))], color, away)

    def cross(self, part: str, centre, size: float, away) -> None:
        """The Balkenkreuz."""
        away, centre, side = Vector3(away).normalize(), Vector3(centre), Vector3(1, 0, 0)
        other = away.cross(side)
        for n, (long, wide, color) in enumerate(((1.0, 0.34, WHITE), (1.0, 0.18, BLACK))):
            for a, b in ((side, other), (other, side)):
                self._patch(part, [centre + away * 0.014 * (n + 1) + a * size * long * i + b * size * wide * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], color, away)

    def british_marks(self, wing_z: float, wing_x: float, top: float, low: float, radius: float, body_x: float, body_y: float, body_w: float, tail: tuple) -> None:
        for side, part in ((-1, "left"), (1, "right")):
            self.roundel(part, (wing_x, top, wing_z * side), radius, (0, 1, 0), ((1.0, BLUE), (0.42, RED)))
            self.roundel(part, (wing_x, low, wing_z * side), radius * 0.8, (0, -1, 0), ((1.0, BLUE), (0.66, WHITE), (0.33, RED)))
            self.roundel("body", (body_x, body_y, body_w * side), 0.46, (0, 0, side), ((1.0, YELLOW), (0.78, BLUE), (0.5, WHITE), (0.28, RED)))
            x, y, height = tail
            for i, color in enumerate((RED, WHITE, BLUE)):
                x0 = x - i * 0.2
                self._patch("body", [Vector3(x0 - 0.1 + dx, y + dy, 0.07 * side) for dx, dy in ((-0.1, 0), (0.1, 0), (0.1, height), (-0.1, height))], color, Vector3(0, 0, side))

    def german_marks(self, wing_z: float, wing_x: float, top: float, low: float, size: float, body_x: float, body_y: float, body_w: float, body_size: float) -> None:
        for side, part in ((-1, "left"), (1, "right")):
            self.cross(part, (wing_x, top, wing_z * side), size, (0, 1, 0))
            self.cross(part, (wing_x, low, wing_z * side), size, (0, -1, 0))
            self.cross("body", (body_x, body_y, body_w * side), body_size, (0, 0, side))


def _ellipse(span: float, chord: float, y: float, rise: float, thick: float, middle: float, root: float, steps: int = 8, sharp: float = 2.0) -> list[tuple]:
    """The stations of a rounded wing."""
    stations = []
    for i in range(steps + 1):
        t = i / steps
        z = root + (span / 2 - root) * t ** 0.85
        size = chord * max(0.04, (1 - (z / (span / 2 + 0.03)) ** sharp)) ** 0.5
        stations.append((z, middle + size * 0.36, middle - size * 0.64, y + rise * (z - root), thick * (1 - 0.8 * z / (span / 2))))
    return stations


def _taper(span: float, root: float, y: float, rise: float, thick: float, front: tuple[float, float], back: tuple[float, float], steps: int = 7) -> list[tuple]:
    stations = []
    for i in range(steps + 1):
        t = i / steps
        z = root + (span / 2 - root) * t
        end = 0.0 if i < steps else 0.22 * (front[1] - back[1])    # rounded tips
        stations.append((z, front[0] + (front[1] - front[0]) * t - end, back[0] + (back[1] - back[0]) * t + end, y + rise * (z - root), thick * (1 - 0.7 * t)))
    return stations


def _barrels(b: Builder, places, y: float, front: float, length: float) -> None:
    """Cannons that stick out of the wings."""
    for s, part in ((-1, "left"), (1, "right")):
        for z in places:
            b.parts[part].cone((front - 0.3, y, s * z), (front + length, y, s * z), 0.07, 0.045, STEEL, sides=6)


def _spitfire(b: Builder, nose: float = 0.0, has_cannons: bool = False, is_griffon: bool = False) -> None:
    b.hull(((-5.35, 0.35, 0.05, 0.10), (-4.2, 0.28, 0.20, 0.32), (-2.6, 0.15, 0.34, 0.50), (-1.0, 0.05, 0.42, 0.64), (0.4, 0.0, 0.45, 0.66),
            (1.6 + nose * 0.6, 0.0, 0.42, 0.56), (2.9 + nose, 0.0, 0.36, 0.44)))
    b.spinner(2.9 + nose, 0, 0.36, 0.75, (150, 170, 140) if has_cannons else BLACK)
    b.canopy(0.35, -1.5, 0.52, 0.36, 0.46)
    b.wing(_ellipse(11.23, 2.55, -0.42, 0.10, 0.34, 0.55, 0.0, 9))
    b.wing(_ellipse(3.6, 1.35, 0.42, 0.0, 0.12, -4.35, 0.0, 5), "body")
    if is_griffon:    # a broad fin, and bulges over the big engine
        b.fin(((-3.7, 0.45), (-4.5, 1.60), (-5.0, 1.80), (-5.5, 1.50), (-5.6, 0.1), (-4.4, 0.25)))
        for s in (-1, 1):
            b.hull(((1.2, 0.42, 0.05, 0.05), (2.2, 0.42, 0.16, 0.16), (3.2, 0.36, 0.05, 0.05)), s * 0.22, sides=6)
    else:
        b.fin(((-3.9, 0.45), (-4.55, 1.55), (-5.0, 1.72), (-5.4, 1.35), (-5.45, 0.2), (-4.4, 0.25)))
    b.parts["right"].box((-0.75, -0.72, 1.6), (0.35, -0.42, 2.3), b.paint.belly)
    if nose:
        b.parts["left"].box((-0.75, -0.72, -2.3), (0.35, -0.42, -1.6), b.paint.belly)
    else:
        b.parts["left"].box((-0.6, -0.62, -2.1), (0.3, -0.42, -1.8), b.paint.belly)
    if has_cannons:
        _barrels(b, (2.2,), -0.24, 1.35, 0.85)
    for s in (-1, 1):
        b.body.box((1.0, 0.12, s * 0.42 - 0.05), (2.3 + nose, 0.26, s * 0.42 + 0.05), STEEL)
    b.british_marks(3.75, 0.30, 0.19, -0.24, 0.72, -2.35, 0.20, 0.40, (-4.55, 0.62, 0.62))


def _hawker(b: Builder, is_tempest: bool) -> None:
    """Typhoon and Tempest: a thick body with a big radiator under the chin."""
    end = 0.45 if is_tempest else 0.0
    b.hull(((-5.75, 0.34, 0.06, 0.14), (-4.4, 0.28, 0.26, 0.40), (-2.6, 0.18, 0.44, 0.66), (-0.8, 0.08, 0.54, 0.84), (0.8, 0.0, 0.56, 0.82),
            (2.2, 0.0, 0.52, 0.70), (3.2 + end, 0.0, 0.42, 0.50)))
    b.hull(((0.9, -0.55, 0.20, 0.20), (1.9, -0.72, 0.44, 0.52), (3.15 + end, -0.62, 0.42, 0.50)), sides=9)
    b.body.cone((3.16 + end, -0.62, 0), (3.20 + end, -0.62, 0), 0.40, 0.38, BLACK, sides=9)
    b.spinner(3.2 + end, 0, 0.42, 0.72, (150, 170, 140))
    b.canopy(0.55, -1.75, 0.70, 0.40, 0.56, 4)
    if is_tempest:
        b.wing(_ellipse(12.49, 2.75, -0.48, 0.095, 0.36, 0.55, 0.0, 9, 2.6))
        b.fin(((-3.4, 0.55), (-4.6, 1.75), (-5.3, 1.95), (-5.9, 1.55), (-5.95, 0.1), (-4.6, 0.25)))
    else:
        b.wing([(0.0, 1.55, -1.40, -0.55, 0.56), (2.6, 1.50, -1.25, -0.68, 0.50), (4.4, 1.25, -0.85, -0.45, 0.34), (5.8, 1.00, -0.50, -0.28, 0.22), (6.33, 0.60, -0.25, -0.22, 0.10)])
        b.fin(((-3.9, 0.6), (-4.7, 1.7), (-5.3, 1.88), (-5.75, 1.45), (-5.8, 0.1), (-4.6, 0.3)))
        _barrels(b, (2.2, 2.55), -0.66, 1.5, 0.95)
    b.wing(_ellipse(4.0, 1.45, 0.40, 0.0, 0.13, -4.75, 0.0, 5, 3.0), "body")
    b.british_marks(4.2, 0.25, 0.16 if is_tempest else -0.20, -0.25 if is_tempest else -0.70, 0.78, -2.6, 0.26, 0.48, (-4.9, 0.75, 0.62))


def _focke_wulf(b: Builder, is_dora: bool) -> None:
    nose, tail = (0.95, -0.55) if is_dora else (0.0, 0.0)
    if is_dora:
        b.hull(((-5.2 + tail, 0.42, 0.06, 0.14), (-3.9, 0.30, 0.22, 0.34), (-2.0, 0.16, 0.42, 0.58), (-0.4, 0.06, 0.52, 0.72), (1.4, 0.0, 0.54, 0.66), (2.4, 0.0, 0.52, 0.58), (3.35, 0.0, 0.52, 0.56)))
        b.body.cone((3.35, 0, 0), (3.41, 0, 0), 0.50, 0.48, BLACK, sides=10)
    else:
        b.hull(((-5.2, 0.42, 0.06, 0.14), (-3.9, 0.30, 0.22, 0.34), (-2.0, 0.16, 0.42, 0.58), (-0.4, 0.06, 0.54, 0.74), (1.2, 0.0, 0.62, 0.68), (2.2, 0.0, 0.62, 0.64), (2.6, 0.0, 0.52, 0.52)), sides=12)
        b.body.cone((2.6, 0, 0), (2.66, 0, 0), 0.46, 0.44, BLACK, sides=12)
    b.spinner(2.62 + nose * 0.8, 0, 0.36, 0.72, (60, 74, 58))
    b.canopy(0.45, -1.75, 0.62, 0.36, 0.44)
    b.wing(_taper(10.51, 0.0, -0.40, 0.085, 0.36, (1.25, 0.85), (-1.15, -0.35), 8))
    b.wing(_taper(3.65, 0.0, 0.36, 0.0, 0.13, (-3.85 + tail, -4.05 + tail), (-4.95 + tail, -4.85 + tail), 3), "body")
    b.fin(((-3.3 + tail, 0.55), (-4.2 + tail, 1.70), (-4.75 + tail, 1.78), (-5.2 + tail, 1.45), (-5.25 + tail, 0.2), (-4.2 + tail, 0.25)))
    _barrels(b, (0.95,) if is_dora else (0.95, 2.35), -0.32, 1.2, 0.75)
    b.german_marks(3.6, 0.20, 0.10, -0.24, 0.58, -2.5, 0.22, 0.42, 0.40)


def _swallow(b: Builder) -> None:
    """Me 262: a shark with two jets under swept wings."""
    b.hull(((-5.3, 0.45, 0.05, 0.12), (-3.8, 0.32, 0.26, 0.36), (-1.8, 0.10, 0.52, 0.62), (0.4, 0.0, 0.66, 0.70), (2.2, 0.0, 0.58, 0.62), (3.9, -0.05, 0.38, 0.40), (5.1, -0.12, 0.08, 0.10)), sides=9)
    b.canopy(1.1, -1.3, 0.62, 0.40, 0.50, 4)
    b.wing([(0.0, 1.55, -1.35, -0.42, 0.40), (1.6, 1.35, -1.15, -0.30, 0.34), (2.7, 1.05, -1.05, -0.20, 0.28), (4.6, 0.25, -1.05, -0.02, 0.20), (5.9, -0.30, -1.10, 0.10, 0.12), (6.25, -0.60, -1.10, 0.13, 0.06)])
    b.wing(_taper(3.9, 0.0, 0.95, 0.0, 0.12, (-3.9, -4.6), (-4.9, -5.2), 3), "body")
    b.fin(((-3.2, 0.5), (-4.5, 1.95), (-5.0, 2.0), (-5.45, 1.5), (-5.4, 0.3), (-4.2, 0.3)))
    for s, part in ((-1, "left"), (1, "right")):
        b.hull(((-1.9, -0.55, 0.26, 0.26), (-1.0, -0.55, 0.40, 0.42), (0.8, -0.55, 0.45, 0.46), (1.9, -0.55, 0.34, 0.34)), 2.1 * s, part=part, sides=9)
        b.parts[part].cone((1.9, -0.55, 2.1 * s), (1.94, -0.55, 2.1 * s), 0.30, 0.28, BLACK, sides=9)
        b.parts[part].cone((-1.96, -0.55, 2.1 * s), (-1.9, -0.55, 2.1 * s), 0.22, 0.24, (110, 80, 60), sides=9)
        b.body.cone((3.6, 0.12, s * 0.16), (5.0, 0.10, s * 0.13), 0.04, 0.04, STEEL, sides=5)
    b.german_marks(4.3, -0.25, 0.10, -0.12, 0.50, -2.5, 0.22, 0.44, 0.42)


def _biplane(b: Builder) -> None:
    """Swordfish: two wings, struts, fixed wheels and three people in the open."""
    b.hull(((-6.1, 0.45, 0.06, 0.14), (-4.2, 0.32, 0.28, 0.40), (-1.8, 0.16, 0.44, 0.62), (0.6, 0.05, 0.50, 0.70), (2.4, 0.0, 0.50, 0.62), (3.0, 0.0, 0.56, 0.58), (3.7, 0.0, 0.62, 0.62), (4.1, 0.0, 0.50, 0.50)), sides=10)
    b.body.cone((4.1, 0, 0), (4.15, 0, 0), 0.44, 0.42, BLACK, sides=10)
    b.spinner(4.1, 0, 0.14, 0.45, BLACK)
    low = [(0.0, 0.85, -0.95, -0.62, 0.22), (3.5, 0.85, -0.95, -0.45, 0.20), (5.6, 0.85, -0.90, -0.34, 0.18), (6.2, 0.55, -0.65, -0.31, 0.08)]
    high = [(0.0, 1.25, -0.55, 1.42, 0.22), (3.5, 1.25, -0.55, 1.52, 0.20), (6.2, 1.25, -0.50, 1.62, 0.18), (6.93, 0.90, -0.25, 1.64, 0.08)]
    b.wing(low)
    b.wing(high)
    b.wing(_taper(4.4, 0.0, 0.55, 0.0, 0.12, (-4.7, -4.9), (-6.2, -6.1), 3), "body")
    b.fin(((-4.6, 0.5), (-5.2, 1.65), (-5.8, 1.85), (-6.4, 1.5), (-6.45, 0.2), (-5.2, 0.3)))
    for s, part in ((-1, "left"), (1, "right")):
        for z, y0, y1 in ((2.3, -0.5, 1.48), (4.9, -0.38, 1.58)):
            for x in (0.65, -0.65):
                b.parts[part].cone((x, y0, s * z), (x + 0.38, y1, s * z), 0.05, 0.05, STEEL, sides=5)
        b.body.cone((0.6, 0.6, s * 0.35), (0.9, 1.42, s * 0.6), 0.05, 0.05, STEEL, sides=5)
        b.body.cone((1.4, -0.5, s * 0.4), (1.5, -1.65, s * 1.15), 0.08, 0.08, STEEL, sides=5)
        b.body.cone((1.5, -1.75, s * 1.15 - 0.12), (1.5, -1.75, s * 1.15 + 0.12), 0.42, 0.42, BLACK, sides=10)
    for x in (-0.3, -1.4, -2.3):
        b.body.box((x - 0.35, 0.62, -0.3), (x + 0.35, 0.80, 0.3), BLACK)
        b.body.blob((x, 0.98, 0), 0.19, (112, 78, 52))
    b.british_marks(4.6, 0.32, 1.72, -0.55, 0.80, -3.0, 0.30, 0.42, (-5.4, 0.75, 0.6))


def _flying_bomb(b: Builder) -> None:
    b.hull(((-3.5, 0.10, 0.10, 0.10), (-2.0, 0.04, 0.32, 0.32), (0.2, 0.0, 0.42, 0.42), (2.0, 0.0, 0.40, 0.40), (3.3, 0.0, 0.22, 0.22), (4.0, 0.0, 0.04, 0.04)), sides=10)
    b.wing([(0.0, 0.75, -0.35, 0.0, 0.16), (2.5, 0.72, -0.33, 0.0, 0.14), (2.68, 0.60, -0.25, 0.0, 0.08)])
    b.wing([(0.0, -2.75, -3.45, 0.12, 0.08), (1.0, -2.75, -3.40, 0.12, 0.06)], "body")
    b.fin(((-2.4, 0.2), (-2.6, 1.0), (-3.4, 1.0), (-3.5, 0.1)))
    b.body.box((-1.1, 0.35, -0.05), (-0.8, 0.95, 0.05), b.paint.first)
    b.hull(((-4.3, 1.10, 0.18, 0.18), (-2.4, 1.10, 0.19, 0.19), (-1.6, 1.10, 0.28, 0.28), (-0.75, 1.10, 0.27, 0.27)), sides=9)
    b.body.cone((-0.75, 1.10, 0), (-0.70, 1.10, 0), 0.24, 0.22, BLACK, sides=9)
    b.body.cone((-4.34, 1.10, 0), (-4.3, 1.10, 0), 0.15, 0.15, (255, 170, 60), sides=9)


def _hurricane(b: Builder) -> None:
    b.hull(((-5.7, 0.30, 0.06, 0.16), (-4.4, 0.28, 0.24, 0.40), (-2.6, 0.24, 0.40, 0.62), (-0.8, 0.14, 0.48, 0.80), (0.5, 0.0, 0.50, 0.74),
            (1.8, -0.02, 0.45, 0.58), (2.9, 0.0, 0.38, 0.44)))
    b.spinner(2.9, 0, 0.38, 0.62, BLACK)
    b.canopy(0.45, -1.35, 0.74, 0.38, 0.48)
    b.wing([(0.0, 1.45, -1.25, -0.52, 0.46), (1.7, 1.45, -1.2, -0.50, 0.44), (3.2, 1.28, -0.92, -0.36, 0.34), (4.6, 1.10, -0.62, -0.23, 0.25), (5.5, 0.90, -0.42, -0.15, 0.17), (6.05, 0.5, -0.15, -0.10, 0.08)])
    b.wing(_ellipse(3.35, 1.45, 0.42, 0.0, 0.13, -4.75, 0.0, 5, 3.0), "body")
    b.fin(((-4.1, 0.6), (-4.75, 1.65), (-5.3, 1.88), (-5.85, 1.5), (-5.9, 0.15), (-4.6, 0.3)))
    b.body.box((-1.3, -1.02, -0.36), (-0.1, -0.6, 0.36), b.paint.belly)
    for s in (-1, 1):
        b.body.box((1.1, 0.14, s * 0.46 - 0.05), (2.3, 0.28, s * 0.46 + 0.05), STEEL)
    b.british_marks(4.1, 0.25, -0.05, -0.46, 0.78, -2.5, 0.28, 0.45, (-4.85, 0.75, 0.68))


def _messerschmitt(b: Builder, nose, is_late: bool = False, has_bulges: bool = False) -> None:
    def paint(x: float, rise: float):
        return nose if nose and x > 1.35 else b.paint.belly if rise < 0.45 and x < 1.35 else None

    nose_end, tail_end = (3.0, -5.25) if is_late else (2.6, -5.0)
    b.hull(((tail_end, 0.30, 0.05, 0.12), (-3.9, 0.24, 0.20, 0.28), (-2.2, 0.12, 0.34, 0.46), (-0.8, 0.04, 0.40, 0.60), (0.4, 0.0, 0.42, 0.62),
            (1.5, -0.02, 0.42, 0.56), (nose_end, 0.0, 0.34, 0.42)), painter=paint)
    b.spinner(nose_end, 0, 0.34, 0.70 if is_late else 0.62, nose or (72, 84, 58))
    b.canopy(0.35, -1.55, 0.50, 0.33, 0.44)
    b.wing(_taper(9.92 if is_late else 9.87, 0.0, -0.45, 0.105, 0.30, (1.20, 0.90 if is_late else 0.95), (-1.0, -0.18), 8))
    b.wing(_taper(3.0, 0.0, 0.72, 0.0, 0.10, (-3.9, -4.05), (-4.85, -4.7), 3), "body")
    b.fin(((-3.5, 0.45), (-4.3, 1.42), (tail_end + 0.25, 1.45), (tail_end - 0.05, 1.1), (tail_end - 0.05, 0.25), (-4.2, 0.2)), color=nose)
    for s in (-1, 1):
        if not is_late:
            b.body.cone((-4.3, 0.15, s * 0.10), (-4.35, 0.72, s * 0.85), 0.04, 0.04, STEEL, sides=5)
        b.parts["right" if s > 0 else "left"].box((-0.55, -0.55, s * 1.5 - 0.35), (0.15, -0.36, s * 1.5 + 0.35), b.paint.belly)
        if not is_late:
            b.parts["right" if s > 0 else "left"].cone((0.8, -0.22, s * 2.3), (1.55, -0.22, s * 2.3), 0.05, 0.05, STEEL, sides=6)
        if has_bulges:
            b.hull(((0.7, 0.42, 0.04, 0.04), (1.2, 0.42, 0.15, 0.15), (1.9, 0.36, 0.04, 0.04)), s * 0.26, sides=6)
        b.body.box((1.0, -0.14, s * 0.42 - 0.04), (2.1, 0.0, s * 0.42 + 0.04), STEEL)
    b.german_marks(3.3, 0.30, 0.10, -0.24, 0.55, -2.5, 0.20, 0.36, 0.38)


def _zerstoerer(b: Builder) -> None:
    b.hull(((-6.6, 0.35, 0.05, 0.12), (-5.0, 0.30, 0.24, 0.32), (-2.5, 0.18, 0.42, 0.56), (0.0, 0.08, 0.50, 0.68), (2.6, 0.0, 0.50, 0.62), (4.2, -0.08, 0.38, 0.42), (5.2, -0.12, 0.16, 0.18)))
    b.canopy(2.2, -2.4, 0.62, 0.42, 0.52, 5)
    b.wing(_taper(16.25, 0.0, -0.32, 0.075, 0.42, (2.0, 0.95), (-1.7, -0.45), 9))
    b.wing(_taper(5.2, 0.0, 0.48, 0.0, 0.14, (-5.1, -5.3), (-6.5, -6.4), 4), "body")
    for s, part in ((-1, "left"), (1, "right")):
        b.hull(((-1.9, -0.25, 0.08, 0.12), (0.2, -0.28, 0.42, 0.44), (2.0, -0.18, 0.46, 0.50), (3.5, -0.10, 0.36, 0.40)), 2.35 * s, part=part, sides=8)
        b.spinner(3.5, -0.10, 0.33, 0.5, (72, 84, 58), 2.35 * s, part)
        b.fin(((-5.7, 0.15), (-5.9, 1.45), (-6.5, 1.55), (-6.95, 1.1), (-6.9, 0.0), (-6.2, -0.15)), 2.6 * s)
        b.body.cone((5.0, 0.05, s * 0.14), (5.6, 0.05, s * 0.14), 0.04, 0.04, STEEL, sides=5)
    b.german_marks(5.7, 0.35, 0.28, -0.12, 0.72, -3.7, 0.28, 0.42, 0.42)


def _stuka(b: Builder) -> None:
    b.hull(((-6.4, 0.42, 0.06, 0.14), (-4.8, 0.32, 0.26, 0.36), (-2.4, 0.16, 0.44, 0.60), (0.0, 0.05, 0.50, 0.74), (1.9, 0.0, 0.50, 0.70), (3.4, 0.0, 0.40, 0.52)))
    b.spinner(3.4, 0.05, 0.36, 0.6, (72, 84, 58))
    b.body.box((1.9, -1.0, -0.36), (3.3, -0.45, 0.36), b.paint.belly)
    b.canopy(1.0, -2.5, 0.62, 0.42, 0.58, 5)
    b.wing([(0.0, 1.55, -1.45, -0.35, 0.46), (1.0, 1.55, -1.40, -0.62, 0.45), (2.05, 1.50, -1.30, -0.92, 0.42), (3.4, 1.32, -1.05, -0.68, 0.34),
            (4.8, 1.12, -0.80, -0.42, 0.27), (6.1, 0.95, -0.58, -0.18, 0.20), (6.9, 0.70, -0.38, -0.04, 0.12)])    # the gull wing
    b.wing(_taper(5.0, 0.0, 0.62, 0.0, 0.14, (-4.7, -4.85), (-6.1, -6.0), 3), "body")
    b.fin(((-4.6, 0.5), (-5.2, 1.75), (-6.0, 1.95), (-6.6, 1.6), (-6.65, 0.2), (-5.4, 0.3)))
    for s, part in ((-1, "left"), (1, "right")):    # fixed wheels in trousers
        b.parts[part].cone((0.85, -0.95, s * 2.05), (0.75, -2.05, s * 2.05), 0.34, 0.30, b.paint.first, sides=8)
        b.parts[part].box((0.30, -2.55, s * 2.05 - 0.20), (1.35, -1.85, s * 2.05 + 0.20), b.paint.second)
        b.parts[part].cone((0.8, -2.58, s * 2.05 - 0.13), (0.8, -2.58, s * 2.05 + 0.13), 0.42, 0.42, BLACK, sides=10)
    b.body.cone((-1.0, -0.95, 0), (1.2, -0.95, 0), 0.28, 0.12, (90, 96, 90), sides=8)
    b.german_marks(5.0, 0.25, -0.18, -0.58, 0.62, -3.6, 0.28, 0.42, 0.44)


def _dornier(b: Builder) -> None:
    b.hull(((-8.6, 0.55, 0.10, 0.12), (-6.0, 0.42, 0.34, 0.38), (-3.0, 0.22, 0.55, 0.58), (0.5, 0.05, 0.66, 0.74), (3.4, -0.05, 0.68, 0.92), (5.2, -0.10, 0.66, 0.95)))
    b.hull(((5.2, -0.10, 0.66, 0.95), (6.2, -0.10, 0.60, 0.80), (6.9, -0.12, 0.34, 0.42)), color=GLASS)
    b.canopy(5.0, 1.3, 0.72, 0.52, 0.58, 4)
    b.wing(_taper(18.0, 0.0, 0.42, 0.035, 0.52, (3.1, 1.6), (-1.0, -0.15), 9))
    b.wing(_taper(6.0, 0.0, 0.62, 0.0, 0.16, (-7.0, -7.2), (-8.6, -8.5), 4), "body")
    for s, part in ((-1, "left"), (1, "right")):
        b.hull(((-1.8, 0.15, 0.10, 0.16), (0.6, 0.10, 0.56, 0.60), (2.8, 0.18, 0.66, 0.68), (4.1, 0.20, 0.60, 0.60)), 2.75 * s, part=part, sides=9)
        b.spinner(4.1, 0.20, 0.34, 0.55, BLACK, 2.75 * s, part)
        b.fin(((-7.6, 0.0), (-7.8, 1.6), (-8.5, 1.85), (-9.0, 1.4), (-8.9, -0.1), (-8.2, -0.35)), 3.0 * s, 0.12)
    b.german_marks(6.6, 1.05, 0.90, 0.36, 0.72, -4.6, 0.34, 0.50, 0.50)


def _heinkel(b: Builder) -> None:
    b.hull(((-9.2, 0.65, 0.08, 0.14), (-6.8, 0.48, 0.38, 0.46), (-3.2, 0.22, 0.66, 0.74), (0.5, 0.05, 0.82, 0.90), (3.6, 0.0, 0.84, 0.92)))
    b.hull(((3.6, 0.0, 0.84, 0.92), (5.0, -0.05, 0.80, 0.84), (6.2, -0.12, 0.58, 0.58), (6.8, -0.18, 0.22, 0.24)), color=GLASS)
    b.canopy(-0.6, -2.4, 0.86, 0.42, 0.40, 3)
    b.body.box((-3.4, -1.30, -0.40), (0.4, -0.7, 0.40), b.paint.belly)
    b.wing(_ellipse(22.6, 4.9, -0.30, 0.095, 0.70, 0.9, 0.0, 11, 2.2))
    b.wing(_ellipse(7.8, 2.0, 0.62, 0.0, 0.18, -8.0, 0.0, 6), "body")
    b.fin(((-6.9, 0.9), (-7.9, 2.7), (-8.7, 3.05), (-9.4, 2.4), (-9.5, 0.5), (-8.0, 0.7)), thick=0.16)
    for s, part in ((-1, "left"), (1, "right")):
        b.hull(((-1.8, -0.05, 0.10, 0.16), (0.6, -0.12, 0.56, 0.60), (2.9, -0.05, 0.62, 0.66), (4.6, 0.0, 0.46, 0.50)), 2.85 * s, part=part, sides=9)
        b.spinner(4.6, 0.0, 0.40, 0.65, (72, 84, 58), 2.85 * s, part)
    b.german_marks(8.0, 0.25, 0.78, 0.18, 0.80, -5.2, 0.42, 0.62, 0.54)


PROPELLERS = {    # x, y, z and radius
    "spitfire": ((3.2, 0.0, 0.0, 1.62),), "hurricane": ((3.15, 0.0, 0.0, 1.65),), "bf109": ((2.85, 0.0, 0.0, 1.55),),
    "bf110": ((3.75, -0.10, -2.35, 1.6), (3.75, -0.10, 2.35, 1.6)), "ju87": ((3.7, 0.05, 0.0, 1.7),),
    "do17": ((4.4, 0.20, -2.75, 1.75), (4.4, 0.20, 2.75, 1.75)), "he111": ((4.95, 0.0, -2.85, 1.75), (4.95, 0.0, 2.85, 1.75)),
    "spitfire2": ((3.2, 0.0, 0.0, 1.62),), "spitfire5": ((3.2, 0.0, 0.0, 1.62),), "spitfire9": ((3.55, 0.0, 0.0, 1.62),), "spitfire14": ((4.05, 0.0, 0.0, 1.60),),
    "hurricane2": ((3.15, 0.0, 0.0, 1.65),), "typhoon": ((3.5, 0.0, 0.0, 2.1),), "tempest": ((3.95, 0.0, 0.0, 2.1),),
    "bf109f": ((3.25, 0.0, 0.0, 1.5),), "bf109g": ((3.25, 0.0, 0.0, 1.5),), "bf109k": ((3.25, 0.0, 0.0, 1.5),),
    "fw190": ((2.95, 0.0, 0.0, 1.65),), "fw190d": ((3.75, 0.0, 0.0, 1.75),), "swordfish": ((4.35, 0.0, 0.0, 1.8),), "me262": (), "v1": ()}


@lru_cache(maxsize=None)
def canopy_of(key: str) -> tuple:
    """Front, back, height of the sill, half width, height and number of panes."""
    return _build(key, False, None).glass


@lru_cache(maxsize=None)
def plane_parts(key: str, has_yellow_nose: bool = False, is_open: bool = False) -> dict[str, MeshBuilder]:
    return _build(key, has_yellow_nose, canopy_of(key) if is_open else None).parts


def _build(key: str, has_yellow_nose: bool, hole: tuple | None) -> Builder:
    plane = PLANES[key]
    is_raf, is_late = plane.side is Side.RAF, plane.paint == "grey"
    builder = Builder(NAVY if key == "swordfish" else LATE_BRITISH if is_raf and is_late else BRITISH if is_raf else LATE_GERMAN if is_late else FIGHTER if key in ("bf109", "bf110") else BOMBER, hole)
    if key in ("spitfire2", "spitfire5"):
        _spitfire(builder, 0.0, key == "spitfire5")
    elif key == "spitfire9":
        _spitfire(builder, 0.35, True)
    elif key == "spitfire14":
        _spitfire(builder, 0.85, True, True)
    elif key == "hurricane2":
        _hurricane(builder)
        _barrels(builder, (2.35, 2.75), -0.44, 1.35, 0.7)
    elif key in ("typhoon", "tempest"):
        _hawker(builder, key == "tempest")
    elif key.startswith("bf109"):
        _messerschmitt(builder, YELLOW if has_yellow_nose and key == "bf109" else None, key != "bf109", key in ("bf109g", "bf109k"))
    elif key.startswith("fw190"):
        _focke_wulf(builder, key == "fw190d")
    else:
        {"spitfire": _spitfire, "hurricane": _hurricane, "bf110": _zerstoerer, "ju87": _stuka, "do17": _dornier, "he111": _heinkel,
         "me262": _swallow, "swordfish": _biplane, "v1": _flying_bomb}[key](builder)
    return builder


def propeller() -> MeshBuilder:
    """A turning propeller, one unit in radius, facing forward: a faint disc and the ghosts of three blades."""
    mesh = MeshBuilder()
    points = [Vector3(0, math.cos(i * math.tau / 20), math.sin(i * math.tau / 20)) for i in range(20)]
    mesh.face(points, (200, 204, 206), glow=0.5, inside=(-1, 0, 0))
    for i in range(3):
        a = i * math.tau / 3
        way, side = Vector3(0, math.cos(a), math.sin(a)), Vector3(0, -math.sin(a), math.cos(a))
        mesh.face([way * 0.1 - side * 0.05, way * 0.1 + side * 0.05, way + side * 0.07, way - side * 0.07], (60, 60, 60), inside=(-1, 0, 0))
    return mesh
