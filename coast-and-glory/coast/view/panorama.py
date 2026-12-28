"""The skyline far away, painted once as a ring around the world."""
from __future__ import annotations

import math
from collections.abc import Generator, Iterator
from random import Random

import pygame
from pygame import Surface

from ..color import mix
from ..road import Landscape

REACH = 0.34    # how far up the ring goes, as rise over distance


class PanoramaPainter:
    SIZE = (4096, 384)

    def __init__(self, land: Landscape) -> None:
        self._land, self._rng = land, Random(land.name)
        self.sky, self.far, self.near = land.air.sky, land.far, land.near

    def paint(self) -> Generator[None, None, Surface]:
        """In steps, so that the game can go on. The middle of the picture's edge lies straight ahead."""
        land, art = self._land, Surface(self.SIZE, pygame.SRCALPHA)
        art.fill((*mix(self.far, self.sky[2], 0.4), 0))
        yield
        if land.skyline == "aurora":
            yield from self._aurora(art)
        self._clouds(art)
        yield
        if land.disc:
            self._disc(art, *land.disc)
        yield
        yield from getattr(self, {"aurora": "_peaks", "clouds": "_clouds_below"}.get(land.skyline, f"_{land.skyline}"))(art)
        return art

    def _islands(self, art: Surface) -> Iterator[None]:
        height = self.SIZE[1]
        self._ridge(art, mix(self.far, self.sky[2], 0.45), 0.34 if not self._land.disc else 0.10, 0, 1)
        yield
        for x, width in ((2500, 420), (3300, 260), (3800, 340)):
            box = pygame.Rect(0, 0, width, height * 0.30)
            box.midtop = (x, height * 0.84)
            pygame.draw.ellipse(art, mix(self.far, self.sky[2], 0.25), box)
        yield

    def _hills(self, art: Surface) -> Iterator[None]:
        self._ridge(art, mix(self.far, self.sky[2], 0.35), 0.62, 0, 1)
        yield
        self._ridge(art, mix(self.near, self.far, 0.5), 0.36, 0, 3)
        yield

    def _dunes(self, art: Surface) -> Iterator[None]:
        for color, rise, salt in ((mix(self.far, self.sky[2], 0.45), 0.44, 0), (mix(self.near, self.far, 0.5), 0.24, 2)):
            self._ridge(art, color, rise, 0, salt)
            yield

    def _tables(self, art: Surface) -> Iterator[None]:
        self._mesas(art, mix(self.far, self.sky[2], 0.35), 0.62)
        yield
        self._mesas(art, mix(self.near, self.far, 0.5), 0.38)
        yield

    def _peaks(self, art: Surface) -> Iterator[None]:
        self._ridge(art, mix(self.far, self.sky[2], 0.25), 0.95, 210, 1, True)
        yield
        self._ridge(art, mix(self.near, self.far, 0.45), 0.55, 120, 2)
        yield

    def _city(self, art: Surface) -> Iterator[None]:
        """Towers in two rows, with lights in the windows."""
        (width, height), rng = self.SIZE, self._rng
        lights = ((255, 214, 140), (255, 120, 190), (120, 226, 250), (250, 244, 220))
        for color, tallest, step in ((mix(self.far, self.sky[2], 0.35), 0.80, 70), (mix(self.near, self.far, 0.35), 0.52, 90)):
            x = 0
            while x < width:
                w, tall = rng.randrange(step // 2, step), height * tallest * rng.uniform(0.35, 1)
                box = pygame.Rect(x, height - tall, w, tall)
                pygame.draw.rect(art, color, box)
                if rng.random() < 0.25:
                    pygame.draw.rect(art, color, (x + w // 2 - 1, height - tall - 26, 3, 26))
                    pygame.draw.circle(art, (255, 80, 90), (x + w // 2, int(height - tall - 26)), 3)
                shine = mix(color, rng.choice(lights), 0.75)
                for y in range(int(box.top) + 8, height - 10, 11):
                    for at in range(x + 5, x + w - 6, 9):
                        if rng.random() < 0.34:
                            art.fill(shine, (at, y, 4, 5))
                x += w + rng.choice((0, 0, 6, 18))
                yield

    def _volcano(self, art: Surface) -> Iterator[None]:
        """One great cone ahead, with smoke and glowing streams."""
        width, height = self.SIZE
        self._ridge(art, mix(self.far, self.sky[2], 0.3), 0.40, 150, 1)
        yield
        color, hot = mix(self.near, self.far, 0.4), (255, 150, 50)
        for x in (0, width):
            for i in range(9):
                size = 60 + i * 16
                pygame.draw.ellipse(art, mix((120, 60, 60), self.sky[1], 0.2 + i * 0.07), (x + i * 34 - size, height * (0.12 - 0.006 * i) - size * 0.3, size * 2, size * 0.7))
            pygame.draw.ellipse(art, (255, 110, 40), (x - 74, height * 0.13, 148, 44))
            pygame.draw.polygon(art, color, ((x - 470, height), (x - 180, height * 0.55), (x - 66, height * 0.19), (x - 20, height * 0.23), (x + 26, height * 0.21),
                                             (x + 70, height * 0.18), (x + 200, height * 0.56), (x + 520, height)))
            for way in (((-20, 0.23), (-34, 0.40), (-12, 0.55), (-60, 0.80), (-52, 1.0)), ((26, 0.21), (60, 0.42), (48, 0.60), (110, 0.82), (130, 1.0))):
                pygame.draw.lines(art, hot, False, [(x + a, height * b) for a, b in way], 7)
        yield
        self._ridge(art, mix(self.near, (0, 0, 0), 0.15), 0.20, 0, 2)
        yield

    def _clouds_below(self, art: Surface) -> Iterator[None]:
        """Peaks that stand in a sea of clouds."""
        width, height = self.SIZE
        self._ridge(art, mix(self.far, self.sky[2], 0.3), 0.72, 260, 1, True)
        yield
        for color, low, size in ((mix(self.near, (255, 255, 255), 0.45), 0.80, 70), (mix(self.near, (255, 255, 255), 0.75), 0.95, 90)):
            for i in range(width // 60 + 1):
                r = size * self._rng.uniform(0.6, 1.0)
                x, y = i * 60, height * low + r * 0.4
                for shift in ((0, width) if x < 200 else (0,)):
                    pygame.draw.ellipse(art, color, (x + shift - r * 1.3, y - r * 0.7, r * 2.6, r * 1.4))
            pygame.draw.rect(art, color, (0, height * low + size * 0.2, width, height))
            yield

    def _aurora(self, art: Surface) -> Iterator[None]:
        """Curtains of light, painted small and then enlarged, which makes them soft."""
        width, height = 1024, 96
        curtains = Surface((width, height), pygame.SRCALPHA)
        curtains.fill((70, 240, 170, 0))
        for shift, foot, color in ((0.0, 0.66, (70, 240, 170)), (1.9, 0.52, (90, 235, 200)), (3.7, 0.42, (190, 110, 240))):
            for x in range(width):
                a = math.tau * x / width
                low = height * (foot + 0.10 * math.sin(3 * a + shift) + 0.05 * math.sin(7 * a + 2 * shift))
                strength = max(0.15, 0.62 + 0.38 * math.sin(5 * a + shift * 3)) * (0.75 + 0.25 * math.sin(61 * a + 9 * math.sin(4 * a)))
                for i in range(12):
                    y = int(low - i * 4)
                    alpha = int(240 * strength * (1 - i / 12) ** 1.3 * min(1.0, (i + 1) / 2))
                    if y >= 0 and curtains.get_at((x, min(y, height - 1)))[3] < alpha:
                        curtains.fill((*color, alpha), (x, y, 1, 4))
                if x % 24 == 0:
                    yield
        art.blit(pygame.transform.smoothscale(curtains, self.SIZE), (0, 0))
        yield

    def _disc(self, art: Surface, color, size: int, height: float, place: float) -> None:
        """The sun or the moon. A degree has more dots upwards than sideways in this picture."""
        for wide in (1.35, 1.18, 1.0):
            tall, across = size * wide, size * wide * 0.557
            shade = (*(color if wide == 1.0 else mix(color, self.sky[2], 0.5)), 255 if wide == 1.0 else 90)
            for shift in (0, self.SIZE[0]):
                pygame.draw.ellipse(art, shade, (shift + place * 1024 - across / 2, self.SIZE[1] * (1 - height) - tall / 2, across, tall))

    def _clouds(self, art: Surface) -> None:
        for _ in range(16):
            x, y, w = self._rng.randrange(self.SIZE[0]), self._rng.randrange(10, 190), self._rng.randrange(150, 420)
            for i in range(5):
                part = pygame.Rect(0, 0, w * self._rng.uniform(0.3, 0.6), self._rng.randrange(14, 34))
                part.midbottom = (x + w * (i / 4 - 0.5), y + 34)
                for shift in (0, -self.SIZE[0], self.SIZE[0]):
                    pygame.draw.ellipse(art, (*mix(self.sky[2], (255, 255, 255), 0.55 if self._land.air.night < 0.5 else 0.0), 210 if self._land.air.night < 0.5 else 70), part.move(shift, 0))

    def _mesas(self, art: Surface, color, rise: float) -> None:
        width, height = self.SIZE
        x = 0
        pygame.draw.rect(art, color, (0, height * (1 - rise * 0.22), width, height))
        while x < width - 200:
            w, tall = min(self._rng.randrange(130, 420), width - x), height * rise * self._rng.uniform(0.45, 1)
            pygame.draw.polygon(art, color, ((x, height), (x + 26, height - tall), (x + w - 26, height - tall), (x + w, height)))
            x += w + self._rng.randrange(30, 260)

    def _ridge(self, art: Surface, color, rise: float, step: int, salt: int, snow: bool = False) -> None:
        """Mountains, or rolling hills if no step is given. Both ends meet."""
        width, height = self.SIZE
        if step:
            count = width // step
            tops = [self._rng.uniform(0.30, 1.0) if i % 2 else self._rng.uniform(0.15, 0.55) for i in range(count)]
            points = [(i * width / count, height * (1 - rise * tops[i % count])) for i in range(count + 1)]
        else:
            shift = self._rng.uniform(0, math.tau)
            points = [(x, height * (1 - rise * (0.55 + 0.28 * math.sin(math.tau * x / width * (4 + salt) + shift)
                                                + 0.15 * math.sin(math.tau * x / width * 11 + shift * 2)))) for x in range(0, width + 1, 16)]
        pygame.draw.polygon(art, color, [(0, height), *points, (width, height)])
        if snow and step:
            for a, top, b in zip(points, points[1:], points[2:]):
                if top[1] < min(a[1], b[1]) and top[1] < height * 0.45:
                    left, right = (tuple(t + (e - t) * 0.34 for t, e in zip(top, end)) for end in (a, b))
                    dip = ((left[0] + right[0]) / 2, max(left[1], right[1]) - 14)
                    pygame.draw.polygon(art, mix(color, (255, 255, 255), 0.72), (top, right, dip, left))
