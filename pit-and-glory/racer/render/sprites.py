from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from random import Random

import pygame
from pygame import Surface, Vector2

from ..config import CarSpec
from ..entities import Car
from ..garage import CarModel
from ..race import RaceSession
from ..track import Track
from ..track.scenery import Tree
from .camera import Camera
from .plants import PlantPainter


def shade(color, factor: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c * factor))) for c in color)


@dataclass(frozen=True)
class BodyShape:
    """Proportions of a car model, as fractions of its length and width."""

    cabin: tuple[float, float] = (0.24, 0.43)     # where it starts, how long it is
    stripes: tuple[float, ...] = (0.33, 0.55)     # sideways positions
    rounding: float = 0.27
    waist: float = 0.0                            # how much narrower the nose is
    wing: tuple[float, float] = (0.03, 0.07)      # position and depth of the rear wing
    fenders: bool = False
    scoop: bool = False
    trim: tuple[int, int, int] = (248, 248, 244)  # stripes
    accent: tuple[int, int, int] | None = None    # wing and bumpers of special cars
    plough: bool = False
    rack: bool = False


BODIES = {
    CarModel.ROOKIE: BodyShape(),
    CarModel.DART: BodyShape(cabin=(0.18, 0.34), stripes=(0.45,), rounding=0.45, waist=0.16, wing=(0.0, 0.05)),
    CarModel.BADGER: BodyShape(cabin=(0.16, 0.50), stripes=(), rounding=0.12, wing=(0.05, 0.05), fenders=True),
    CarModel.HORNET: BodyShape(cabin=(0.30, 0.32), stripes=(0.22, 0.45, 0.68), rounding=0.30, waist=0.08, scoop=True),
    CarModel.FALCON: BodyShape(cabin=(0.32, 0.30), stripes=(0.45,), rounding=0.40, waist=0.20, wing=(-0.02, 0.12)),
    CarModel.PHANTOM: BodyShape(cabin=(0.26, 0.36), stripes=(0.14, 0.76), rounding=0.34, waist=0.12, wing=(-0.03, 0.14),
                                fenders=True, scoop=True),
    CarModel.FOX: BodyShape(cabin=(0.20, 0.40), stripes=(0.24,), rounding=0.42, waist=0.06, wing=(0.02, 0.04)),
    CarModel.BISON: BodyShape(cabin=(0.34, 0.26), stripes=(0.28, 0.60), rounding=0.14, fenders=True, wing=(0.0, 0.05)),
    CarModel.LYNX: BodyShape(cabin=(0.24, 0.38), stripes=(0.45,), rounding=0.36, waist=0.10, scoop=True, wing=(0.02, 0.06)),
    CarModel.MANTIS: BodyShape(cabin=(0.38, 0.26), stripes=(0.30, 0.58), rounding=0.44, waist=0.26, wing=(-0.02, 0.09),
                               fenders=True),
    CarModel.TITAN: BodyShape(cabin=(0.40, 0.24), stripes=(), rounding=0.08, fenders=True, wing=(0.02, 0.05),
                              accent=(250, 200, 40), plough=True),
    CarModel.MIDAS: BodyShape(cabin=(0.24, 0.40), stripes=(0.24, 0.45, 0.66), rounding=0.34, waist=0.08, wing=(-0.02, 0.09),
                              trim=(255, 208, 70), accent=(226, 168, 36)),
    CarModel.NOMAD: BodyShape(cabin=(0.18, 0.46), stripes=(), rounding=0.12, fenders=True, wing=(0.0, 0.04),
                              accent=(96, 78, 58), rack=True),
    CarModel.SPECTRE: BodyShape(cabin=(0.22, 0.44), stripes=(0.45,), rounding=0.46, waist=0.22, wing=(-0.03, 0.10),
                                trim=(206, 196, 255), accent=(120, 104, 190)),
    CarModel.BOLT: BodyShape(cabin=(0.34, 0.28), stripes=(0.36, 0.54), rounding=0.36, waist=0.24, wing=(-0.03, 0.15),
                             trim=(255, 220, 60), accent=(40, 44, 56), scoop=True),
}


