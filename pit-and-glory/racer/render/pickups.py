from __future__ import annotations

import math
from functools import lru_cache

import pygame
from pygame import Rect, Surface, Vector2

from ..race import RaceSession
from ..race.pickups import Pickup
from .camera import Camera
from .icons import draw_icon


@lru_cache(maxsize=None)
def _bubble(color, radius: int) -> Surface:
    zoom = 3
    side = (radius + 9) * 2 * zoom
    art = Surface((side, side), pygame.SRCALPHA)
    centre = (side // 2, side // 2)
    pygame.draw.circle(art, (*color, 70), centre, (radius + 8) * zoom)
    pygame.draw.circle(art, (20, 24, 32, 225), centre, radius * zoom)
    pygame.draw.circle(art, color, centre, radius * zoom, 3 * zoom)
    return pygame.transform.smoothscale(art, (side // zoom, side // zoom))


class HazardRenderer:
    """Oil on the road, fading away in its last seconds."""

    FADE = 3.0

    def __init__(self, session: RaceSession) -> None:
        self._session = session

    def draw(self, target: Surface, camera: Camera) -> None:
        visible = camera.view.inflate(100, 100)
        for slick in self._session.hazards:
            if visible.collidepoint(slick.position):
                image = _slick(round(slick.RADIUS * min(1.0, 0.3 + slick.age * 4)))
                image.set_alpha(int(255 * min(1.0, (slick.LIFETIME - slick.age) / self.FADE)))
                target.blit(image, image.get_rect(center=camera.to_screen(slick.position)))


@lru_cache(maxsize=None)
def _slick(radius: int) -> Surface:
    zoom = 3
    side = radius * 3 * zoom
    art = Surface((side, side), pygame.SRCALPHA)
    middle, size = Vector2(side / 2, side / 2), radius * zoom
    blobs = ((0, 0, 0.78), (20, 0.62, 0.42), (95, 0.70, 0.34), (160, 0.58, 0.46), (235, 0.72, 0.36), (300, 0.60, 0.44))
    for color, shrink in (((18, 16, 24, 235), 1.0), ((62, 50, 92, 235), 0.72), ((30, 26, 42, 235), 0.52)):
        for angle, distance, blob in blobs:
            pygame.draw.circle(art, color, middle + Vector2(size * distance * shrink, 0).rotate(angle), size * blob * shrink)
    pygame.draw.circle(art, (170, 160, 210, 235), middle + Vector2(-0.3, -0.3) * size, size * 0.10)
    return pygame.transform.smoothscale(art, (side // zoom, side // zoom))


class CoinRenderer:
    """Coins that turn, so they catch the eye."""

    def __init__(self, session: RaceSession) -> None:
        self._session = session

    def draw(self, target: Surface, camera: Camera) -> None:
        visible = camera.view.inflate(60, 60)
        for coin in self._session.coins:
            if visible.collidepoint(coin.position):
                turn = abs(math.cos(self._session.time * 2.6 + coin.position.x / 90))
                image = _coin("gold" if coin.is_gold else "silver", int(coin.RADIUS * (2.7 if coin.is_gold else 2)),
                              round(turn * 6) / 6)
                target.blit(image, image.get_rect(center=camera.to_screen(coin.position)))


@lru_cache(maxsize=None)
def _coin(icon: str, size: int, turn: float) -> Surface:
    art = Surface((size, size), pygame.SRCALPHA)
    draw_icon(art, icon, art.get_rect())
    return pygame.transform.smoothscale(art, (max(5, int(size * turn)), size))


class PickupRenderer:
    """Bubbles lying on the road: they pop in, pulse, and blink before vanishing."""

    WARNING = 2.0

    def __init__(self, session: RaceSession) -> None:
        self._session = session

    def draw(self, target: Surface, camera: Camera) -> None:
        visible = camera.view.inflate(100, 100)
        for pickup in self._session.pickups:
            if visible.collidepoint(pickup.position) and self._is_lit(pickup):
                self._draw_pickup(target, camera, pickup)

    def _is_lit(self, pickup: Pickup) -> bool:
        return pickup.remaining > self.WARNING or int(pickup.remaining * 7) % 2 == 0

    def _draw_pickup(self, target: Surface, camera: Camera, pickup: Pickup) -> None:
        growth = min(1.0, pickup.age / 0.25)
        radius = max(4, round((pickup.RADIUS + 1.5 * math.sin(pickup.age * 5)) * growth))
        centre = camera.to_screen(pickup.position)
        bubble = _bubble(pickup.power_up.color, radius)
        target.blit(bubble, bubble.get_rect(center=centre))
        icon = Rect(0, 0, int(radius * 1.35), int(radius * 1.35))
        icon.center = (int(centre.x), int(centre.y))
        draw_icon(target, pickup.power_up.icon, icon)
