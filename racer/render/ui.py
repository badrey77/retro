from __future__ import annotations

from functools import lru_cache

import pygame
from pygame import Rect, Surface, Vector2

from ..track import Track

INK = (244, 244, 240)
MUTED = (176, 182, 190)
ACCENT = (255, 92, 72)
DARK = PANEL = (22, 26, 32)


@lru_cache(maxsize=None)
def font(size: int, bold: bool = False) -> pygame.font.Font:
    return pygame.font.SysFont("bahnschrift,segoeui,dejavusans,arial", size, bold)


def draw_text(target: Surface, text: str, position, size: int = 20, color=INK, anchor: str = "topleft",
              bold: bool = False) -> Rect:
    image = font(size, bold).render(text, True, color)
    rect = image.get_rect(**{anchor: (int(position[0]), int(position[1]))})
    target.blit(image, rect)
    return rect


@lru_cache(maxsize=32)
def _panel_image(size: tuple[int, int], opacity: int) -> Surface:
    image = Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(image, (*PANEL, opacity), image.get_rect(), border_radius=10)
    return image


def draw_panel(target: Surface, rect: Rect, opacity: int = 190) -> None:
    target.blit(_panel_image(rect.size, opacity), rect)


def format_time(seconds: float | None) -> str:
    if seconds is None:
        return "-:--.--"
    hundredths = int(seconds * 100)
    return f"{hundredths // 6000}:{hundredths // 100 % 60:02d}.{hundredths % 100:02d}"


class TrackMap:
    """A circuit outline scaled to fit a rectangle; used by the menu and the minimap."""

    def __init__(self, track: Track, rect: Rect, road_width: int = 6) -> None:
        self.rect = rect
        xs, ys = [p.x for p in track.path.points], [p.y for p in track.path.points]
        middle = Vector2(min(xs) + max(xs), min(ys) + max(ys)) / 2
        inner = rect.inflate(-28, -28)
        self._scale = min(inner.w / (max(xs) - min(xs)), inner.h / (max(ys) - min(ys)))
        self._middle = middle
        self._image = self._paint(track, road_width)

    def locate(self, world: Vector2) -> Vector2:
        return (world - self._middle) * self._scale + Vector2(self.rect.center)

    def _paint(self, track: Track, width: int) -> Surface:
        zoom = 3
        art = Surface((self.rect.w * zoom, self.rect.h * zoom), pygame.SRCALPHA)
        corner = Vector2(self.rect.topleft)
        points = [(self.locate(p) - corner) * zoom for p in track.path.points]
        for color, size in (((12, 14, 18), width + 4), ((226, 228, 230), width)):
            for a, b in zip(points, points[1:] + points[:1]):
                pygame.draw.line(art, color, a, b, size * zoom)
                pygame.draw.circle(art, color, a, size * zoom / 2)
        across = track.path.normals[0] * (width + 3) * zoom
        pygame.draw.line(art, ACCENT, points[0] - across, points[0] + across, 3 * zoom)
        return pygame.transform.smoothscale(art, self.rect.size)

    def draw(self, target: Surface) -> None:
        target.blit(self._image, self.rect)
