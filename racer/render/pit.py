from __future__ import annotations

import pygame
from pygame import Rect, Surface, Vector2

from ..race import RaceSession
from .camera import Camera
from .icons import draw_icon
from .sprites import shade


class PitRenderer:
    """The boxes under the cars and the repair shop roof above them."""

    WALL = (58, 66, 80)
    ROOF = (206, 72, 58)
    BOX = Vector2(56, 36)

    def __init__(self, session: RaceSession) -> None:
        self._session = session
        self._lane = session.track.pit_lane
        if self._lane:
            inner, outer = self._lane.HALF_WIDTH + 6, self._lane.HALF_WIDTH + self._lane.SHOP_DEPTH
            self._inner = [self._lane.point(k, inner) for k in self._lane.shop_range]
            self._outer = [self._lane.point(k, outer) for k in self._lane.shop_range]
            corners = self._inner + self._outer
            left, top = min(p.x for p in corners), min(p.y for p in corners)
            self._area = Rect(left, top, max(p.x for p in corners) - left, max(p.y for p in corners) - top)

    def draw_boxes(self, target: Surface, camera: Camera) -> None:
        if not self._lane or not camera.view.colliderect(self._area.inflate(300, 300)):
            return
        for place, car in enumerate(self._session.cars):
            k = self._lane.box_index(place)
            centre = self._lane.point(k)
            along = (self._lane.point(k + 1) - self._lane.point(k - 1)).normalize() * self.BOX.x / 2
            across = Vector2(-along.y, along.x).normalize() * self.BOX.y / 2
            corners = [camera.to_screen(centre + a * along + b * across) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if car is self._session.player:
                pygame.draw.polygon(target, shade(car.color, 0.55), corners)
            pygame.draw.polygon(target, car.color, corners, 4 if car is self._session.player else 2)

    def draw_roof(self, target: Surface, camera: Camera) -> None:
        if not self._lane or not camera.view.colliderect(self._area.inflate(60, 60)):
            return
        inner = [camera.to_screen(p) for p in self._inner]
        outer = [camera.to_screen(p) for p in self._outer]
        pygame.draw.polygon(target, self.WALL, inner + outer[::-1])
        middle = [a.lerp(b, 0.5) for a, b in zip(inner, outer)]
        eaves = [a.lerp(b, 0.07) for a, b in zip(inner, outer)], [a.lerp(b, 0.93) for a, b in zip(inner, outer)]
        pygame.draw.polygon(target, self.ROOF, eaves[0][1:-1] + middle[1:-1][::-1])
        pygame.draw.polygon(target, shade(self.ROOF, 0.8), eaves[1][1:-1] + middle[1:-1][::-1])
        for t in (0.2, 0.5, 0.8):
            spot = middle[int(len(middle) * t)]
            pygame.draw.circle(target, (244, 244, 240), spot, 27)
            draw_icon(target, "wrench", Rect(int(spot.x) - 19, int(spot.y) - 19, 38, 38))
