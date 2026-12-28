"""Paints the map of a battle: red is land, green is built up, blue is an airfield."""
from __future__ import annotations

import math
from functools import lru_cache

import pygame
from pygame import Surface

from ..history import Chart
from ..history.atlas import DOCKS, RIVERS, SHAPES


class Ground:
    PIXELS = 3072

    def __init__(self, chart: Chart) -> None:
        self.chart, self.extent = chart, chart.SIZE
        self.image = self._paint()

    def _dot(self, at: tuple[float, float]) -> tuple[float, float]:
        """The shader looks x (north) up across and z (east) up along the picture."""
        half = self.PIXELS / 2
        return at[0] / self.extent * self.PIXELS + half, at[1] / self.extent * self.PIXELS + half

    def _paint(self) -> Surface:
        n, scale = self.PIXELS, self.PIXELS / self.extent
        image = Surface((n, n))
        built = Surface((n, n))
        spots = [Surface((n, n)) for _ in range(1)][0]
        for shape in SHAPES:
            pygame.draw.polygon(image, (255, 0, 0), [self._dot(self.chart.at(*p)) for p in shape])
        for river in RIVERS:
            for a, b in zip(river, river[1:]):
                (ax, ay), (bx, by) = self._dot(self.chart.at(*a[:2])), self._dot(self.chart.at(*b[:2]))
                steps = max(1, int(math.dist((ax, ay), (bx, by)) / 1.5))
                for i in range(steps + 1):
                    t = i / steps
                    width = (a[2] + (b[2] - a[2]) * t) * scale / 2
                    pygame.draw.circle(image, (0, 0, 0), (ax + (bx - ax) * t, ay + (by - ay) * t), max(1.0, width))
        for dock in DOCKS:
            pygame.draw.polygon(image, (0, 0, 0), [self._dot(self.chart.at(*p)) for p in dock])
        for town, at in self.chart.towns():
            for i in range(5):    # denser towards the middle
                share = 1.25 - i * 0.2
                pygame.draw.circle(built, (0, 50 + i * 45, 0), self._dot(at), max(1.5, town.radius * share * scale))
        for at in self.chart.airfields().values():
            pygame.draw.circle(spots, (0, 0, 255), self._dot(at), 620 * scale)
        small = n // 2
        soft = pygame.transform.smoothscale(pygame.transform.smoothscale(image, (small, small)), (n, n))
        soft.blit(pygame.transform.smoothscale(pygame.transform.smoothscale(built, (n // 6, n // 6)), (n, n)), (0, 0), special_flags=pygame.BLEND_ADD)
        soft.blit(spots, (0, 0), special_flags=pygame.BLEND_ADD)
        return soft

    def is_land(self, x: float, z: float) -> bool:
        column, row = self._dot((x, z))
        if not (0 <= column < self.PIXELS and 0 <= row < self.PIXELS):
            return False
        return self.image.get_at((int(column), int(row))).r > 127


@lru_cache(maxsize=4)
def ground_of(latitude: float, longitude: float) -> Ground:
    return Ground(Chart(latitude, longitude))
