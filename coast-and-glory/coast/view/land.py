"""Turns roads, hills and plants into meshes, cut into pieces so that only what is close gets drawn."""
from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterator
from random import Random

from pygame import Vector3

from ..color import mix, shade
from ..road import Chapter, PlantKind, Road, ease
from ..road.terrain import Probe
from .mesh import MeshBuilder
from .plants import plant_mesh
from .stage import Mesh, Stage, flatten, placed

WHITE, YELLOW = (240, 240, 234), (250, 196, 60)
PIECE = 2000.0    # length of road


def quad(mesh: MeshBuilder, a: Vector3, b: Vector3, c: Vector3, d: Vector3, color) -> None:
    """Like MeshBuilder.face, but quick, for ground that is lit from above."""
    for p, q, r in ((a, b, c), (a, c, d)):
        ux, uy, uz, vx, vy, vz = q.x - p.x, q.y - p.y, q.z - p.z, r.x - p.x, r.y - p.y, r.z - p.z
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        size = math.sqrt(nx * nx + ny * ny + nz * nz)
        if size < 1e-6:
            continue
        size = size if ny > 0 else -size
        look = (nx / size, ny / size, nz / size, color[0] / 255, color[1] / 255, color[2] / 255, 0.0, 0.0)
        mesh.data.extend((p.x, p.y, p.z, *look, q.x, q.y, q.z, *look, r.x, r.y, r.z, *look))


