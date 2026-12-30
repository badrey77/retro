from __future__ import annotations

from functools import lru_cache

import pygame
from pygame import Rect, Surface

INK = (250, 240, 218)
MUTED = (206, 184, 152)
ACCENT = (255, 92, 72)
GOLD, BLOOD = (255, 206, 84), (214, 62, 46)
DARK = PANEL = (38, 26, 20)
CARD = (38, 43, 52)
GAIN, LOSS = (112, 214, 128), (255, 128, 112)


REFERENCE = 40    # the font size at which texts are measured


@lru_cache(maxsize=None)
def font(size: int, bold: bool = False, italic: bool = False) -> pygame.font.Font:
    return pygame.font.SysFont("bahnschrift,segoeui,dejavusans,arial", size, bold, italic)


@lru_cache(maxsize=None)
def poster(size: int) -> pygame.font.Font:
    """The letters of wanted posters."""
    return pygame.font.SysFont("rockwellextrabold,rockwell,georgia,bookantiqua,dejavuserif", size, True)


@lru_cache(maxsize=96)
def poster_word(text: str, size: int, color=GOLD, edge=(52, 24, 14)) -> Surface:
    face, w = poster(size), max(2, size // 16)
    inside, dark = face.render(text, True, color), face.render(text, True, edge)
    image = Surface((inside.get_width() + 4 * w, inside.get_height() + 4 * w), pygame.SRCALPHA)
    for dx, dy in ((-w, 0), (w, 0), (0, -w), (0, w), (-w, -w), (w, w), (w, -w), (-w, w), (int(1.6 * w), int(1.9 * w))):
        image.blit(dark, (2 * w + dx, 2 * w + dy))
    image.blit(inside, (2 * w, 2 * w))
    return image


def draw_poster(target: Surface, text: str, position, size: int, color=GOLD, anchor: str = "center", opacity: float = 1.0) -> Rect:
    image = poster_word(text, size, color)
    image.set_alpha(round(255 * max(0.0, min(1.0, opacity))))
    rect = image.get_rect(**{anchor: (int(position[0]), int(position[1]))})
    target.blit(image, rect)
    return rect


def draw_hint(target: Surface, text: str) -> None:
    rect = Rect(0, 0, text_width(text, 18) + 40, 34)
    rect.midbottom = target.get_width() // 2, target.get_height() - 14
    draw_panel(target, rect, 170)
    draw_text(target, text, rect.center, 18, MUTED, "center")


def number(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def draw_text(target: Surface, text: str, position, size: int = 20, color=INK, anchor: str = "topleft",
              bold: bool = False, italic: bool = False, shadow: bool = False) -> Rect:
    image = font(size, bold, italic).render(text, True, color)
    rect = image.get_rect(**{anchor: (int(position[0]), int(position[1]))})
    if shadow:
        dark = font(size, bold, italic).render(text, True, (16, 24, 40))
        dark.set_alpha(150)
        target.blit(dark, rect.move(max(2, size // 22), max(2, size // 22)))
    target.blit(image, rect)
    return rect


def text_width(text: str, size: int, bold: bool = False) -> int:
    return font(size, bold).size(text)[0]


def fitting_size(text: str, size: int, width: int, bold: bool = False) -> int:
    """The largest font size up to the wanted one at which the text is no wider than allowed."""
    usual = text_width(text, REFERENCE, bold)
    if usual * size > width * REFERENCE * 0.97:    # nearly in proportion; loading a font for every size would take too long
        size = min(size, int(width * REFERENCE / max(1, usual)))
        while size > 12 and text_width(text, size, bold) > width:
            size -= 1
    return max(12, size)


@lru_cache(maxsize=32)
def _panel_image(size: tuple[int, int], opacity: int) -> Surface:
    image = Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(image, (*PANEL, opacity), image.get_rect(), border_radius=10)
    return image


def draw_panel(target: Surface, rect: Rect, opacity: int = 190) -> None:
    target.blit(_panel_image(rect.size, opacity), rect)


def wrapped(text: str, size: int, width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        if line and text_width(f"{line} {word}", size) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line]
