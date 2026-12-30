from __future__ import annotations

import math

import pygame
from pygame import Surface


def paint_star(target: Surface, centre, size: float, color, edge) -> None:
    """The badge of a sheriff."""
    points = [(centre[0] + math.sin(i * math.pi / 5) * size * (1 if i % 2 == 0 else 0.46), centre[1] - math.cos(i * math.pi / 5) * size * (1 if i % 2 == 0 else 0.46)) for i in range(10)]
    pygame.draw.polygon(target, edge, [(centre[0] + (x - centre[0]) * 1.13, centre[1] + (y - centre[1]) * 1.13) for x, y in points])
    pygame.draw.polygon(target, color, points)
    for x, y in points[::2]:
        pygame.draw.circle(target, edge, (x, y), max(1, size * 0.15))
        pygame.draw.circle(target, color, (x, y), max(1, size * 0.11))


def paint_icon(size: int) -> Surface:
    """A star in front of the setting sun."""
    art = Surface((512, 512), pygame.SRCALPHA)
    pygame.draw.rect(art, (150, 48, 34), (0, 0, 512, 512), border_radius=96)
    pygame.draw.circle(art, (240, 128, 52), (256, 270), 214)
    pygame.draw.circle(art, (255, 176, 78), (256, 270), 168)
    paint_star(art, (256, 262), 186, (255, 214, 96), (84, 40, 22))
    pygame.draw.circle(art, (84, 40, 22), (256, 262), 52)
    pygame.draw.circle(art, (30, 16, 12), (256, 262), 34)          # a bullet hole
    return pygame.transform.smoothscale(art, (size, size))
