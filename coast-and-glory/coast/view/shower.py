"""What floats, falls or glitters in front of the moving pictures."""
from __future__ import annotations

import math
from random import Random

import pygame
from pygame import Surface


class Shower:
    """Every piece follows its own simple path, so nothing has to be kept from one moment to the next."""

    COUNTS = {"confetti": 130, "petals": 60, "snow": 110, "sparks": 70, "fireflies": 46}

    def __init__(self, kind: str, colors: tuple, size: tuple[int, int]) -> None:
        rng = Random(kind)
        self._kind, self._size, self._layer = kind, size, Surface(size, pygame.SRCALPHA)
        self._pieces = [(rng.random(), rng.random(), rng.uniform(0.5, 1.0), rng.uniform(0, math.tau), rng.choice(colors)) for _ in range(self.COUNTS[kind])]

    def draw(self, target: Surface, time: float) -> None:
        self._layer.fill((0, 0, 0, 0))
        for piece in self._pieces:
            getattr(self, f"_{self._kind}")(time, *piece)
        target.blit(self._layer, (0, 0))

    def _falling(self, time: float, a: float, b: float, near: float, shift: float, speed: float, sway: float) -> tuple[float, float]:
        wide, high = self._size
        return (a * wide + sway * math.sin(time * 1.3 + shift)) % wide, (b + time * speed * near) % 1.08 * high - 20

    def _confetti(self, time: float, a: float, b: float, near: float, shift: float, color) -> None:
        x, y = self._falling(time, a, b, near, shift, 0.26, 40)
        turn, flat = time * 4 * near + shift, abs(math.cos(time * 5 + shift))
        c, s, w, h = math.cos(turn), math.sin(turn), 9 * near, 6 * near * flat + 1
        pygame.draw.polygon(self._layer, color, [(x + c * p * w - s * q * h, y + s * p * w + c * q * h) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))])

    def _petals(self, time: float, a: float, b: float, near: float, shift: float, color) -> None:
        x, y = self._falling(time, a, b, near, shift, 0.10, 90)
        pygame.draw.ellipse(self._layer, (*color, 220), (x, y, 15 * near, 4 + 6 * near * abs(math.sin(time * 1.7 + shift))))

    def _snow(self, time: float, a: float, b: float, near: float, shift: float, color) -> None:
        pygame.draw.circle(self._layer, (*color, 230), self._falling(time, a, b, near, shift, 0.09, 50), 4.5 * near)

    def _sparks(self, time: float, a: float, b: float, near: float, shift: float, color) -> None:
        life = (b + time * 0.24 * near) % 1
        x, y = (a + 0.03 * math.sin(time * 2 + shift)) * self._size[0], (1.02 - life) * self._size[1]
        for size, alpha in ((7, 60), (3, 255)):
            pygame.draw.circle(self._layer, (*color, int(alpha * (1 - life))), (x, y), size * near)

    def _fireflies(self, time: float, a: float, b: float, near: float, shift: float, color) -> None:
        x = (a + 0.05 * math.sin(time * 0.5 + shift)) * self._size[0]
        y = (0.25 + 0.7 * b + 0.04 * math.sin(time * 0.8 + shift * 2)) * self._size[1]
        glow = max(0.0, math.sin(time * 2 * near + shift))
        for size, alpha in ((13, 40), (7, 80), (3, 255)):
            pygame.draw.circle(self._layer, (*color, int(alpha * glow)), (x, y), size * near)