class CarSprite:
    """Draws one car facing right at high resolution, then caches rotated copies."""

    STEP = 2      # degrees between cached rotations
    DETAIL = 4    # painting scale
    SHADOW_OFFSET = Vector2(5, 7)

    def __init__(self, color, spec: CarSpec, model: CarModel = CarModel.ROOKIE) -> None:
        self._art = self._paint(color, spec, BODIES[model])
        self._shadow_art = self._silhouette(self._art)
        self._cache: dict[int, tuple[Surface, Surface]] = {}

    @property
    def portrait(self) -> Surface:
        """The full-resolution artwork, facing right."""
        return self._art

    def _paint(self, color, spec: CarSpec, body: BodyShape) -> Surface:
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
        if body.fenders:
            for x in (0.09, 0.67):
                box(x, -0.04, 0.25, 1.08, dark, 0.12)
        cabin, cabin_length = body.cabin
        waist = body.waist / 2                              # tail and nose are two overlapping boxes
        box(0, 0.02, 0.72, 0.96, dark, body.rounding)
        box(0.3, 0.02 + waist, 0.7, 0.96 - 2 * waist, dark, body.rounding)
        box(0.015, 0.05, 0.69, 0.80, color, body.rounding)  # the lit upper surface
        box(0.3, 0.05 + waist, 0.685, 0.80 - 2 * waist, color, body.rounding)
        hood = cabin + cabin_length
        box(hood - 0.05, 0.17 + waist, 0.97 - hood, 0.58 - 2 * waist, shade(color, 1.12), 0.14)
        for y in body.stripes:
            if waist < y < 0.9 - waist:
                box(hood, y, 0.97 - hood, 0.10, body.trim)
        box(cabin, 0.13, cabin_length, 0.74, glass, 0.18)
        box(cabin + 0.07, 0.19, cabin_length * 0.56, 0.62, shade(color, 1.05), 0.1)
        for y in body.stripes:
            if 0.19 <= y <= 0.71:
                box(cabin + 0.07, y, cabin_length * 0.56, 0.10, body.trim)
        if body.scoop:
            box(hood + 0.05, 0.36, 0.12, 0.28, (30, 34, 42), 0.08)
        for y in (0.10 + waist, 0.74 - waist):
            box(0.945, y, 0.045, 0.16, (255, 246, 196), 0.05)
        for y in (0.10, 0.74):
            box(0.012, y, 0.035, 0.16, (255, 70, 60), 0.05)
        wing, depth = body.wing
        box(wing, -0.02, depth, 1.04, body.accent or dark, 0.03)
        if body.plough:
            box(0.96, -0.02, 0.055, 1.04, body.accent, 0.05)
        if body.rack:                                       # spare wheels on the roof
            for x in (cabin + 0.09, cabin + 0.23):
                box(x, 0.30, 0.12, 0.40, (30, 32, 38), 0.18)
                box(x + 0.035, 0.42, 0.05, 0.16, body.accent, 0.08)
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

    def draw(self, target: Surface, position: Vector2, heading: float, opacity: int = 255) -> None:
        image, shadow = self._rotated(heading)
        if opacity == 255:
            target.blit(shadow, shadow.get_rect(center=position + self.SHADOW_OFFSET))
        image.set_alpha(opacity)
        target.blit(image, image.get_rect(center=position))


class CarRenderer:
    AURA_RADIUS = 36

    def __init__(self, cars: list[Car]) -> None:
        self._sprites = {car: CarSprite(car.color, car.spec, car.setup.car.model) for car in cars}

    def draw(self, target: Surface, camera: Camera, alpha: float) -> None:
        visible = camera.view.inflate(120, 120)
        for car, sprite in self._sprites.items():
            position, heading = car.pose(alpha)
            if visible.collidepoint(position) and car.opacity:
                sprite.draw(target, camera.to_screen(position), heading, car.opacity)
                self._draw_auras(target, camera.to_screen(position), car)

    def _draw_auras(self, target: Surface, centre: Vector2, car: Car) -> None:
        for status in car.statuses:
            if status.aura:
                image = self._aura(status.color, status.aura)
                target.blit(image, image.get_rect(center=centre))

    @classmethod
    @lru_cache(maxsize=None)
    def _aura(cls, color, opacity: int) -> Surface:
        side = cls.AURA_RADIUS * 2 + 2
        big = Surface((side * 3, side * 3), pygame.SRCALPHA)
        middle = (side * 3 // 2, side * 3 // 2)
        pygame.draw.circle(big, (*color, opacity), middle, cls.AURA_RADIUS * 3)
        pygame.draw.circle(big, (*color, 230), middle, cls.AURA_RADIUS * 3, 7)
        return pygame.transform.smoothscale(big, (side, side))


class GhostRenderer:
    """The best lap, driven again by a see-through car."""

    OPACITY = 105

    def __init__(self, session: RaceSession) -> None:
        self._session = session
        self._sprite = CarSprite((225, 232, 245), session.config.car, session.player.setup.car.model)

    def draw(self, target: Surface, camera: Camera) -> None:
        pose = self._session.rules.ghost_pose(self._session)
        if pose and camera.view.inflate(120, 120).collidepoint(pose[0]):
            self._sprite.draw(target, camera.to_screen(pose[0]), pose[1], self.OPACITY)


class CheckpointRenderer:
    """A glowing gate at the checkpoint the player needs next."""

    COLOR = (255, 214, 72)

    def __init__(self, session: RaceSession) -> None:
        self._session = session

    def draw(self, target: Surface, camera: Camera) -> None:
        if not self._session.rules.shows_checkpoints or self._session.player_tracker.finished:
            return
        track, distance = self._session.track, self._session.player_tracker.next_checkpoint
        left, right = (camera.to_screen(track.pose_at(distance, side * (track.half_width + 6)).position)
                       for side in (-1, 1))
        pygame.draw.line(target, self.COLOR, left, right, 7)
        for post in (left, right):
            pygame.draw.circle(target, (30, 34, 42), post, 15)
            pygame.draw.circle(target, self.COLOR, post, 11)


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
        key = (tree.kind, tree.color, size, int(tree.position.x) % self.VARIANTS)
        if key not in self._cache:
            self._cache[key] = PlantPainter().paint(*key)
        return self._cache[key]
