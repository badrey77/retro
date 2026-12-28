"""Pieces that several screens share."""
from __future__ import annotations

import math
from functools import lru_cache

import pygame
from pygame import Surface, Vector3

from ..history import PLANES
from ..ui import MUTED, draw_text, font, wrapped
from ..view.planes import PROPELLERS, plane_parts, propeller
from ..view.stage import HOME, Eye, Mesh, Stage, flatten, placed

__all__ = ["GOLD", "headline", "plane_portrait", "wrapped", "star_points", "draw_stars", "draw_bars"]

GOLD = (255, 214, 72)


@lru_cache(maxsize=8)
def headline(text: str, size: int, top=(255, 246, 214), low=(255, 178, 50), edge=(24, 34, 62)) -> Surface:
    """Large slanted letters, shaded from top to bottom, with a dark edge."""
    letters = font(size, True, True).render(text, True, (255, 255, 255)).convert_alpha()
    w, h = letters.get_size()
    shade = Surface((1, 2), pygame.SRCALPHA)
    shade.set_at((0, 0), (*top, 255))
    shade.set_at((0, 1), (*low, 255))
    letters.blit(pygame.transform.smoothscale(shade, (w, h)), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    dark = font(size, True, True).render(text, True, edge).convert_alpha()
    r = max(3, size // 18)
    image = Surface((w + r * 4, h + r * 4), pygame.SRCALPHA)
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + 1:
                image.blit(dark, (r + dx + r // 2, r + dy + r))
    image.blit(letters, (r, r))
    return image


def plane_portrait(stage: Stage, key: str, size: tuple[int, int], is_yellow: bool = False) -> Surface:
    def draw() -> None:
        for shape in plane_parts(key, is_yellow).values():
            Mesh(stage, shape).draw_at(HOME)
        stage.translucent()
        Mesh(stage, propeller()).draw_at(flatten(placed((x, y, z), up=(0, r, 0), right=(0, 0, r), opacity=0.34) for x, y, z, r in PROPELLERS[key]))

    plane = PLANES[key]
    way = Vector3(0.85, 0.42, 0.95).normalize()
    return stage.portrait(size, Eye(way * max(plane.span, plane.length) * 1.22, -way, 30), (key, size, is_yellow), draw)


def star_points(x: float, y: float, r: float) -> list[tuple[float, float]]:
    return [(x + math.sin(i * math.pi / 5) * r * (1 if i % 2 == 0 else 0.45), y - math.cos(i * math.pi / 5) * r * (1 if i % 2 == 0 else 0.45)) for i in range(10)]


def draw_stars(target: Surface, place: tuple[float, float], count: int, r: float = 9, of: int = 3) -> None:
    for i in range(of):
        points = star_points(place[0] + i * r * 2.4, place[1], r)
        if i < count:
            pygame.draw.polygon(target, GOLD, points)
        else:
            pygame.draw.polygon(target, (104, 112, 124), points, 2)


def draw_bars(target: Surface, key: str, x: int, y: int, width: int, gap: int = 23) -> None:
    """What an aircraft can do, from the slowest to the best of the war."""
    plane = PLANES[key]
    rows = (("Speed", (plane.top_speed - 100) / 145), ("Climb", (plane.climb - 6) / 19), ("Turning", (2700 - plane.drag_in_turns) / 1500),
            ("Firepower", (sum(g.count * g.rate * g.damage for g in plane.guns) / 1100) ** 0.5), ("Sturdiness", (plane.toughness - 30) / 65))
    for i, (label, share) in enumerate(rows):
        draw_text(target, label, (x, y + i * gap), 16, MUTED)
        pygame.draw.rect(target, (12, 15, 20), (x + 88, y + i * gap + 6, width - 88, 8), border_radius=4)
        pygame.draw.rect(target, GOLD, (x + 88, y + i * gap + 6, (width - 88) * max(0.06, min(1.0, share)), 8), border_radius=4)
