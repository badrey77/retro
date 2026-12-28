"""A drawing board for pictures in flat colours, with people that can be posed."""
from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random

import pygame
from pygame import Surface

from ..color import mix, shade

Point = tuple[float, float]
Color = tuple[int, int, int]


@dataclass(frozen=True)
class Look:
    """Somebody's skin, hair and clothes."""
    skin: Color
    hair: Color
    top: Color
    bottom: Color
    has_long_hair: bool


DRIVER = Look((222, 170, 132), (84, 54, 40), (52, 96, 160), (70, 76, 92), False)
FRIEND = Look((244, 200, 166), (244, 204, 92), (226, 74, 70), (240, 232, 214), True)


class Canvas:
    """Draws twice as large as asked for and shrinks the result, which gives smooth edges."""

    SIZE = 768, 512
    FINE = 2

    def __init__(self, time: float = 0.0) -> None:
        self.shows_car = False
        self.paint = 222, 36, 44    # of the car
        self.time = time    # seconds since a moving picture has begun
        self.art = Surface((self.SIZE[0] * self.FINE, self.SIZE[1] * self.FINE))

    def swing(self, speed: float, phase: float = 0.0) -> float:
        """Back and forth between -1 and 1."""
        return math.sin(self.time * speed + phase)

    def finish(self) -> Surface:
        return pygame.transform.smoothscale(self.art, self.SIZE)

    # --- shapes ---

    def poly(self, points, color: Color) -> None:
        pygame.draw.polygon(self.art, color, [(x * self.FINE, y * self.FINE) for x, y in points])

    def circle(self, at: Point, radius: float, color: Color) -> None:
        pygame.draw.circle(self.art, color, (at[0] * self.FINE, at[1] * self.FINE), radius * self.FINE)

    def oval(self, at: Point, wide: float, tall: float, color: Color) -> None:
        f = self.FINE
        pygame.draw.ellipse(self.art, color, ((at[0] - wide) * f, (at[1] - tall) * f, wide * 2 * f, tall * 2 * f))

    def box(self, x: float, y: float, w: float, h: float, color: Color, round_: float = 0) -> None:
        f = self.FINE
        pygame.draw.rect(self.art, color, (x * f, y * f, w * f, h * f), border_radius=int(round_ * f))

    def limb(self, points, thick: float, color: Color) -> None:
        """A thick line with round ends and joints."""
        for a, b in zip(points, points[1:]):
            length = math.dist(a, b)
            if length > 0.01:
                dx, dy = (b[1] - a[1]) / length * thick / 2, (a[0] - b[0]) / length * thick / 2
                self.poly([(a[0] + dx, a[1] + dy), (b[0] + dx, b[1] + dy), (b[0] - dx, b[1] - dy), (a[0] - dx, a[1] - dy)], color)
        for p in points:
            self.circle(p, thick / 2, color)

    def curve(self, at: Point, wide: float, tall: float, start: float, end: float, thick: float, color: Color) -> None:
        """Part of an oval; angles in degrees, clockwise from the right."""
        self.limb([(at[0] + wide * math.cos(math.radians(start + (end - start) * i / 12)), at[1] + tall * math.sin(math.radians(start + (end - start) * i / 12)))
                   for i in range(13)], thick, color)

    def glow(self, at: Point, radius: float, color: Color, strength: int = 90) -> None:
        f, size = self.FINE, int(radius * 2 * self.FINE)
        light = Surface((size, size), pygame.SRCALPHA)
        for i in range(10):
            pygame.draw.circle(light, (*color, int(strength * ((i + 1) / 10) ** 2)), (size // 2, size // 2), size / 2 * (1 - i / 10))
        self.art.blit(light, (at[0] * f - size / 2, at[1] * f - size / 2))

    # --- scenery ---

    def sky(self, high: Color, middle: Color, low: Color, horizon: float) -> None:
        self.art.fill(low)
        for y in range(0, int(horizon) + 4, 4):
            t = min(1.0, y / horizon)
            self.box(0, y, self.SIZE[0], 4.5, mix(high, middle, t * 2) if t < 0.5 else mix(middle, low, t * 2 - 1))

    def stars(self, count: int, until: float, seed: int = 1) -> None:
        rng = Random(seed)
        for _ in range(count):
            self.circle((rng.uniform(0, self.SIZE[0]), rng.uniform(0, until)), rng.uniform(0.6, 1.8), (232, 238, 255))

    def cloud(self, x: float, y: float, size: float, color: Color = (255, 255, 255)) -> None:
        for dx, dy, r in ((-1.2, 0.1, 0.45), (-0.5, -0.2, 0.62), (0.3, -0.1, 0.55), (1.0, 0.12, 0.42)):
            self.circle((x + dx * size, y + dy * size), r * size, color)
        self.box(x - 1.3 * size, y + 0.05 * size, 2.4 * size, 0.48 * size, color, 0.24 * size)

    def hills(self, base: float, tall: float, color: Color, seed: int, waves: float = 2.0) -> None:
        shift = Random(seed).uniform(0, 6.28)
        wide = self.SIZE[0]
        points = [(x, base - tall * (0.55 + 0.32 * math.sin(waves * 6.28 * x / wide + shift) + 0.13 * math.sin(waves * 17 * x / wide + shift * 2))) for x in range(0, wide + 12, 12)]
        self.poly([(0, base + 200), *points, (wide, base + 200)], color)

    def mountain(self, x: float, base: float, wide: float, tall: float, color: Color, snow: Color | None = (248, 250, 255)) -> None:
        top = (x, base - tall)
        self.poly([(x - wide, base), top, (x + wide, base)], color)
        self.poly([top, (x + wide, base), (x + wide * 0.15, base)], shade(color, 0.86))
        if snow:
            a, b = (x - wide * 0.3, base - tall * 0.7), (x + wide * 0.3, base - tall * 0.7)
            self.poly([top, b, (x + wide * 0.14, base - tall * 0.76), (x, base - tall * 0.66), (x - wide * 0.14, base - tall * 0.76), a], snow)

    def pine(self, x: float, y: float, tall: float, color: Color, snow: bool = False) -> None:
        self.box(x - tall * 0.04, y - tall * 0.14, tall * 0.08, tall * 0.14, (104, 76, 54))
        for i, wide in enumerate((0.30, 0.24, 0.17)):
            low = y - tall * (0.10 + i * 0.26)
            self.poly([(x - tall * wide, low), (x, low - tall * 0.42), (x + tall * wide, low)], shade(color, 0.86 + i * 0.09))
            if snow:
                self.poly([(x - tall * wide * 0.5, low - tall * 0.21), (x, low - tall * 0.42), (x + tall * wide * 0.5, low - tall * 0.21), (x, low - tall * 0.25)], (244, 248, 255))

    def tree(self, x: float, y: float, tall: float, colors: tuple[Color, ...]) -> None:
        self.limb([(x, y), (x, y - tall * 0.6)], tall * 0.09, (104, 76, 54))
        for i, (dx, dy, r) in enumerate(((-0.22, 0.58, 0.20), (0.24, 0.60, 0.20), (-0.10, 0.80, 0.22), (0.13, 0.82, 0.20), (0.0, 0.66, 0.24))):
            self.circle((x + dx * tall, y - dy * tall), r * tall, colors[i % len(colors)])

    def palm(self, x: float, y: float, tall: float, lean: float = 0.15, color: Color = (70, 160, 84)) -> None:
        top = x + tall * lean, y - tall
        self.limb([(x, y), (x + tall * lean * 0.3, y - tall * 0.5), top], tall * 0.055, (134, 98, 66))
        for i, angle in enumerate((-175, -140, -100, -62, -28, 5, 30, 155)):
            a, r = math.radians(angle), tall * 0.38
            tip = top[0] + math.cos(a) * r, top[1] + math.sin(a) * r * 0.8 + r * 0.34
            bend = top[0] + math.cos(a) * r * 0.55, top[1] + math.sin(a) * r * 0.62 - r * 0.10
            self.poly([top, (bend[0], bend[1] - tall * 0.045), tip, (bend[0], bend[1] + tall * 0.045)], shade(color, 0.85 if i % 2 else 1.05))

    def car(self, x: float, y: float, size: float) -> None:
        """The car from the side; x, y is the ground under its middle."""
        s, self.shows_car = size, True
        self.oval((x, y), 1.15 * s, 0.07 * s, (40, 44, 54))
        self.poly([(x - 1.05 * s, y - 0.12 * s), (x - 1.05 * s, y - 0.42 * s), (x - 0.5 * s, y - 0.48 * s), (x + 0.3 * s, y - 0.46 * s), (x + 0.95 * s, y - 0.33 * s),
                   (x + 1.08 * s, y - 0.12 * s)], self.paint)
        self.poly([(x - 0.42 * s, y - 0.46 * s), (x + 0.22 * s, y - 0.46 * s), (x + 0.02 * s, y - 0.40 * s), (x - 0.36 * s, y - 0.40 * s)], (48, 34, 36))
        self.limb([(x + 0.30 * s, y - 0.44 * s), (x + 0.12 * s, y - 0.68 * s)], 0.035 * s, (190, 220, 232))
        self.box(x - 1.0 * s, y - 0.30 * s, 2.0 * s, 0.045 * s, (250, 246, 240))
        for dx in (-0.62, 0.64):
            self.circle((x + dx * s, y - 0.15 * s), 0.19 * s, (30, 30, 36))
            self.circle((x + dx * s, y - 0.15 * s), 0.10 * s, (200, 204, 212))

    # --- people ---

    def person(self, look: Look, hip: Point, u: float, arms, legs=(), face: str = "smile", glasses: bool = False, lean: float = 0.0, hat: Color | None = None,
               scarf: Color | None = None, top: Color | None = None, front_arms: bool = True) -> tuple[Point, Point]:
        """All lengths are in heads (half its height). Arms and legs are lists of points as seen from shoulder and hip,
        the left ones of the picture first. A face of "back" looks away. Returns where the hands are."""
        top = top or look.top
        x, y = hip
        sx, sy = x + lean * u, y - 3.0 * u                 # between the shoulders
        head = sx + lean * 0.4 * u, sy - 1.45 * u
        shoulders = [(sx - 1.0 * u, sy + 0.28 * u), (sx + 1.0 * u, sy + 0.28 * u)]
        if look.has_long_hair and face != "back":
            for dx, dy, r in ((-0.75, 0.25, 0.62), (0.75, 0.25, 0.62), (-0.85, 0.95, 0.45), (0.85, 0.95, 0.45)):
                self.circle((head[0] + dx * u, head[1] + dy * u), r * u, shade(look.hair, 0.92))
        for side, leg in zip((-1, 1), legs):
            start = x + side * 0.5 * u, y
            points = [start, *((start[0] + dx * u, start[1] + dy * u) for dx, dy in leg)]
            self.limb(points, 0.92 * u, look.bottom)
            foot = points[-1]
            self.oval((foot[0] + side * 0.22 * u, foot[1] + 0.12 * u), 0.62 * u, 0.32 * u, (70, 56, 52))
        hands = []

        def draw_arms() -> None:
            for start, arm in zip(shoulders, arms):
                points = [start, *((start[0] + dx * u, start[1] + dy * u) for dx, dy in arm)]
                self.limb(points, 0.66 * u, shade(top, 0.90))
                self.circle(points[-1], 0.40 * u, look.skin)
                hands.append(points[-1])

        if not front_arms:
            draw_arms()
        self.limb([(sx, sy + 0.2 * u), (sx, head[1] + 0.6 * u)], 0.72 * u, shade(look.skin, 0.9))
        self.poly([(shoulders[0][0] - 0.12 * u, shoulders[0][1]), (sx - 0.5 * u, sy - 0.12 * u), (sx + 0.5 * u, sy - 0.12 * u), (shoulders[1][0] + 0.12 * u, shoulders[1][1]),
                   (x + 0.92 * u, y + 0.25 * u), (x - 0.92 * u, y + 0.25 * u)], top)
        if scarf:
            self.limb([(sx - 0.62 * u, sy - 0.12 * u), (sx + 0.62 * u, sy - 0.12 * u)], 0.55 * u, scarf)
            self.limb([(sx + 0.4 * u, sy), (sx + 0.5 * u, sy + 1.3 * u)], 0.42 * u, shade(scarf, 0.9))
        if front_arms:
            draw_arms()
        self._head(look, head, u, face, glasses, hat)
        return hands[0], hands[1]

    def _head(self, look: Look, head: Point, u: float, face: str, glasses: bool, hat: Color | None) -> None:
        x, y = head
        if face == "back":
            self.oval(head, 0.98 * u, 1.08 * u, look.hair)
            if look.has_long_hair:
                self.box(x - 0.98 * u, y, 1.96 * u, 1.55 * u, look.hair, 0.6 * u)
        else:
            for side in (-1, 1):
                self.circle((x + side * 0.9 * u, y + 0.12 * u), 0.2 * u, shade(look.skin, 0.93))
            self.oval(head, 0.92 * u, 1.05 * u, look.skin)
            if look.has_long_hair:
                self.poly([(x - 1.0 * u, y + 0.15 * u), (x - 0.92 * u, y - 0.7 * u), (x - 0.2 * u, y - 1.22 * u), (x + 0.6 * u, y - 1.08 * u), (x + 1.0 * u, y - 0.4 * u),
                           (x + 0.98 * u, y + 0.15 * u), (x + 0.68 * u, y - 0.42 * u), (x - 0.15 * u, y - 0.52 * u), (x - 0.72 * u, y - 0.32 * u)], look.hair)
            else:
                self.poly([(x - 0.98 * u, y - 0.05 * u), (x - 0.98 * u, y - 0.65 * u), (x - 0.5 * u, y - 1.18 * u), (x + 0.4 * u, y - 1.22 * u), (x + 0.98 * u, y - 0.7 * u),
                           (x + 0.96 * u, y - 0.05 * u), (x + 0.74 * u, y - 0.5 * u), (x + 0.2 * u, y - 0.62 * u), (x - 0.7 * u, y - 0.48 * u)], look.hair)
            for side in (-1, 1):
                eye = x + side * 0.38 * u, y + 0.08 * u
                if glasses:
                    self.box(eye[0] - 0.33 * u, eye[1] - 0.2 * u, 0.66 * u, 0.42 * u, (30, 34, 48), 0.16 * u)
                elif face == "laugh":
                    self.curve((eye[0], eye[1] + 0.08 * u), 0.17 * u, 0.15 * u, 190, 350, 0.09 * u, (60, 42, 40))
                else:
                    self.oval(eye, 0.10 * u, 0.14 * u, (60, 42, 40))
                self.circle((x + side * 0.6 * u, y + 0.42 * u), 0.15 * u, mix(look.skin, (240, 120, 110), 0.35))
            if glasses:
                self.limb([(x - 0.12 * u, y + 0.02 * u), (x + 0.12 * u, y + 0.02 * u)], 0.08 * u, (30, 34, 48))
            if face == "laugh":
                mouth = [(x + 0.36 * u * math.cos(a), y + 0.44 * u + 0.36 * u * math.sin(a)) for a in (i * math.pi / 10 for i in range(11))]
                self.poly(mouth, (150, 50, 52))
                self.box(x - 0.28 * u, y + 0.44 * u, 0.56 * u, 0.10 * u, (255, 255, 255))
            else:
                self.curve((x, y + 0.38 * u), 0.3 * u, 0.24 * u, 20, 160, 0.09 * u, (150, 60, 56))
        if hat:
            self.poly([(x - 1.02 * u, y - 0.35 * u), (x - 0.85 * u, y - 1.1 * u), (x, y - 1.45 * u), (x + 0.85 * u, y - 1.1 * u), (x + 1.02 * u, y - 0.35 * u)], hat)
            self.limb([(x - 0.92 * u, y - 0.45 * u), (x + 0.92 * u, y - 0.45 * u)], 0.36 * u, shade(hat, 0.85))
            self.circle((x, y - 1.5 * u), 0.3 * u, (250, 250, 250))
