from __future__ import annotations

import math
from functools import lru_cache

import pygame
from pygame import Rect, Surface

INK, MUTED = (244, 242, 252), (176, 172, 200)
ACCENT, GOLD, GLORY = (255, 78, 98), (255, 206, 84), (96, 232, 255)
GAIN, LOSS = (104, 232, 140), (255, 96, 92)
PANEL = (14, 12, 24)


@lru_cache(maxsize=None)
def font(size: int, bold: bool = False) -> pygame.font.Font:
    return pygame.font.SysFont("bahnschrift,segoeui,dejavusans,arial", size, bold)


@lru_cache(maxsize=None)
def poster(size: int) -> pygame.font.Font:
    """The letters on tour posters."""
    return pygame.font.SysFont("impact,haettenschweiler,franklingothicheavy,dejavusanscondensed", size)


@lru_cache(maxsize=512)
def _word(text: str, size: int, color, bold: bool, is_poster: bool) -> Surface:
    return (poster(size) if is_poster else font(size, bold)).render(text, True, color)


def draw_text(target: Surface, text: str, position, size: int = 20, color=INK, anchor: str = "topleft", bold: bool = False,
              is_poster: bool = False, opacity: float = 1.0, shadow: bool = True) -> Rect:
    rect = None
    for shade, shift in (((0, 0, 0), max(1, size // 18)), (tuple(color), 0)) if shadow else ((tuple(color), 0),):
        image = _word(text, size, shade, bold, is_poster)
        image.set_alpha(round(255 * max(0.0, min(1.0, opacity)) * (0.7 if shift else 1)))
        rect = image.get_rect(**{anchor: (int(position[0]), int(position[1]))}).move(shift, shift)
        target.blit(image, rect)
    return rect


@lru_cache(maxsize=48)
def _panel_image(size: tuple[int, int], opacity: int, color, edge) -> Surface:
    image = Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(image, (*color, opacity), image.get_rect(), border_radius=12)
    if edge:
        pygame.draw.rect(image, edge, image.get_rect(), 3, border_radius=12)
    return image


def draw_panel(target: Surface, rect: Rect, opacity: int = 190, color=PANEL, edge=None) -> None:
    target.blit(_panel_image(rect.size, opacity, color, edge), rect)


def draw_bar(target: Surface, rect: Rect, share: float, color) -> None:
    pygame.draw.rect(target, (10, 9, 18, 190), rect, border_radius=rect.h // 2)
    inside = rect.inflate(-4, -4)
    inside.w = int(inside.w * max(0.0, min(1.0, share)))
    if inside.w > 2:
        pygame.draw.rect(target, color, inside, border_radius=inside.h // 2)


def draw_star(target: Surface, centre, size: float, is_won: bool) -> None:
    points = [(centre[0] + math.sin(i * math.pi / 5) * size * (0.45 if i % 2 else 1), centre[1] - math.cos(i * math.pi / 5) * size * (0.45 if i % 2 else 1)) for i in range(10)]
    if is_won:
        pygame.draw.polygon(target, GOLD, points)
    else:
        pygame.draw.polygon(target, (10, 9, 18, 170), points)
        pygame.draw.polygon(target, (120, 116, 146), points, 2)


def draw_stars(target: Surface, centre, count: int, size: float, most: int = 5) -> None:
    for i in range(most):
        draw_star(target, (centre[0] + (i - (most - 1) / 2) * size * 2.3, centre[1]), size, i < count)


def draw_hint(target: Surface, text: str) -> None:
    rect = Rect(0, 0, font(18).size(text)[0] + 40, 34)
    rect.midbottom = target.get_width() // 2, target.get_height() - 12
    draw_panel(target, rect, 190)
    draw_text(target, text, rect.center, 18, MUTED, "center", shadow=False)


def number(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def wrapped(text: str, size: int, width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        if line and font(size).size(f"{line} {word}")[0] > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line]
