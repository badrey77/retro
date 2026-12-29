from __future__ import annotations

import math

import pygame
from pygame import Surface


def paint_icon(size: int) -> Surface:
    """A red fist in front of a flash."""
    art = Surface((512, 512), pygame.SRCALPHA)
    pygame.draw.rect(art, (34, 40, 78), (0, 0, 512, 512), border_radius=96)
    points = [(256 + (236 if i % 2 else 142) * math.sin(i * math.pi / 11), 256 - (236 if i % 2 else 142) * math.cos(i * math.pi / 11)) for i in range(22)]
    pygame.draw.polygon(art, (255, 206, 84), points)
    dark, red, light = (110, 22, 24), (214, 52, 44), (240, 98, 80)
    pygame.draw.rect(art, dark, (186, 318, 140, 104), border_radius=18)
    pygame.draw.rect(art, (244, 242, 236), (196, 340, 120, 70), border_radius=12)
    pygame.draw.rect(art, dark, (128, 130, 256, 212), border_radius=54)
    for i in range(4):
        pygame.draw.rect(art, light if i % 2 else red, (138 + i * 60, 140, 56, 128), border_radius=26)
    pygame.draw.rect(art, red, (138, 212, 236, 120), border_radius=44)
    pygame.draw.rect(art, dark, (132, 222, 164, 66), border_radius=33)
    pygame.draw.rect(art, light, (140, 230, 148, 50), border_radius=25)
    return pygame.transform.smoothscale(art, (size, size))
