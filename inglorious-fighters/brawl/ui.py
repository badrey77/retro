from __future__ import annotations

from functools import lru_cache

import pygame
from pygame import Rect, Surface

INK = (244, 244, 240)
MUTED = (176, 182, 190)
ACCENT = (255, 92, 72)
DARK = PANEL = (22, 26, 32)
CARD = (38, 43, 52)
GAIN, LOSS = (112, 214, 128), (255, 128, 112)


REFERENCE = 40    # the font size at which texts are measured


@lru_cache(maxsize=None)
def font(size: int, bold: bool = False, italic: bool = False) -> pygame.font.Font:
    return pygame.font.SysFont("bahnschrift,segoeui,dejavusans,arial", size, bold, italic)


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
