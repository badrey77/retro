from __future__ import annotations

import math
from random import Random

import pygame
from pygame import Surface, Vector2

from ..config import CarSpec
from ..entities import Car
from ..track import Track
from ..track.scenery import Tree
from .camera import Camera


def shade(color, factor: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c * factor))) for c in color)


class CarSprite:
    """Draws one car facing right at high resolution, then caches rotated copies."""

    STEP = 2      # degrees between cached rotations
    DETAIL = 4    # painting scale
    SHADOW_OFFSET = Vector2(5, 7)

    def __init__(self, color, spec: CarSpec) -> None:
        self._art = self._paint(color, spec)
        self._shadow_art = self._silhouette(self._art)
        self._cache: dict[int, tuple[Surface, Surface]] = {}

    @property
    def portrait(self) -> Surface:
        """The full-resolution artwork, facing right."""
        return self._art

    def _paint(self, color, spec: CarSpec) -> Surface:
        s = self.DETAIL
        length, width = int(spec.length * s), int(spec.width * s)
        art = Surface((length + 4 * s, width + 6 * s), pygame.SRCALPHA)
        ox, oy = 2 * s, 3 * s

        def box(x, y, w, h, fill, radius=0.0) -> None:
            pygame.draw.rect(art, fill, (ox + x * length, oy + y * width, w * length, h * width),
                             border_radius=int(radius * width))

        glass, dark = (34, 44, 58), shade(color, 0.72)
        for x in (0.12, 0.70):                              # wheels
            box(x, -0.09, 0.19, 1.18, (22, 22, 26), 0.05)
        box(0, 0.02, 1, 0.96, dark, 0.30)                   # body, then a lit upper surface
        box(0.015, 0.05, 0.97, 0.80, color, 0.27)
        box(0.62, 0.17, 0.30, 0.58, shade(color, 1.12), 0.14)
        box(0.24, 0.13, 0.43, 0.74, glass, 0.18)            # cabin
        box(0.31, 0.19, 0.24, 0.62, shade(color, 1.05), 0.1)
        for y in (0.33, 0.55):                              # stripes
            box(0.68, y, 0.29, 0.10, (248, 248, 244))
            box(0.31, y, 0.24, 0.10, (248, 248, 244))
        for y in (0.10, 0.74):
            box(0.945, y, 0.045, 0.16, (255, 246, 196), 0.05)
            box(0.012, y, 0.035, 0.16, (255, 70, 60), 0.05)
        box(0.03, -0.02, 0.07, 1.04, dark, 0.03)            # rear wing
        return art

    @staticmethod
    def _silhouette(art: Surface) -> Surface:
        return pygame.mask.from_surface(art).to_surface(setcolor=(0, 0, 0, 70), unsetcolor=(0, 0, 0, 0))

    def _rotated(self, heading: float) -> tuple[Surface, Surface]:
        step = round(math.degrees(heading) / self.STEP) % (360 // self.STEP)
        if step not in self._cache:
            self._cache[step] = tuple(
                pygame.transform.rotozoom(image, -step * self.STEP, 1 / self.DETAIL).convert_alpha()
                for image in (self._art, self._shadow_art))
        return self._cache[step]

    def draw(self, target: Surface, position: Vector2, heading: float) -> None:
        image, shadow = self._rotated(heading)
        target.blit(shadow, shadow.get_rect(center=position + self.SHADOW_OFFSET))
        target.blit(image, image.get_rect(center=position))


class CarRenderer:
    def __init__(self, cars: list[Car]) -> None:
        self._sprites = {car: CarSprite(car.color, car.spec) for car in cars}

    def draw(self, target: Surface, camera: Camera, alpha: float) -> None:
        visible = camera.view.inflate(120, 120)
        for car, sprite in self._sprites.items():
            position, heading = car.pose(alpha)
            if visible.collidepoint(position):
                sprite.draw(target, camera.to_screen(position), heading)


class TreeRenderer:
    """Tree tops, drawn over the cars. A handful of variants per colour keeps the cache small."""

    VARIANTS = 3
    SIZE_STEP = 6

    def __init__(self, track: Track) -> None:
        self._grid = track.tree_grid
        self._cache: dict[tuple, tuple[Surface, Surface]] = {}

    def draw(self, target: Surface, camera: Camera) -> None:
        trees = [(camera.to_screen(tree.position), self._images(tree))
                 for tree in self._grid.within(camera.view.inflate(160, 160))]
        for position, (_, shadow) in trees:
            target.blit(shadow, shadow.get_rect(center=position + Vector2(12, 16)))
        for position, (image, _) in trees:
            target.blit(image, image.get_rect(center=position))

    def _images(self, tree: Tree) -> tuple[Surface, Surface]:
        size = round(tree.radius / self.SIZE_STEP) * self.SIZE_STEP
        key = (tree.color, size, int(tree.position.x) % self.VARIANTS)
        if key not in self._cache:
            self._cache[key] = self._paint(*key)
        return self._cache[key]

    @staticmethod
    def _paint(color, radius: int, variant: int) -> tuple[Surface, Surface]:
        rng, scale = Random(f"{color}{radius}{variant}"), 2
        side = int(radius * 2.4) * scale
        art = Surface((side, side), pygame.SRCALPHA)
        middle = Vector2(side / 2, side / 2)
        lobes = [(Vector2(radius * scale * 0.55, 0).rotate(i * 45 + rng.uniform(-12, 12)),
                  radius * scale * rng.uniform(0.42, 0.56)) for i in range(8)]
        light = Vector2(-0.12, -0.16) * radius * scale
        for factor, shrink, shift in ((0.78, 1.0, 0.0), (1.0, 0.84, 1.0), (1.16, 0.5, 2.0)):
            fill = shade(color, factor)
            pygame.draw.circle(art, fill, middle + light * shift, radius * scale * 0.62 * shrink)
            for offset, size in lobes:
                pygame.draw.circle(art, fill, middle + light * shift + offset * shrink, size * shrink)
        shadow = pygame.mask.from_surface(art).to_surface(setcolor=(0, 0, 0, 60), unsetcolor=(0, 0, 0, 0))
        half = (side // scale, side // scale)
        return (pygame.transform.smoothscale(art, half).convert_alpha(),
                pygame.transform.smoothscale(shadow, half).convert_alpha())
