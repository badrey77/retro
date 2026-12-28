from __future__ import annotations

import math
from collections import OrderedDict
from random import Random

import pygame
from pygame import Rect, Surface, Vector2

from ..track import Track
from ..track.theme import Texture
from .camera import Camera

ChunkKey = tuple[int, int]


class GroundRenderer:
    """Paints the world into square chunks on demand.

    A full-size image of a circuit would need well over 100 MB. Chunks keep memory bounded, are
    drawn at double size and scaled down for smooth edges, and can hold skid marks permanently.
    """

    CHUNK = 512
    OVERSAMPLE = 2
    MAX_CHUNKS = 80
    KERB_CURVATURE = 1 / 620

    def __init__(self, track: Track) -> None:
        self._track = track
        self._theme = track.theme
        self._chunks: OrderedDict[ChunkKey, Surface] = OrderedDict()
        path, half = track.path, track.half_width
        self._bands = {width: (path.offset(-width), path.offset(width))
                       for width in (half + 26, half + 13, half, half - 5, half - 9)}

    def draw(self, target: Surface, camera: Camera) -> None:
        view = camera.view
        for key in self._keys(view):
            target.blit(self._chunk(key), (key[0] * self.CHUNK - view.x, key[1] * self.CHUNK - view.y))
        self._prepare_one(view.inflate(self.CHUNK, self.CHUNK))

    def warm_up(self, view: Rect) -> None:
        for key in self._keys(view.inflate(self.CHUNK, self.CHUNK)):
            self._chunk(key)

    def stamp_skid(self, start: Vector2, end: Vector2) -> None:
        """Permanently darken the ground along a short tyre mark."""
        area = Rect(min(start.x, end.x) - 3, min(start.y, end.y) - 3,
                    abs(start.x - end.x) + 7, abs(start.y - end.y) + 7)
        for key in self._keys(area):
            chunk = self._chunks.get(key)
            if chunk is None:
                continue
            mark = Surface(area.size)
            mark.fill((255, 255, 255))
            pygame.draw.line(mark, (212, 212, 212), start - area.topleft, end - area.topleft, 4)
            origin = (area.x - key[0] * self.CHUNK, area.y - key[1] * self.CHUNK)
            chunk.blit(mark, origin, special_flags=pygame.BLEND_MULT)

    def _keys(self, rect: Rect) -> list[ChunkKey]:
        size = self.CHUNK
        return [(x, y) for y in range(rect.top // size, (rect.bottom - 1) // size + 1)
                for x in range(rect.left // size, (rect.right - 1) // size + 1)]

    def _prepare_one(self, area: Rect) -> None:
        """Build at most one upcoming chunk per frame to avoid hitches while scrolling."""
        for key in self._keys(area):
            if key not in self._chunks:
                self._chunk(key)
                return

    def _chunk(self, key: ChunkKey) -> Surface:
        if key not in self._chunks:
            self._chunks[key] = self._paint(key)
            if len(self._chunks) > self.MAX_CHUNKS:
                self._chunks.popitem(last=False)
        self._chunks.move_to_end(key)
        return self._chunks[key]

    def _paint(self, key: ChunkKey) -> Surface:
        scale, size = self.OVERSAMPLE, self.CHUNK
        canvas = Surface((size * scale, size * scale))
        origin = Vector2(key) * size
        self._paint_ground(canvas, key)
        area = Rect(origin, (size, size)).inflate(420, 420)
        indices = sorted(set(self._track.point_grid.within(area)))
        half = self._track.half_width
        theme = self._theme
        if indices:
            self._paint_pit_border(canvas, origin, area)
            self._paint_band(canvas, origin, indices, half + 26, theme.shoulder)
            self._paint_kerbs(canvas, origin, indices)
            self._paint_band(canvas, origin, indices, half, theme.asphalt)
            self._paint_band(canvas, origin, indices, half - 5, (228, 228, 222))
            self._paint_band(canvas, origin, indices, half - 9, theme.asphalt)
            self._paint_groove(canvas, origin, indices)
            self._paint_start(canvas, origin)
            self._paint_pit_surface(canvas, origin, area)
        return pygame.transform.smoothscale(canvas, (size, size)).convert()

    def _paint_ground(self, canvas: Surface, key: ChunkKey) -> None:
        theme, scale = self._theme, self.OVERSAMPLE
        canvas.fill(theme.ground)
        stripe = self.CHUNK // 4 * scale
        for x in range(0, canvas.get_width(), stripe * 2):
            canvas.fill(theme.ground_alt, (x, 0, stripe, canvas.get_height()))
        rng = Random(f"{self._track.seed}/{key}")
        if theme.texture is Texture.TILES:
            for at in range(0, canvas.get_width(), canvas.get_width() // 16):
                pygame.draw.line(canvas, theme.detail, (at, 0), (at, canvas.get_height()), 2)
                pygame.draw.line(canvas, theme.detail, (0, at), (canvas.get_width(), at), 2)
            return
        paint = {Texture.GRASS: self._grass, Texture.RIPPLES: self._ripple, Texture.PEBBLES: self._pebble,
                 Texture.CRACKS: self._crack}[theme.texture]
        for _ in range(16 if theme.texture is Texture.CRACKS else 70):
            x, y = rng.randrange(8, canvas.get_width() - 24), rng.randrange(8, canvas.get_height() - 16)
            paint(canvas, x, y, rng)

    def _grass(self, canvas: Surface, x: int, y: int, rng: Random) -> None:
        for blade in range(3):
            pygame.draw.line(canvas, self._theme.detail, (x + blade * 6, y + 8), (x + blade * 7 - 1, y), 2)

    def _ripple(self, canvas: Surface, x: int, y: int, rng: Random) -> None:
        width = rng.randrange(24, 70)
        points = [(x + width * i / 6, y + 4 * math.sin(i * math.pi / 3)) for i in range(7)]
        pygame.draw.lines(canvas, self._theme.detail, False, points, 2)

    def _pebble(self, canvas: Surface, x: int, y: int, rng: Random) -> None:
        size = rng.randrange(3, 8)
        pygame.draw.ellipse(canvas, self._theme.detail, (x, y + 2, size * 2, size * 1.5))
        pygame.draw.ellipse(canvas, self._theme.ground_alt, (x, y, size * 2 - 2, size * 1.3))

    def _crack(self, canvas: Surface, x: int, y: int, rng: Random) -> None:
        """A thin line of glowing lava."""
        points = [Vector2(x, y)]
        angle = rng.uniform(0, 360)
        for _ in range(rng.randrange(3, 7)):
            angle += rng.uniform(-50, 50)
            points.append(points[-1] + Vector2(rng.uniform(12, 30), 0).rotate(angle))
        pygame.draw.lines(canvas, (120, 48, 34), False, points, 8)
        pygame.draw.lines(canvas, self._theme.detail, False, points, 3)

    def _paint_band(self, canvas: Surface, origin: Vector2, indices: list[int], width: float, color) -> None:
        for i in indices:
            pygame.draw.polygon(canvas, color, self._quad(origin, i, *self._bands[width]))

    def _quad(self, origin: Vector2, i: int, left: list[Vector2], right: list[Vector2]) -> list[Vector2]:
        j = (i + 1) % len(left)
        return [(p - origin) * self.OVERSAMPLE for p in (left[i], left[j], right[j], right[i])]

    def _pit_quads(self, origin: Vector2, area: Rect, width: float, beyond: float):
        """Pieces of the pit lane in an area, where it is more than some way off the centreline."""
        lane = self._track.pit_lane
        if lane is None:
            return
        for k in sorted(set(lane.grid.within(area))):
            if k + 1 < lane.count and abs(lane.offsets[k]) > beyond:
                corners = (lane.point(k, -width), lane.point(k + 1, -width), lane.point(k + 1, width),
                           lane.point(k, width))
                yield k, [(p - origin) * self.OVERSAMPLE for p in corners]

    def _paint_pit_border(self, canvas: Surface, origin: Vector2, area: Rect) -> None:
        half = self._track.pit_lane.HALF_WIDTH if self._track.pit_lane else 0
        for width, color in ((half + 16, self._theme.shoulder), (half, (228, 228, 222))):
            for _, quad in self._pit_quads(origin, area, width, 60):
                pygame.draw.polygon(canvas, color, quad)

    def _paint_pit_surface(self, canvas: Surface, origin: Vector2, area: Rect) -> None:
        """A bluish lane that crosses the road's edge line, with arrows on the way in."""
        lane = self._track.pit_lane
        blue = tuple(int(c * 0.72 + b * 0.28) for c, b in zip(self._theme.asphalt, (60, 120, 220)))
        for _, quad in self._pit_quads(origin, area, (lane.HALF_WIDTH if lane else 0) - 4, 44):
            pygame.draw.polygon(canvas, blue, quad)
        for k, _ in self._pit_quads(origin, area, 1, 50):
            if k % 5 == 0 and k * self._track.config.spacing < lane.RAMP:
                tip = lane.point(k)
                forward = (lane.point(k + 1) - tip).normalize()
                side = Vector2(-forward.y, forward.x)
                arrow = (tip + forward * 14, tip - forward * 4 + side * 20, tip - forward * 14 + side * 20, tip + forward * 3,
                         tip - forward * 14 - side * 20, tip - forward * 4 - side * 20)
                pygame.draw.polygon(canvas, (236, 240, 246), [(p - origin) * self.OVERSAMPLE for p in arrow])

    def _paint_kerbs(self, canvas: Surface, origin: Vector2, indices: list[int]) -> None:
        half = self._track.half_width
        curvatures = self._track.path.curvatures
        for i in indices:
            if abs(curvatures[i]) > self.KERB_CURVATURE:
                color = self._theme.kerb[i // 2 % 2]
                pygame.draw.polygon(canvas, color, self._quad(origin, i, *self._bands[half + 13]))

    def _paint_groove(self, canvas: Surface, origin: Vector2, indices: list[int]) -> None:
        """Darker rubbered-in strip along the racing line."""
        line = self._track.racing_line.points
        for i in indices:
            a, b = line[i], line[(i + 1) % len(line)]
            direction = b - a
            side = Vector2(-direction.y, direction.x).normalize() * 21
            quad = [(p - origin) * self.OVERSAMPLE for p in (a - side, b - side, b + side, a + side)]
            pygame.draw.polygon(canvas, self._theme.groove, quad)

    def _paint_start(self, canvas: Surface, origin: Vector2) -> None:
        track, scale = self._track, self.OVERSAMPLE
        start, along, across = track.path.points[0], track.path.tangents[0], track.path.normals[0]

        def box(corner: Vector2, u: Vector2, v: Vector2, color, width: int = 0) -> None:
            points = [(p - origin) * scale for p in (corner, corner + u, corner + u + v, corner + v)]
            pygame.draw.polygon(canvas, color, points, width)

        columns = 14
        cell = track.half_width * 2 / columns
        for row in range(3):
            for column in range(columns):
                color = (242, 242, 238) if (row + column) % 2 else (28, 28, 32)
                corner = start + across * (column * cell - track.half_width) + along * row * cell
                box(corner, across * cell, along * cell, color)
        for place in range(8):
            slot = track.grid_slot(place)
            forward = Vector2(1, 0).rotate_rad(slot.heading)
            right = Vector2(-forward.y, forward.x)
            nose = slot.position + forward * 28
            box(nose - right * 18, right * 36, -forward * 3, (228, 228, 222))
            for sign in (-1, 1):
                box(nose + right * 18 * sign, right * 3, -forward * 16, (228, 228, 222))
