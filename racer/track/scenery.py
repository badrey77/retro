"""Solid objects placed beside the road."""
from __future__ import annotations

from dataclasses import dataclass
from random import Random
from typing import Callable

from pygame import Rect, Vector2

from .theme import Color, Theme


@dataclass(frozen=True)
class Tree:
    position: Vector2
    radius: float      # canopy, drawn above the cars
    color: Color

    @property
    def trunk_radius(self) -> float:
        return self.radius * 0.38


class SceneryPlacer:
    """Scatters trees in clumps, keeping them away from the road."""

    def __init__(self, theme: Theme, clumps: int = 170, clearance: float = 75.0) -> None:
        self._theme = theme
        self._clumps = clumps
        self._clearance = clearance

    def place(self, rng: Random, bounds: Rect, road_edge_distance: Callable[[Vector2], float]) -> list[Tree]:
        trees: list[Tree] = []
        for _ in range(self._clumps):
            centre = Vector2(rng.uniform(bounds.left, bounds.right), rng.uniform(bounds.top, bounds.bottom))
            for _ in range(rng.randint(1, 6)):
                position = centre + Vector2(rng.gauss(0, 85), rng.gauss(0, 85))
                radius = rng.uniform(24, 50)
                if road_edge_distance(position) > self._clearance + radius:
                    trees.append(Tree(position, radius, rng.choice(self._theme.foliage)))
        return trees
