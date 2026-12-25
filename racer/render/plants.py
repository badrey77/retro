"""Pictures of everything that stands beside the road. A kind called x is painted by _x()."""
from __future__ import annotations

from random import Random

import pygame
from pygame import Surface, Vector2

from ..track.theme import PlantKind


def _shade(color, factor: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c * factor))) for c in color)


class PlantPainter:
    """Works on a double-size canvas; the light comes from the top left."""

    SCALE = 2

    def paint(self, kind: PlantKind, color, radius: int, variant: int) -> tuple[Surface, Surface]:
        """The picture and its shadow."""
        self._rng = Random(f"{color}{radius}{variant}")
        side = int(radius * 2.4) * self.SCALE
        self._art = Surface((side, side), pygame.SRCALPHA)
        self._middle = Vector2(side / 2, side / 2)
        self._radius = radius * self.SCALE
        getattr(self, f"_{kind.label}")(color)
        shadow = pygame.mask.from_surface(self._art).to_surface(setcolor=(0, 0, 0, 60), unsetcolor=(0, 0, 0, 0))
        half = (side // self.SCALE, side // self.SCALE)
        return (pygame.transform.smoothscale(self._art, half).convert_alpha(),
                pygame.transform.smoothscale(shadow, half).convert_alpha())

    def _spot(self, angle: float, distance: float) -> Vector2:
        return self._middle + Vector2(self._radius * distance, 0).rotate(angle)

    def _leafy(self, color) -> None:
        rng, radius = self._rng, self._radius
        lobes = [(Vector2(radius * 0.55, 0).rotate(i * 45 + rng.uniform(-12, 12)),
                  radius * rng.uniform(0.42, 0.56)) for i in range(8)]
        light = Vector2(-0.12, -0.16) * radius
        for factor, shrink, shift in ((0.78, 1.0, 0.0), (1.0, 0.84, 1.0), (1.16, 0.5, 2.0)):
            fill = _shade(color, factor)
            pygame.draw.circle(self._art, fill, self._middle + light * shift, radius * 0.62 * shrink)
            for offset, size in lobes:
                pygame.draw.circle(self._art, fill, self._middle + light * shift + offset * shrink, size * shrink)

    def _pine(self, color) -> None:
        """Stacked stars, as a fir looks from above."""
        turn = self._rng.uniform(0, 40)
        for reach, factor in ((1.0, 0.72), (0.76, 0.90), (0.52, 1.08), (0.28, 1.28)):
            points = [self._spot(turn + i * 18, reach if i % 2 == 0 else reach * 0.66) for i in range(20)]
            pygame.draw.polygon(self._art, _shade(color, factor), points)
            turn += 9

    def _palm(self, color) -> None:
        turn = self._rng.uniform(0, 45)
        for i in range(8):
            angle = turn + i * 45 + self._rng.uniform(-8, 8)
            leaf = [self._middle, self._spot(angle - 17, 0.55), self._spot(angle + 4, 1.0), self._spot(angle + 15, 0.5)]
            pygame.draw.polygon(self._art, _shade(color, 0.82 if i % 2 else 1.06), leaf)
            pygame.draw.line(self._art, _shade(color, 1.3), self._middle, self._spot(angle, 0.86), 3)
        for angle in (30, 150, 270):
            pygame.draw.circle(self._art, (120, 82, 48), self._spot(turn + angle, 0.13), self._radius * 0.10)

    def _cactus(self, color) -> None:
        for factor, size in ((0.70, 0.62), (1.0, 0.54)):
            for i in range(9):
                pygame.draw.circle(self._art, _shade(color, factor), self._spot(i * 40, 0.42 * size / 0.6), self._radius * size * 0.42)
            pygame.draw.circle(self._art, _shade(color, factor), self._middle, self._radius * size * 0.75)
        for i in range(9):
            pygame.draw.line(self._art, _shade(color, 1.35), self._spot(i * 40, 0.12), self._spot(i * 40, 0.50), 3)
        pygame.draw.circle(self._art, (236, 110, 140), self._middle, self._radius * 0.12)

    def _rock(self, color) -> None:
        gray = tuple((c + g) // 2 for c, g in zip(color, (120, 118, 116)))
        outline = [(i * 40 + self._rng.uniform(-10, 10), self._rng.uniform(0.76, 0.96)) for i in range(9)]
        pygame.draw.polygon(self._art, _shade(gray, 0.72), [self._spot(a, d) for a, d in outline])
        lift = Vector2(-0.08, -0.10) * self._radius
        pygame.draw.polygon(self._art, gray, [self._spot(a, d * 0.80) + lift for a, d in outline])
        pygame.draw.polygon(self._art, _shade(gray, 1.22), [self._spot(a, d * 0.45) + lift * 2 for a, d in outline])

    def _building(self, color) -> None:
        """A flat roof with a parapet and some machinery."""
        size = self._radius * 1.62
        roof = pygame.Rect(0, 0, size, size)
        roof.center = self._middle
        pygame.draw.rect(self._art, _shade(color, 0.55), roof, border_radius=8)
        pygame.draw.rect(self._art, _shade(color, 1.30), roof.inflate(-6, -6), border_radius=6)
        inner = roof.inflate(-size * 0.16, -size * 0.16)
        pygame.draw.rect(self._art, color, inner, border_radius=4)
        unit = inner.w * 0.26
        for x, y in self._rng.sample([(0.1, 0.1), (0.6, 0.12), (0.12, 0.62), (0.6, 0.6)], 2):
            box = pygame.Rect(inner.x + inner.w * x, inner.y + inner.h * y, unit, unit)
            pygame.draw.rect(self._art, _shade(color, 0.62), box.move(4, 5), border_radius=3)
            pygame.draw.rect(self._art, _shade(color, 1.42), box, border_radius=3)
        light = self._rng.choice(((255, 214, 110), (110, 220, 230), (250, 130, 170)))
        for corner in (inner.topleft, inner.topright, inner.bottomleft, inner.bottomright):
            pygame.draw.circle(self._art, light, corner, 5)

    def _bare(self, color) -> None:
        """A dead tree: nothing but branches."""
        turn = self._rng.uniform(0, 60)
        for i in range(6):
            angle = turn + i * 60 + self._rng.uniform(-14, 14)
            fork = self._spot(angle, 0.5)
            pygame.draw.line(self._art, color, self._middle, fork, 9)
            for bend in (-24, 20):
                pygame.draw.line(self._art, color, fork, self._spot(angle + bend, self._rng.uniform(0.78, 0.98)), 5)
        pygame.draw.circle(self._art, _shade(color, 1.25), self._middle, self._radius * 0.16)
