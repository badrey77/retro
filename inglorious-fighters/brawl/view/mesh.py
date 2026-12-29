"""Building shapes out of flat, coloured faces. Locally x points forward, y up and z to the right."""
from __future__ import annotations

import math
from array import array
from collections.abc import Iterable, Sequence

from pygame import Vector3

GOLDEN = (1 + math.sqrt(5)) / 2


class MeshBuilder:
    """Collects triangles: position, normal, colour, and how far they take the tint and glow by themselves."""

    FLOATS = 11

    def __init__(self) -> None:
        self.data = array("f")

    @property
    def count(self) -> int:
        return len(self.data) // self.FLOATS

    def face(self, corners: Iterable, color, tint: float = 0.0, glow: float = 0.0, inside=None) -> None:
        """A convex polygon. It is lit from the side that faces away from a point inside the shape."""
        points = [Vector3(p) for p in corners]
        normal = (points[1] - points[0]).cross(points[2] - points[0])
        if normal.length_squared() < 1e-9 and len(points) > 3:
            normal = (points[2] - points[0]).cross(points[3] - points[0])
        if normal.length_squared() < 1e-9:
            return
        normal.normalize_ip()
        if normal.dot(points[0] - Vector3(inside)) < 0 if inside is not None else normal.y < 0:
            normal = -normal
        look = (*normal, *(c / 255 for c in color), tint, glow)
        for i in range(1, len(points) - 1):
            for p in (points[0], points[i], points[i + 1]):
                self.data.extend((p.x, p.y, p.z, *look))

    def box(self, low, high, color, tint: float = 0.0, glow: float = 0.0, narrower: float = 0.0) -> None:
        """An upright box; its top can be narrower than its foot."""
        (x0, y0, z0), (x1, y1, z1), n = low, high, narrower
        foot = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]
        top = [(x0 + n, y1, z0 + n), (x1 - n, y1, z0 + n), (x1 - n, y1, z1 - n), (x0 + n, y1, z1 - n)]
        self.prism(foot, top, color, tint, glow)

    def prism(self, foot: Sequence, top: Sequence, color, tint: float = 0.0, glow: float = 0.0, top_color=None) -> None:
        points = [Vector3(p) for p in (*foot, *top)]
        middle = sum(points, Vector3()) / len(points)
        self.face(top, top_color or color, tint, glow, middle)
        self.face(foot, color, tint, glow, middle)
        for i in range(len(foot)):
            j = (i + 1) % len(foot)
            self.face((foot[i], foot[j], top[j], top[i]), color, tint, glow, middle)

    def cone(self, foot, top, radius: float, end_radius: float, color, tint: float = 0.0, sides: int = 7, glow: float = 0.0) -> None:
        """A cylinder, a cone or anything in between, from one point to another."""
        foot, top = Vector3(foot), Vector3(top)
        axis = (top - foot).normalize()
        side = axis.cross(Vector3(0, 0, 1) if abs(axis.z) < 0.9 else Vector3(1, 0, 0)).normalize()
        other = axis.cross(side)
        ring = [side * math.cos(a) + other * math.sin(a) for a in (i * math.tau / sides for i in range(sides))]
        end = max(end_radius, 0.01)
        self.prism([foot + r * radius for r in ring], [top + r * end for r in ring], color, tint, glow)

    def disc(self, color, tint: float = 0.0, glow: float = 0.0, sides: int = 20, centre=(0, 0, 0), radius: float = 1.0) -> None:
        """Lying flat."""
        x, y, z = centre
        self.face([(x + radius * math.cos(i * math.tau / sides), y, z + radius * math.sin(i * math.tau / sides))
                   for i in range(sides)], color, tint, glow)

    def pool(self, sides: int = 22) -> None:
        """Light on the ground, one unit wide: discs on top of each other, so that it fades towards the edge."""
        for i in range(6):
            self.disc((255, 255, 255), 1, 1, sides, (0, i * 0.02, 0), 1 - i * 0.15)

    def blob(self, centre, radius: float, color, tint: float = 0.0, glow: float = 0.0, detail: int = 1, squash: float = 1.0) -> None:
        """A ball with visible facets."""
        g, middle = GOLDEN, Vector3(centre)
        corners = [Vector3(p).normalize() for p in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g),
                                                    (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
        faces = [[corners[i] for i in ids] for ids in (
            (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
            (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
            (8, 6, 7), (9, 8, 1))]
        for _ in range(detail):
            split = []
            for a, b, c in faces:
                ab, bc, ca = (a + b).normalize(), (b + c).normalize(), (c + a).normalize()
                split += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
            faces = split
        for face in faces:
            self.face([middle + Vector3(p.x, p.y * squash, p.z) * radius for p in face], color, tint, glow, middle)
