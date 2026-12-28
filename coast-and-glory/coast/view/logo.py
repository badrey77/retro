"""The sign of the game: a sun that sets into the sea, palms, and the name in front of it."""
from __future__ import annotations

import math

import pygame
from pygame import Surface

from ..color import mix
from ..ui import font

FINE = 2


def _word(text: str, size: int, high, low) -> Surface:
    """Letters that change their colour from top to bottom, with a dark body that gives them depth."""
    face = font(size * FINE, True, True).render(text, True, (255, 255, 255)).convert_alpha()
    wide, tall = face.get_size()
    paint = Surface((wide, tall), pygame.SRCALPHA)
    for y in range(tall):
        t = max(0.0, min(1.0, (y / tall - 0.22) / 0.56))
        paint.fill((*mix(high, low, t), 255), (0, y, wide, 1))
    band = int(tall * 0.53)
    paint.fill((255, 255, 255, 255), (0, band, wide, max(2, tall // 60)))
    paint.blit(face, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    depth, edge = 9 * FINE, 4 * FINE
    art = Surface((wide + 2 * edge + depth, tall + 2 * edge + depth), pygame.SRCALPHA)
    mask = pygame.mask.from_surface(face)
    dark, navy = mask.to_surface(setcolor=(120, 24, 74, 255), unsetcolor=(0, 0, 0, 0)), mask.to_surface(setcolor=(24, 20, 58, 255), unsetcolor=(0, 0, 0, 0))
    for i in range(depth, 0, -1):
        for dx, dy in ((-edge, 0), (edge, 0), (0, -edge), (0, edge)):
            if i in (depth, 1):
                art.blit(navy, (edge + i + dx, edge + i + dy))
        art.blit(dark, (edge + i, edge + i))
    for k in range(16):
        a = k * math.tau / 16
        art.blit(navy, (edge + edge * math.cos(a), edge + edge * math.sin(a)))
    art.blit(paint, (edge, edge))
    return art


def _palm(art: Surface, x: float, y: float, tall: float, lean: float) -> None:
    color, top = (24, 20, 58), (x + tall * lean, y - tall)
    way = [(x + tall * lean * t * t, y - tall * t) for t in (i / 12 for i in range(13))]
    for i, (a, b) in enumerate(zip(way, way[1:])):
        pygame.draw.line(art, color, a, b, int(tall * (0.075 - 0.003 * i)))
    for angle in (-172, -140, -105, -70, -35, -5, 22, 160):
        a, r = math.radians(angle), tall * 0.46
        tip = top[0] + math.cos(a) * r, top[1] + math.sin(a) * r * 0.7 + r * 0.36
        bend = top[0] + math.cos(a) * r * 0.55, top[1] + math.sin(a) * r * 0.62 - r * 0.14
        pygame.draw.polygon(art, color, [top, (bend[0], bend[1] - tall * 0.05), tip, (bend[0], bend[1] + tall * 0.05)])


def paint_logo() -> Surface:
    """1000 wide and 400 high."""
    wide, tall = 1000 * FINE, 400 * FINE
    art, sun = Surface((wide, tall), pygame.SRCALPHA), Surface((wide, tall), pygame.SRCALPHA)
    middle, r = (wide // 2, 196 * FINE), 186 * FINE
    pygame.draw.circle(sun, (24, 20, 58), middle, r + 7 * FINE)
    for y in range(-r, r):
        half = math.sqrt(r * r - y * y)
        t = (y + r) / (2 * r)
        color = mix((255, 236, 110), (255, 128, 84), t * 1.6) if t < 0.62 else mix((255, 128, 84), (226, 44, 128), (t - 0.62) / 0.38)
        is_gap = t > 0.5 and (t - 0.5) * 13 % 1 < 0.10 + (t - 0.5) * 0.7
        pygame.draw.line(sun, (64, 32, 104) if is_gap else color, (middle[0] - half, middle[1] + y), (middle[0] + half, middle[1] + y))
    art.blit(sun, (0, 0))
    _palm(art, middle[0] - 188 * FINE, 330 * FINE, 236 * FINE, -0.14), _palm(art, middle[0] + 196 * FINE, 330 * FINE, 262 * FINE, 0.16), _palm(art, middle[0] + 236 * FINE, 334 * FINE, 168 * FINE, 0.3)
    coast, glory = _word("COAST", 168, (255, 250, 214), (255, 176, 40)), _word("& GLORY", 112, (255, 255, 255), (120, 214, 250))
    art.blit(coast, coast.get_rect(center=(middle[0] - 26 * FINE, 176 * FINE)))
    art.blit(glory, glory.get_rect(center=(middle[0] + 60 * FINE, 300 * FINE)))
    return pygame.transform.smoothscale(art, (1000, 400))