class RoadPaver:
    """Lays the road and the ground beside it, row by row. The bands lie side by side, never on top of each other."""

    ROW = 2                                     # points of the road
    KERB, SHOULDER = 12.0, 28.0
    GROUND = (70.0, 150.0, 300.0)               # distances from the edge at which the land is measured

    def __init__(self, chapter: Chapter, meshes: dict[int, MeshBuilder]) -> None:
        self._road, self._terrain, self._meshes = chapter.road, chapter.terrain, meshes

    def pave(self) -> Iterator[None]:
        road, before = self._road, None
        for i in range(0, len(road.points), self.ROW):
            row = self._row(road, i)
            if before:
                mesh = self._meshes[int((i - self.ROW) * road.SPACING // PIECE)]
                spots, colors = before
                for j, color in enumerate(colors):
                    quad(mesh, spots[j], row[0][j], row[0][j + 1], spots[j + 1], color)
            before = row
            yield

    @staticmethod
    def _room(road: Road, distance: float, side: int) -> float:
        """Behind a fork the two roads share the ground between them."""
        if road.parent and side == road.inner_side and distance < 5000:
            return road.room(distance)
        return 1e9

    def _row(self, road: Road, i: int) -> tuple[list[Vector3], list]:
        distance, land = i * road.SPACING, road.landscape
        half = road.half_width(distance)
        aside = half - road.HALF
        own, before, t = road.blend(distance)
        asphalt = mix(before.asphalt, own.asphalt, t)
        asphalt = asphalt if i // 12 % 2 else shade(asphalt, 1.07)
        dash = WHITE if i // 6 % 2 else asphalt
        kerb, shoulder = land.kerb[i // 4 % 2], shade(mix(before.verge, own.verge, t), 0.9)
        divider = YELLOW if aside > 46 else asphalt
        inner = [min(-3.0, x) for x in (-aside + 41.5, -aside + 44.5)]
        marks = [-half + 6, -half + 11, -aside - 44.5, -aside - 41.5, *inner]
        flat = [-half, *marks, -3.0, 3.0, *(-x for x in reversed(marks)), half]
        paint = [asphalt, WHITE, asphalt, dash, asphalt, dash if aside > 46 else asphalt, asphalt, divider]
        colors = [*paint, *reversed(paint[:-1])]
        left, right = self._ground(road, distance, half, -1, kerb, shoulder, i), self._ground(road, distance, half, 1, kerb, shoulder, i)
        spots = [*reversed(left[0]), *(road.place(distance, x) for x in flat), *right[0]]
        return spots, [*reversed(left[1]), *colors, *right[1]]

    def _ground(self, road: Road, distance: float, half: float, side: int, kerb, shoulder, i: int) -> tuple[list[Vector3], list]:
        room = self._room(road, distance, side)
        spots = [road.place(distance, side * (half + min(room, e)), -0.6) for e in (self.KERB, self.SHOULDER)]
        colors, level = [kerb, shoulder], road.place(distance).y
        for e in self.GROUND:
            beyond = min(room, e)
            spot = road.place(distance, side * (half + beyond))
            probe = self._terrain.probe(spot.x, spot.z)
            spot.y = level - 0.6 + (probe.height - level) * ease((beyond - self.SHOULDER) / 170)
            spots.append(spot)
            colors.append(shade(self._terrain.color(probe), 1.0 if i // 12 % 2 else 0.965))
        return spots, colors


class HillBuilder:
    """The land further away, on a grid."""

    SUNK = 45.0            # under the finer ground beside the road
    WIDTH = 2700.0

    def __init__(self, chapter: Chapter, meshes: dict[int, MeshBuilder]) -> None:
        self._terrain, self._meshes, self._road = chapter.terrain, meshes, chapter.road
        self._corners: dict[tuple[int, int], tuple[Vector3, Probe] | None] = {}
        self._step = chapter.terrain.GRID

    def build(self) -> Iterator[None]:
        rng, cells = Random(3), set()
        yield from self._collect(cells)
        for n, (x, z) in enumerate(sorted(cells)):
            corners = [self._corner(x + a, z + b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            if n % 4 == 0:
                yield
            if None in corners or all(probe.edge < 170 for _, probe in corners):
                continue
            nearest = min((probe for _, probe in corners), key=lambda probe: probe.edge)
            if nearest.road is not self._road:
                continue    # it belongs to another chapter
            highest = max((probe for _, probe in corners), key=lambda probe: probe.height)
            color = shade(self._terrain.color(highest), rng.uniform(0.95, 1.03))
            distance = max(0.0, min(nearest.road.length - 1, nearest.distance))
            quad(self._meshes[int(distance // PIECE)], *(spot for spot, _ in corners), color)

    def _collect(self, cells: set[tuple[int, int]]) -> Iterator[None]:
        reach = int(self.WIDTH / self._step) + 1
        around = [(a, b) for a in range(-reach, reach + 1) for b in range(-reach, reach + 1) if a * a + b * b < reach * reach]
        for point in self._road.points[::16]:
            x, z = int(point.x // self._step), int(point.z // self._step)
            cells.update((x + a, z + b) for a, b in around)
            yield

    def _corner(self, x: int, z: int) -> tuple[Vector3, Probe] | None:
        if (x, z) not in self._corners:
            probe = self._terrain.probe(x * self._step, z * self._step)
            self._corners[x, z] = probe and (Vector3(x * self._step, probe.height - (self.SUNK if probe.edge < 330 else 0), z * self._step), probe)
        return self._corners[x, z]


class Land:
    """The drawn land of one chapter."""

    def __init__(self, chapter: Chapter, stage: Stage) -> None:
        self._chapter, self._stage = chapter, stage
        self._ground: dict[int, Mesh] = {}
        self._plants: dict[int, list[Mesh]] = defaultdict(list)
        self._shadows: dict[int, list[Mesh]] = defaultdict(list)

    def build(self) -> Iterator[None]:
        meshes: dict[int, MeshBuilder] = defaultdict(MeshBuilder)
        yield from RoadPaver(self._chapter, meshes).pave()
        yield from HillBuilder(self._chapter, meshes).build()
        for piece, builder in meshes.items():
            self._ground[piece] = Mesh(self._stage, builder)
            self._ground[piece].place(flatten([placed((0, 0, 0))]))
            yield
        yield from self._plant()

    def _plant(self) -> Iterator[None]:
        instances, shadows, pools = defaultdict(list), defaultdict(list), defaultdict(list)
        sun, road = self._chapter.road.air.sun, self._chapter.road
        for i, plant in enumerate(self._chapter.plants):
            piece, chance = int(plant.distance // PIECE), plant.place.x * 13 % 100 / 100
            c, s, r = math.cos(plant.turn), math.sin(plant.turn), plant.size
            tall = r * (0.7 + chance * 1.5 if plant.kind is PlantKind.TOWER else 0.9 + chance * 0.3)
            instances[piece, plant.kind].append(placed(plant.place, (c * r, 0, s * r), (0, tall, 0), (-s * r, 0, c * r), plant.color))
            if plant.kind is PlantKind.LAMP:
                forward, _, right = road.axes(plant.distance)
                pools[piece].append(placed(road.place(plant.distance, plant.side * (road.half_width(plant.distance) - 44), 1.2), forward * 92, right=right * 62,
                                           color=plant.color, opacity=0.045))
            elif not plant.kind.is_flat:
                wide = r * (0.95 if plant.kind in (PlantKind.PALM, PlantKind.PARASOL) else 0.8)
                shadows[piece].append(placed(plant.place + Vector3(-sun[0] * r * 0.5, 4.2, -sun[2] * r * 0.5), (wide * 1.2, 0, 0), right=(0, 0, wide), opacity=0.24))
            if i % 30 == 0:
                yield
        for (piece, kind), places in instances.items():
            mesh = Mesh(self._stage, plant_mesh(kind))
            mesh.place(flatten(places))
            self._plants[piece].append(mesh)
            yield
        for groups, tint in ((shadows, 0), (pools, 1)):
            disc = MeshBuilder()
            disc.disc((0, 0, 0), tint, glow=1, sides=14)
            if tint:
                disc = MeshBuilder()
                disc.pool()
            for piece, places in groups.items():
                mesh = Mesh(self._stage, disc)
                mesh.place(flatten(places))
                self._shadows[piece].append(mesh)
            yield

    def pieces(self, low: float, high: float) -> Iterator[int]:
        """The parts of the road between two distances."""
        for i in range(max(0, int(low // PIECE)), min(int(self._chapter.road.length // PIECE), int(high // PIECE)) + 1):
            yield i

    def draw(self, piece: int) -> None:
        if piece in self._ground:
            self._ground[piece].draw()
        for mesh in self._plants.get(piece, ()):
            mesh.draw()

    def draw_shadows(self, piece: int) -> None:
        for mesh in self._shadows.get(piece, ()):
            mesh.draw()
