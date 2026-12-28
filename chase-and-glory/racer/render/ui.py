from __future__ import annotations

from functools import lru_cache

import pygame
from pygame import Rect, Surface, Vector2

from ..garage import CarStats, Stat
from ..track import Track

INK = (244, 244, 240)
MUTED = (176, 182, 190)
ACCENT = (255, 92, 72)
DARK = PANEL = (22, 26, 32)
CARD = (38, 43, 52)
GAIN, LOSS = (112, 214, 128), (255, 128, 112)


@lru_cache(maxsize=None)
def font(size: int, bold: bool = False) -> pygame.font.Font:
    return pygame.font.SysFont("bahnschrift,segoeui,dejavusans,arial", size, bold)


def draw_text(target: Surface, text: str, position, size: int = 20, color=INK, anchor: str = "topleft",
              bold: bool = False) -> Rect:
    image = font(size, bold).render(text, True, color)
    rect = image.get_rect(**{anchor: (int(position[0]), int(position[1]))})
    target.blit(image, rect)
    return rect


def text_width(text: str, size: int, bold: bool = False) -> int:
    return font(size, bold).size(text)[0]


def fitting_size(text: str, size: int, width: int, bold: bool = False) -> int:
    """The largest font size up to the wanted one at which the text is no wider than allowed."""
    while size > 12 and text_width(text, size, bold) > width:
        size -= 1
    return size


def draw_stat(target: Surface, stat: Stat, value: int, usual: int, rect: Rect) -> None:
    """A labelled bar of ten blocks. A difference from the usual value is written out and coloured."""
    change = value - usual
    color = GAIN if change > 0 else LOSS if change < 0 else INK
    draw_text(target, stat.label, rect.topleft, 22)
    draw_text(target, f"{value} ({change:+d})" if change else str(value), rect.topright, 22, color, "topright", True)
    width = (rect.w + 6) / CarStats.MAX
    for i in range(CarStats.MAX):
        block = Rect(int(rect.x + i * width), rect.y + 34, int(width) - 6, 18)
        pygame.draw.rect(target, color if i < value else (74, 80, 92), block, 0 if i < value else 2, border_radius=4)


def draw_road(target: Surface, road: Rect, asphalt=(70, 72, 78)) -> None:
    """A studio with a road in it, to show a car in."""
    horizon = road.y + int(road.h * 0.42)
    for y in range(road.y, horizon):
        t = (y - road.y) / max(1, horizon - road.y)
        pygame.draw.line(target, tuple(int(a + (b - a) * t) for a, b in zip((44, 40, 82), (214, 100, 96))), (road.x, y), (road.right - 1, y))
    pygame.draw.rect(target, asphalt, (road.x, horizon, road.w, road.bottom - horizon))
    pygame.draw.rect(target, (228, 228, 222), (road.x, horizon + 4, road.w, 3))
    pygame.draw.rect(target, (228, 228, 222), (road.x, road.bottom - 9, road.w, 5))


@lru_cache(maxsize=32)
def _panel_image(size: tuple[int, int], opacity: int) -> Surface:
    image = Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(image, (*PANEL, opacity), image.get_rect(), border_radius=10)
    return image


def draw_panel(target: Surface, rect: Rect, opacity: int = 190) -> None:
    target.blit(_panel_image(rect.size, opacity), rect)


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
        if track.pit_lane:
            lane = track.pit_lane
            side_road = [(self.locate(lane.point(k, 60)) - corner) * zoom for k in range(0, lane.count, 2)]
            pygame.draw.lines(art, (70, 150, 230), False, side_road, max(3, width // 2) * zoom)
        for color, size in (((12, 14, 18), width + 4), ((226, 228, 230), width)):
            for a, b in zip(points, points[1:] + points[:1]):
                pygame.draw.line(art, color, a, b, size * zoom)
                pygame.draw.circle(art, color, a, size * zoom / 2)
        across = track.path.normals[0] * (width + 3) * zoom
        pygame.draw.line(art, ACCENT, points[0] - across, points[0] + across, 3 * zoom)
        return pygame.transform.smoothscale(art, self.rect.size)

    def draw(self, target: Surface) -> None:
        target.blit(self._image, self.rect)
