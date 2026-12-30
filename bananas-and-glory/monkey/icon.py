from __future__ import annotations

import math

import pygame
from pygame import Surface


def paint_icon(size: int) -> Surface:
    """The monkey's face, and what it is after."""
    art = Surface((512, 512), pygame.SRCALPHA)
    fur, face, dark = (134, 82, 44), (240, 196, 146), (40, 26, 20)
    pygame.draw.rect(art, (46, 140, 84), (0, 0, 512, 512), border_radius=96)
    for x in (92, 420):
        pygame.draw.circle(art, fur, (x, 226), 70)
        pygame.draw.circle(art, face, (x, 226), 42)
    pygame.draw.circle(art, fur, (256, 220), 168)
    for x in (200, 312):
        pygame.draw.circle(art, face, (x, 206), 76)
    pygame.draw.ellipse(art, face, (136, 218, 240, 150))
    for x in (206, 306):
        pygame.draw.circle(art, (255, 255, 255), (x, 204), 36)
        pygame.draw.circle(art, dark, (x + 4, 210), 20)
    pygame.draw.ellipse(art, dark, (232, 256, 48, 26))
    outer = [(256 + 190 * math.cos(a), 300 + 172 * math.sin(a)) for a in (0.12 + i * 0.145 for i in range(21))]
    inner = [(256 + 190 * math.cos(a), 300 + 72 * math.sin(a)) for a in (3.02 - i * 0.145 for i in range(21))]
    pygame.draw.polygon(art, (255, 220, 50), outer + inner)
    pygame.draw.polygon(art, (120, 80, 20), outer + inner, 10)
    return pygame.transform.smoothscale(art, (size, size))
