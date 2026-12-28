"""Everything that never moves: ground, road, pit lane, plants and the start gantry."""
from __future__ import annotations

import math
from random import Random

import pygame
from pygame import Surface, Vector2, Vector3

from ..entities import Car
from ..render.color import mix, shade
from ..render.icons import draw_icon
from ..render.ui import fitting_size, font
from ..track import Track
from ..track.theme import PlantKind, Texture
from .mesh import MeshBuilder
from .panorama import SEA, atmosphere_of
from .plants import plant_mesh
from .relief import Relief
from .stage import Atmosphere, Mesh, Stage, flatten, placed

WHITE, BLACK = (236, 236, 230), (28, 28, 32)


class RoadBuilder:
    """Lays strips along the circuit. Each layer lies a little above the one before."""

    KERB_CURVATURE = 1 / 620
    WIDEST = 48.0    # wider strips are split, or the ground would show through on a slope

    def __init__(self, track: Track, relief: Relief, mesh: MeshBuilder) -> None:
        self._track, self._relief, self._mesh = track, relief, mesh

    def build(self) -> None:
        track, theme, half = self._track, self._track.theme, self._track.half_width
        n = len(track.path)
        everywhere = range(n)
        if track.pit_lane:
            self._pit_lane(track.pit_lane.HALF_WIDTH + 16, 60, theme.shoulder, 0.5)
            self._pit_lane(track.pit_lane.HALF_WIDTH, 60, WHITE, 0.8)
        self._band(everywhere, -half - 26, half + 26, lambda i: theme.shoulder, 0.6)
        bends = [i for i in everywhere if abs(track.path.curvatures[i]) > self.KERB_CURVATURE]
        for low, high in ((-half - 14, -half), (half, half + 14)):
            self._band(bends, low, high, lambda i: theme.kerb[i // 2 % 2], 1.5)
        self._band(everywhere, -half, half, lambda i: theme.asphalt if i // 8 % 2 else shade(theme.asphalt, 1.05), 1.0)
        for low, high in ((-half + 5, -half + 9), (half - 9, half - 5)):
            self._band(everywhere, low, high, lambda i: WHITE, 1.5)
        self._band([i for i in everywhere if i % 6 < 3], -2, 2, lambda i: WHITE, 1.5)
        self._groove()
        if track.pit_lane:
            blue = mix(theme.asphalt, (60, 120, 220), 0.28)
            self._pit_lane(track.pit_lane.HALF_WIDTH - 4, 44, blue, 1.8)
            self._pit_arrows()
        self._start()

    def _quad(self, corners, color, lift: float) -> None:
        self._mesh.face([self._relief.on(p, lift) for p in corners], color)

    def _band(self, indices, low: float, high: float, color_of, lift: float) -> None:
        points, normals = self._track.path.points, self._track.path.normals
        parts = max(1, math.ceil((high - low) / self.WIDEST))
        edges = [low + (high - low) * k / parts for k in range(parts + 1)]
        for i in indices:
            j, color = (i + 1) % len(points), color_of(i)
            for a, b in zip(edges, edges[1:]):
                self._quad((points[i] + normals[i] * a, points[j] + normals[j] * a,
                            points[j] + normals[j] * b, points[i] + normals[i] * b), color, lift)

    def _groove(self) -> None:
        """Darker rubbered-in strip along the racing line."""
        line = self._track.racing_line.points
        sides = []
        for i, point in enumerate(line):
            along = line[(i + 1) % len(line)] - line[i - 1]
            sides.append(Vector2(-along.y, along.x).normalize() * 20)
        for i, a in enumerate(line):
            j = (i + 1) % len(line)
            self._quad((a - sides[i], line[j] - sides[j], line[j] + sides[j], a + sides[i]), self._track.theme.groove, 1.25)

    def _pit_lane(self, half: float, beyond: float, color, lift: float) -> None:
        lane = self._track.pit_lane
        for k in range(lane.count - 1):
            if abs(lane.offsets[k]) > beyond:
                for a, b in ((-half, 0), (0, half)):
                    self._quad((lane.point(k, a), lane.point(k + 1, a), lane.point(k + 1, b), lane.point(k, b)), color, lift)

    def _pit_arrows(self) -> None:
        lane = self._track.pit_lane
        for k in range(0, int(lane.RAMP / self._track.config.spacing), 5):
            if abs(lane.offsets[k]) > 50:
                tip = lane.point(k)
                forward = (lane.point(k + 1) - tip).normalize()
                for side in (Vector2(-forward.y, forward.x) * 20, Vector2(forward.y, -forward.x) * 20):
                    self._quad((tip + forward * 14, tip - forward * 4 + side, tip - forward * 14 + side, tip + forward * 3), WHITE, 2.2)

    def _start(self) -> None:
        track = self._track
        start, along, across = track.path.points[0], track.path.tangents[0], track.path.normals[0]
        columns = 14
        cell = track.half_width * 2 / columns
        for row in range(3):
            for column in range(columns):
                corner = start + across * (column * cell - track.half_width) + along * row * cell
                self._quad((corner, corner + across * cell, corner + (across + along) * cell, corner + along * cell),
                           WHITE if (row + column) % 2 else BLACK, 1.9)
        for place in range(8):
            slot = track.grid_slot(place)
            forward = Vector2(1, 0).rotate_rad(slot.heading)
            right = Vector2(-forward.y, forward.x)
            nose = slot.position + forward * 28
            for corner, u, v in ((nose - right * 18, right * 36, forward * -3), (nose - right * 18, right * 3, forward * -16),
                                 (nose + right * 15, right * 3, forward * -16)):
                self._quad((corner, corner + u, corner + u + v, corner + v), WHITE, 1.9)


class GroundBuilder:
    """The land itself, in stripes, with small things on it that make speed visible."""

    CELL, FAR_CELL, REACH = 70.0, 560.0, 6200.0

    def __init__(self, track: Track, relief: Relief, mesh: MeshBuilder) -> None:
        self._track, self._relief, self._mesh = track, relief, mesh

    def build(self) -> None:
        area, cell, far = self._track.bounds, self.CELL, self.FAR_CELL
        columns, rows = math.ceil(area.w / far), math.ceil(area.h / far)
        steps, border = int(far / cell), int(self.REACH / far)
        for row in range(-border, rows + border):
            for column in range(-border, columns + border):
                x, z = area.x + column * far, area.y + row * far
                if 0 <= row < rows and 0 <= column < columns:
                    for a in range(steps):
                        for b in range(steps):
                            self._cell(x + a * cell, z + b * cell, cell)
                else:
                    self._cell(x, z, far)
        self._details()

    def _cell(self, x: float, z: float, size: float) -> None:
        theme, area = self._track.theme, self._track.bounds
        is_sea = theme.name == "Beach" and not area.inflate(900, 900).collidepoint(x, z)
        if is_sea:
            color = mix(SEA, (255, 255, 255), 0.05 if int((x + z) // size) % 2 else 0)
        else:
            color = theme.ground if int(x // 140) % 2 else theme.ground_alt
        points = [(x, z), (x + size, z), (x + size, z + size), (x, z + size)]
        corners = [Vector3(px, -26 if is_sea else self._height(px, pz), pz) for px, pz in points]
        for ids in ((0, 1, 2), (0, 2, 3)):    # two triangles, since the four corners are not in one plane
            self._mesh.face([corners[i] for i in ids], color)

    def _height(self, x: float, z: float) -> float:
        """Dug out under the road, so that it can never show through."""
        height, spot = self._relief.height(x, z), Vector2(x, z)
        close = any(spot.distance_squared_to(self._track.path.points[i]) < self._track.half_width ** 2
                    for i in self._track.point_grid.near(spot, self._track.half_width))
        return height - 3 if close else height

    def _details(self) -> None:
        track, rng = self._track, Random(f"{self._track.seed}/details")
        paint = {Texture.GRASS: self._tuft, Texture.RIPPLES: self._streak, Texture.PEBBLES: self._pebble,
                 Texture.CRACKS: self._crack, Texture.TILES: self._tile}[track.theme.texture]
        for i in range(0, len(track.path), 2):
            for side in (-1, 1):
                for reach in (130, 480):
                    lateral = side * (track.half_width + 34 + rng.uniform(0, reach))
                    spot = track.path.points[i] + track.path.normals[i] * lateral + Vector2(rng.uniform(-14, 14), 0)
                    if track.distance_to_road(spot) > 30 and not self._is_pit(spot):
                        paint(spot, rng)

    def _is_pit(self, spot: Vector2) -> bool:
        lane = self._track.pit_lane
        return lane is not None and any(spot.distance_to(lane.point(k)) < lane.HALF_WIDTH + lane.SHOP_DEPTH + 10
                                        for k in lane.grid.near(spot, 140))

    def _tuft(self, spot: Vector2, rng: Random) -> None:
        foot, color = self._relief.on(spot), shade(self._track.theme.detail, rng.uniform(0.8, 1.1))
        for _ in range(3):
            lean, size = Vector3(rng.uniform(-4, 4), 0, rng.uniform(-4, 4)), rng.uniform(4, 9)
            turn = Vector3(1.4, 0, 0).rotate_y(rng.uniform(0, 180))
            base = foot + lean * 0.8
            self._mesh.face((base - turn, base + turn, base + lean + Vector3(0, size, 0)), color)

    def _streak(self, spot: Vector2, rng: Random) -> None:
        along, across = Vector2(rng.uniform(18, 46), 0).rotate(rng.uniform(-25, 25)), Vector2(0, rng.uniform(1.5, 3))
        self._mesh.face([self._relief.on(p, 0.8) for p in (spot - along, spot + across, spot + along, spot - across)],
                        self._track.theme.detail)

    def _pebble(self, spot: Vector2, rng: Random) -> None:
        size = rng.uniform(2, 6)
        self._mesh.blob(self._relief.on(spot), size, mix(self._track.theme.detail, (170, 170, 166), rng.random() * 0.6), detail=0, squash=0.7)

    def _crack(self, spot: Vector2, rng: Random) -> None:
        """A thin line of glowing lava."""
        angle = rng.uniform(0, 360)
        for _ in range(rng.randrange(2, 5)):
            angle += rng.uniform(-50, 50)
            along = Vector2(rng.uniform(12, 30), 0).rotate(angle)
            side = Vector2(-along.y, along.x).normalize()
            for width, color, lift in ((5, (120, 48, 34), 0.8), (2, self._track.theme.detail, 1.2)):
                self._mesh.face([self._relief.on(p, lift) for p in (spot - side * width, spot + along - side * width,
                                                                   spot + along + side * width, spot + side * width)], color, glow=0.9)
            spot = spot + along

    def _tile(self, spot: Vector2, rng: Random) -> None:
        size = rng.uniform(14, 26)
        corner = Vector2(spot.x // 35 * 35, spot.y // 35 * 35)
        self._mesh.face([self._relief.on(corner + Vector2(p), 0.8) for p in ((0, 0), (size, 0), (size, size), (0, size))],
                        self._track.theme.detail)


class Roadside:
    """Posts along the road and arrows outside sharp corners, to read the road ahead."""

    SHARP = 1 / 330

    def __init__(self, track: Track, relief: Relief) -> None:
        self._track, self._relief = track, relief

    def meshes(self, stage: Stage) -> list[Mesh]:
        return [self._posts(stage), self._arrows(stage)]

    def _is_free(self, spot: Vector2) -> bool:
        lane = self._track.pit_lane
        return self._track.distance_to_road(spot) > 24 and not (lane and any(
            spot.distance_to(lane.point(k)) < 150 for k in lane.grid.near(spot, 150)))

    def _spots(self, step: int, lateral: float, choose):
        path = self._track.path
        for i in range(0, len(path), step):
            for side in (-1, 1):
                spot = path.points[i] + path.normals[i] * side * (self._track.half_width + lateral)
                if choose(i, side) and self._is_free(spot):
                    yield i, side, spot

    def _posts(self, stage: Stage) -> Mesh:
        shape = MeshBuilder()
        shape.box((-1.1, -2, -1.1), (1.1, 13, 1.1), WHITE)
        shape.box((-1.3, 9, -1.3), (1.3, 11.5, 1.3), (255, 80, 60), glow=0.8)
        mesh = Mesh(stage, shape)
        mesh.place(flatten(placed(self._relief.on(spot)) for _, _, spot in self._spots(10, 32, lambda i, side: True)))
        return mesh

    def _arrows(self, stage: Stage) -> Mesh:
        """The board is a unit wide shape whose arrow points to local right."""
        shape = MeshBuilder()
        shape.box((0.3, -2, -10), (1.3, 8, -8), (90, 94, 104))
        shape.box((0.3, -2, 8), (1.3, 8, 10), (90, 94, 104))
        shape.box((0, 7, -15), (1.4, 25, 15), BLACK)
        for shift in (-9, 0):
            for y0, y1 in ((9, 16), (23, 16)):
                shape.face([(-0.2, y0, shift), (-0.2, y0, shift + 4.5), (-0.2, y1, shift + 10), (-0.2, y1, shift + 5.5)],
                           (255, 206, 60), glow=0.55, inside=(5, 16, 0))
        bend, path = self._track.path.curvatures, self._track.path
        chosen = self._spots(7, 58, lambda i, side: abs(bend[i]) > self.SHARP and bend[i] * side < 0)
        instances = []
        for i, side, spot in chosen:
            t, turn = path.tangents[i], -side    # the bend goes the other way
            forward = Vector3(t.x, 0, t.y)
            right = Vector3(-t.y, 0, t.x) * turn
            instances.append(placed(self._relief.on(spot), forward, right=right))
        mesh = Mesh(stage, shape)
        mesh.place(flatten(instances))
        return mesh


class StartGantry:
    """The arch over the line, with five lamps."""

    LAMPS, FOOT, TOP = 5, 50.0, 74.0

    def __init__(self, track: Track, relief: Relief, stage: Stage, solid: MeshBuilder, title: str) -> None:
        self._stage = stage
        point, along, across = track.path.points[0], track.path.tangents[0], track.path.normals[0]
        self._along, self._across = Vector3(along.x, 0, along.y), Vector3(across.x, 0, across.y)
        reach = track.half_width + 24
        self._base = relief.on(point)
        feet = [relief.on(point + across * reach * side) for side in (-1, 1)]
        for foot in feet:
            self._block(solid, foot, 5, 5, -8, self._base.y + self.TOP - foot.y, (44, 48, 60))
            for y in range(0, int(self.TOP), 12):
                self._block(solid, foot, 5.6, 5.6, y, y + 4, (96, 102, 118))
        self._block(solid, self._base, reach + 6, 4, self.FOOT, self.TOP, (30, 33, 43))
        for i in range(30):
            for row in range(2):
                middle = self._base + self._across * ((i + 0.5) / 15 - 1) * reach
                self._block(solid, middle, reach / 30, 4.4, self.FOOT - 3 - row * 3, self.FOOT - row * 3,
                            WHITE if (i + row) % 2 else BLACK)
        self._sign = stage.texture(self._paint(title, track.title))
        self._reach = reach
        lamp = MeshBuilder()
        lamp.blob((0, 0, 0), 4.6, (255, 255, 255), tint=1, glow=1)
        self._lamp = Mesh(stage, lamp)

    def _block(self, solid: MeshBuilder, foot: Vector3, across: float, along: float, low: float, high: float, color) -> None:
        corners = [foot + self._across * a * across + self._along * b * along for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        solid.prism([c + Vector3(0, low, 0) for c in corners], [c + Vector3(0, high, 0) for c in corners], color)

    @staticmethod
    def _paint(title: str, circuit: str) -> Surface:
        art = Surface((1600, 180), pygame.SRCALPHA)
        art.fill((30, 33, 43))
        pygame.draw.rect(art, (84, 90, 108), (0, 0, 1600, 10))
        pygame.draw.rect(art, (14, 16, 22), (500, 28, 600, 128), border_radius=64)
        for x, words in ((254, title.upper()), (1346, circuit)):
            image = font(fitting_size(words, 62, 430, True), True).render(words, True, WHITE)
            art.blit(image, image.get_rect(center=(x, 94)))
        return art

    def draw(self, lit: int, is_go: bool) -> None:
        high = Vector3(0, self.FOOT + 0.5, 0)
        size = Vector3(0, self.TOP - self.FOOT - 0.5, 0)
        for side in (-1, 1):    # readable from both directions
            corner = self._base + high + self._across * self._reach * side + self._along * 4.3 * side
            self._stage.draw_picture(self._sign, corner, self._across * self._reach * -2 * side, size)
        lamps = []
        for i in range(self.LAMPS):
            color = (90, 235, 110) if is_go else (255, 48, 40) if i < lit else (70, 28, 30)
            spot = self._base + self._across * (i - 2) * self._reach * 0.13 + self._along * -4.5
            lamps.append(placed(spot + Vector3(0, (self.FOOT + self.TOP) / 2 - 0.3, 0), color=color))
        self._lamp.draw_at(flatten(lamps))


class RepairShop:
    WALL, ROOF = (58, 66, 80), (206, 72, 58)
    HEIGHT = 40.0

    def __init__(self, track: Track, relief: Relief, stage: Stage, solid: MeshBuilder, cars: list[Car]) -> None:
        self._stage, self._relief = stage, relief
        lane = track.pit_lane
        near, far = lane.HALF_WIDTH + 8, lane.HALF_WIDTH + lane.SHOP_DEPTH
        ks = list(lane.shop_range)
        for a, b in zip(ks[::4], ks[4::4]):
            foot = [relief.on(lane.point(k, extra)) for k, extra in ((a, near), (b, near), (b, far), (a, far))]
            floor, height = min(p.y for p in foot), self.HEIGHT
            solid.face([p + Vector3(0, 1.2, 0) for p in foot], (92, 98, 110))
            self._slab(solid, foot[2], foot[3], floor - 6, floor + height, self.WALL)
            top = [Vector3(p.x, floor + height + (9 if i < 2 else 0), p.z) for i, p in enumerate(foot)]
            under = [p - Vector3(0, 7, 0) for p in top]
            solid.prism(under, top, self.WALL, top_color=self.ROOF)
            self._slab(solid, foot[0], foot[1], floor + height - 6, floor + height + 8, self.ROOF)
            solid.box(foot[0] - Vector3(2, 6, 2), foot[0] + Vector3(2, height, 2), (200, 204, 212))
        for place, car in enumerate(cars):
            self._box(solid, lane, lane.box_index(place), car.color, car is cars[-1])
        self._sign = stage.texture(self._paint_sign())
        self._signs = []
        for t in (0.2, 0.5, 0.8):
            k = ks[int(len(ks) * t)]
            spot, along = relief.on(lane.point(k, near - 3)), lane.point(k + 1) - lane.point(k - 1)
            along = Vector3(along.x, 0, along.y).normalize() * -lane.side
            self._signs.append((spot + Vector3(0, self.HEIGHT - 9, 0) - along * 13, along * 26))

    @staticmethod
    def _slab(solid: MeshBuilder, a: Vector3, b: Vector3, low: float, high: float, color) -> None:
        depth = (b - a).cross(Vector3(0, 1, 0)).normalize() * 1.5
        foot = [Vector3(p.x, low, p.z) for p in (a - depth, b - depth, b + depth, a + depth)]
        solid.prism(foot, [p + Vector3(0, high - low, 0) for p in foot], color)

    def _box(self, solid: MeshBuilder, lane, k: int, color, is_players: bool) -> None:
        centre = lane.point(k)
        along = (lane.point(k + 1) - lane.point(k - 1)).normalize()
        across = Vector2(-along.y, along.x)

        def flat(x0, x1, z0, z1, paint, lift) -> None:
            solid.face([self._relief.on(centre + along * x + across * z, lift) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], paint)

        if is_players:
            flat(-28, 28, -18, 18, shade(color, 0.55), 2.2)
        for x0, x1, z0, z1 in ((-28, 28, -18, -15), (-28, 28, 15, 18), (-28, -25, -18, 18), (25, 28, -18, 18)):
            flat(x0, x1, z0, z1, color, 2.5)

    @staticmethod
    def _paint_sign() -> Surface:
        art = Surface((256, 256), pygame.SRCALPHA)
        pygame.draw.circle(art, (244, 244, 240), (128, 128), 124)
        draw_icon(art, "wrench", pygame.Rect(40, 40, 176, 176))
        return art

    def draw(self) -> None:
        for corner, across in self._signs:
            self._stage.draw_picture(self._sign, corner, across, Vector3(0, 26, 0))


class Landscape:
    def __init__(self, track: Track, cars: list[Car], stage: Stage, title: str) -> None:
        self.relief = Relief(track.seed, track.theme.name)
        self.air: Atmosphere = atmosphere_of(track.theme.name)
        solid = MeshBuilder()
        GroundBuilder(track, self.relief, solid).build()
        RoadBuilder(track, self.relief, solid).build()
        self.gantry = StartGantry(track, self.relief, stage, solid, title)
        self._shop = RepairShop(track, self.relief, stage, solid, cars) if track.pit_lane else None
        self._land = Mesh(stage, solid)
        self._land.place(flatten([placed((0, 0, 0))]))
        self._shadows = Mesh(stage, self._shadow())
        self._shadows.place(flatten(self._lying(tree) for tree in track.trees))
        self._things = [*Roadside(track, self.relief).meshes(stage), *self._plants(track, stage)]

    def _plants(self, track: Track, stage: Stage) -> list[Mesh]:
        meshes = []
        for kind in PlantKind:
            instances = []
            for tree in track.trees:
                if tree.kind is kind:
                    turn, size = Random(int(tree.position.x * 7 + tree.position.y)).uniform(0, math.tau), tree.radius
                    if kind is PlantKind.BUILDING:
                        turn = 0.0
                    forward = Vector3(math.cos(turn), 0, math.sin(turn)) * size
                    right = Vector3(-math.sin(turn), 0, math.cos(turn)) * size
                    tall = size * (0.9 + (tree.position.x * 13 % 100) / 100 * (0.9 if kind is PlantKind.BUILDING else 0.25))
                    instances.append(placed(self.relief.on(tree.position, -1), forward, (0, tall, 0), right, tree.color))
            if instances:
                mesh = Mesh(stage, plant_mesh(kind))
                mesh.place(flatten(instances))
                meshes.append(mesh)
        return meshes

    @staticmethod
    def _shadow() -> MeshBuilder:
        shape = MeshBuilder()
        shape.disc((0, 0, 0), glow=1, sides=16)
        return shape

    def _lying(self, tree) -> tuple:
        """The shadow of a plant, on the slope and away from the sun."""
        wide = 0.95 if tree.kind is PlantKind.PALM else 0.8
        spot = tree.position + Vector2(-self.air.sun[0], -self.air.sun[2]) * tree.radius * 0.5
        forward, up, right = self.relief.frame(spot, 0, tree.radius * 2)
        return placed(self.relief.on(spot, 2.0), forward * tree.radius * wide * 1.2, up, right * tree.radius * wide, opacity=0.24)

    def draw_shadows(self) -> None:
        self._shadows.draw()

    def draw(self) -> None:
        self._land.draw()
        for mesh in self._things:
            mesh.draw()
        if self._shop:
            self._shop.draw()
