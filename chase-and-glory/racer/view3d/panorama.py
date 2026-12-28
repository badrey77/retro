"""The skyline far away, painted once as a ring around the world."""
from __future__ import annotations

import math
from random import Random

import pygame
from pygame import Surface

from ..render.color import mix
from .stage import Atmosphere

SEA = (36, 140, 178)
REACH = 0.34    # how far up the ring goes, as rise over distance

# sky from top to horizon, far silhouette, near silhouette, brightness of the shade
SCENES = {
    "Meadow": (((70, 140, 214), (150, 204, 240), (226, 240, 244)), (120, 164, 150), (84, 138, 92), 0.64),
    "Desert": (((66, 128, 190), (240, 196, 140), (255, 224, 170)), (206, 146, 100), (186, 126, 82), 0.66),
    "Winter": (((116, 150, 190), (186, 208, 226), (238, 242, 246)), (172, 190, 212), (196, 210, 224), 0.70),
    "Mountain": (((58, 104, 158), (140, 180, 208), (222, 228, 226)), (118, 132, 154), (86, 104, 108), 0.62),
    "Forest": (((98, 120, 160), (232, 180, 130), (250, 220, 170)), (150, 104, 84), (128, 78, 46), 0.62),
    "Beach": (((30, 136, 208), (112, 204, 232), (230, 246, 240)), (90, 170, 160), (66, 150, 110), 0.68),
    "City": (((14, 16, 42), (48, 36, 92), (150, 66, 122)), (38, 36, 74), (24, 26, 52), 0.60),
    "Volcano": (((30, 16, 26), (104, 32, 34), (236, 98, 44)), (58, 34, 40), (40, 28, 34), 0.62),
}


def atmosphere_of(landscape: str) -> Atmosphere:
    sky, _, near, ambient = SCENES[landscape]
    fog = SEA if landscape == "Beach" else mix(sky[2], near, 0.45)
    return Atmosphere(sky, mix(fog, sky[2], 0.35) if landscape == "Beach" else fog, ambient)


class PanoramaPainter:
    SIZE = (4096, 384)

    def __init__(self, landscape: str, seed: str) -> None:
        self._name, self._rng = landscape, Random(f"{seed}/panorama")
        self.sky, self.far, self.near, _ = SCENES[landscape]

    def paint(self) -> Surface:
        art = Surface(self.SIZE, pygame.SRCALPHA)
        art.fill((*mix(self.far, self.sky[2], 0.4), 0))
        height = self.SIZE[1]
        if self._name == "City":
            self._skyline(art, mix(self.far, self.sky[2], 0.12), 0.80, False)
            self._skyline(art, self.near, 0.50, True)
        elif self._name == "Volcano":
            self._cone(art, 900, 560)
            self._cone(art, 2900, 430)
            self._ridge(art, self.near, 0.24, 90, 1)
        elif self._name == "Beach":
            for x, width in ((500, 420), (1900, 260), (3100, 520)):
                box = pygame.Rect(0, 0, width, height * 0.34)
                box.midtop = (x, height * 0.86)
                pygame.draw.ellipse(art, mix(self.far, self.sky[2], 0.25), box)
        else:
            sharp = self._name in ("Mountain", "Winter")
            self._ridge(art, mix(self.far, self.sky[2], 0.25), 0.92 if sharp else 0.52, 210 if sharp else 0, 1, sharp)
            self._ridge(art, mix(self.near, self.far, 0.45), 0.50 if sharp else 0.34, 120 if sharp else 0, 2)
        return art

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

    def _cone(self, art: Surface, x: int, width: int) -> None:
        height = self.SIZE[1]
        color, top = mix(self.far, self.sky[2], 0.10), height * 0.12
        for ring in range(6, 0, -1):
            glow = Surface((ring * 60, ring * 40), pygame.SRCALPHA)
            pygame.draw.ellipse(glow, (255, 120, 40, 26), glow.get_rect())
            art.blit(glow, glow.get_rect(center=(x, top)))
        pygame.draw.polygon(art, color, ((x - width, height), (x - 60, top), (x + 60, top), (x + width, height)))
        for reach, down in ((-90, 0.60), (20, 0.75), (110, 0.52)):
            pygame.draw.polygon(art, (255, 120, 44), ((x + reach * 0.2 - 9, top), (x + reach * 0.2 + 9, top), (x + reach, height * down)))

    def _skyline(self, art: Surface, color, rise: float, lit: bool) -> None:
        width, height = self.SIZE
        x = 0
        while x < width - 40:
            w, tall = min(self._rng.randrange(44, 110), width - x), height * rise * self._rng.uniform(0.35, 1)
            pygame.draw.rect(art, color, (x, height - tall, w, tall))
            if lit:
                for wx in range(8, w - 10, 13):
                    for wy in range(10, int(tall) - 6, 17):
                        if self._rng.random() < 0.4:
                            pygame.draw.rect(art, self._rng.choice(((255, 214, 110), (110, 220, 230), (250, 130, 170))),
                                             (x + wx, height - tall + wy, 5, 7))
            x += w + self._rng.randrange(0, 10)
