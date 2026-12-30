"""Horses at a gallop."""
from __future__ import annotations

import math
from array import array

from pygame import Vector3

from ..game.people import Horse
from .far import _boat, _cart
from .mesh import MeshBuilder
from .stage import Mesh, Stage, placed

COATS = ((122, 74, 44), (70, 48, 38), (176, 128, 80), (206, 196, 180))
MANE, HOOF, LEATHER = (44, 32, 28), (40, 34, 32), (112, 62, 38)
LEGS = ((0.52, 0.17, 0.00), (0.56, -0.17, 0.12), (-0.52, 0.17, 0.50), (-0.48, -0.17, 0.62))        # along, across, phase


def _rings(m: MeshBuilder, rings: list, color, sides: int = 9) -> None:
    """Along x: x, y, half height, half width."""
    points = [[Vector3(x, y + high * math.cos(a), wide * math.sin(a)) for a in (i * math.tau / sides for i in range(sides))] for x, y, high, wide in rings]
    for a, b in zip(points, points[1:]):
        m.prism(a, b, color)


def _body(color) -> MeshBuilder:
    m = MeshBuilder()
    _rings(m, [(-0.80, 1.22, 0.14, 0.12), (-0.68, 1.20, 0.29, 0.25), (-0.30, 1.14, 0.29, 0.27), (0.20, 1.12, 0.30, 0.28), (0.60, 1.18, 0.29, 0.23), (0.78, 1.24, 0.18, 0.15)], color)
    m.prism([(0.52, 1.10, -0.13), (0.52, 1.10, 0.13), (0.80, 1.06, 0.10), (0.80, 1.06, -0.10)], [(0.98, 1.74, -0.075), (0.98, 1.74, 0.075), (1.20, 1.62, 0.065), (1.20, 1.62, -0.065)], color)       # neck
    m.prism([(0.96, 1.62, -0.085), (0.96, 1.62, 0.085), (1.02, 1.84, 0.075), (1.02, 1.84, -0.075)], [(1.52, 1.40, -0.050), (1.52, 1.40, 0.050), (1.50, 1.54, 0.045), (1.50, 1.54, -0.045)], color)     # head
    m.box((1.44, 1.385, -0.055), (1.56, 1.50, 0.055), MANE, narrower=0.012)
    for z in (-0.05, 0.05):
        m.cone((1.02, 1.80, z), (1.00, 1.95, z * 1.3), 0.035, 0.0, color, 0, 5)
        m.box((1.16, 1.665, z * 1.5 - 0.012), (1.20, 1.70, z * 1.5 + 0.012), (20, 18, 20))
    m.prism([(0.44, 1.42, -0.03), (0.44, 1.42, 0.03), (0.60, 1.36, 0.03), (0.60, 1.36, -0.03)], [(0.88, 1.90, -0.03), (0.88, 1.90, 0.03), (1.02, 1.84, 0.03), (1.02, 1.84, -0.03)], MANE)
    m.prism([(-0.74, 1.40, -0.05), (-0.74, 1.40, 0.05), (-0.80, 1.22, 0.05), (-0.80, 1.22, -0.05)], [(-1.40, 1.12, -0.07), (-1.40, 1.12, 0.07), (-1.36, 0.92, 0.05), (-1.36, 0.92, -0.05)], MANE)
    m.box((-0.30, 1.38, -0.24), (0.26, 1.47, 0.24), LEATHER, narrower=0.03)
    m.box((0.20, 1.44, -0.07), (0.28, 1.58, 0.07), LEATHER)
    m.box((-0.32, 1.44, -0.17), (-0.24, 1.54, 0.17), LEATHER)
    for z in (-0.29, 0.29):
        m.box((-0.12, 0.86, z - 0.015), (0.14, 1.42, z + 0.015), LEATHER)
    return m


class Horses:
    def __init__(self, stage: Stage) -> None:
        self._parts, self._boats = [], {}
        for key, build in (("cart", _cart), ("canoe", _boat)):
            m = MeshBuilder()
            build(m)
            self._boats[key] = Mesh(stage, m)
        for color in COATS:
            thigh, shin = MeshBuilder(), MeshBuilder()
            thigh.cone((0, 0.08, 0), (0, -0.48, 0), 0.125, 0.060, color, 0, 7)
            shin.cone((0, 0.02, 0), (0, -0.42, 0), 0.056, 0.040, color, 0, 6)
            shin.cone((0, -0.42, 0), (0.02, -0.52, 0), 0.045, 0.065, HOOF, 0, 7)
            self._parts.append(tuple(Mesh(stage, m) for m in (_body(color), thigh, shin)))

    def place(self, horses: list[Horse]) -> None:
        boats = {key: array("f") for key in self._boats}
        data = [(array("f"), array("f"), array("f")) for _ in COATS]
        for horse in horses:
            if horse.kind != "horse":
                self._rolls(horse, boats)
                continue
            body, thighs, shins = data[horse.color % len(COATS)]
            way = Vector3(0, 0, -1) if horse.alone == 0 else Vector3(0.35 if horse.place.x > 0 else -0.35, 0, -1).normalize()
            way = horse.way or way
            side = way.cross(Vector3(0, 1, 0))
            a = 0.10 * horse.gait * math.sin(horse.phase * math.tau + 1.2)
            forward, up = way * math.cos(a) + Vector3(0, math.sin(a), 0), Vector3(0, math.cos(a), 0) - way * math.sin(a)
            base = horse.place + Vector3(0, horse.lift, 0)
            middle = base + Vector3(0, 1.1, 0)
            body.extend(placed(middle - up * 1.1, forward, up, side))
            for along, across, shift in LEGS:
                p = (horse.phase + shift) * math.tau
                swing, bend = (0.75 * math.sin(p) + (0.12 if along > 0 else -0.05)) * horse.gait, (0.95 * max(0.0, math.cos(p)) + 0.12) * horse.gait
                hip = middle + forward * along + side * across - up * 0.08
                down = self._leg(thighs, hip, forward, up, side, swing)
                self._leg(shins, hip + down * 0.47, forward, up, side, swing - bend)
        for meshes, arrays in zip(self._parts, data):
            for mesh, values in zip(meshes, arrays):
                mesh.place(values)
        for key, mesh in self._boats.items():
            mesh.place(boats[key])

    @staticmethod
    def _rolls(horse: Horse, data: dict) -> None:
        """Carts and boats; when they are alone, they lean over."""
        a = min(1.2, horse.alone * 1.3) * (1 if horse.place.x > 0 else -1) + 0.03 * math.sin(horse.phase * math.tau)
        c, s = math.cos(a), math.sin(a)
        lift = 0.0 if horse.kind == "cart" else horse.lift - 0.10
        data[horse.kind].extend(placed(horse.place + Vector3(0, lift, 0), (0, 0, -1), (s, c, 0), (c, -s, 0)))

    @staticmethod
    def _leg(data: array, start: Vector3, forward: Vector3, up: Vector3, side: Vector3, angle: float) -> Vector3:
        """Turned forward by an angle. Returns the way down along it."""
        c, s = math.cos(angle), math.sin(angle)
        own_up = up * c - forward * s
        data.extend(placed(start, forward * c + up * s, own_up, side))
        return -own_up

    def draw(self) -> None:
        for meshes in (*self._parts, self._boats.values()):
            for mesh in meshes:
                mesh.draw()

    def draw_shadow(self) -> None:
        for meshes in (*self._parts, self._boats.values()):
            for mesh in meshes:
                mesh.draw_shadow()
