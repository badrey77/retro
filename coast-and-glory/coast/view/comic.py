"""Quarrels between drivers, told in the panels of a comic."""
from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from functools import lru_cache

import pygame
from pygame import Rect, Surface

from ..color import mix, shade
from ..drive.rival import CHARACTERS
from .canvas import DRIVER, FRIEND, Canvas, Color, Point

INK, PAPER, CAPTION = (24, 22, 32), (255, 253, 246), (255, 222, 84)
WHITE, TEETH, THROAT, TONGUE = (255, 255, 255), (255, 252, 240), (112, 26, 40), (232, 98, 104)
DARE, ANGRY, LAUGH, SULK = "dare", "angry", "laugh", "sulk"
BACKS = {DARE: ((255, 206, 70), (255, 172, 48)), ANGRY: ((240, 74, 58), (190, 36, 48)), LAUGH: ((90, 206, 232), (48, 160, 208)), SULK: ((150, 160, 190), (116, 126, 160))}


@lru_cache(maxsize=None)
def lettering(size: int) -> pygame.font.Font:
    return pygame.font.SysFont("comicsansms,comicneue,bahnschrift,dejavusans,arial", size, True)


def smooth(points: list[Point], rounds: int = 2) -> list[Point]:
    """Cuts the corners off a closed shape."""
    for _ in range(rounds):
        points = [p for a, b in zip(points, points[1:] + points[:1])
                  for p in ((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25), (a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))]
    return points


class Panel(Canvas):
    """Pen and ink. Faces are measured in half heads from the middle of the face."""

    SIZE = 372, 180
    FINE = 3

    def __init__(self, mood: str, pose: int = 0) -> None:
        super().__init__()
        self.mood, self.pose = mood, pose
        self.face_at((0, 0), 1)

    def face_at(self, middle: Point, unit: float, tilt: float = 0.0, side: int = 1) -> None:
        self._middle, self.unit, self._side = middle, unit, side
        self._cos, self._sin = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

    def at(self, x: float, y: float) -> Point:
        x, y = x * self._side * self.unit, y * self.unit
        return self._middle[0] + x * self._cos - y * self._sin, self._middle[1] + x * self._sin + y * self._cos

    # --- the pen ---

    def ink(self, points, color: Color, line: float = 2.4, rounds: int = 2) -> None:
        """A filled shape with an outline."""
        shape = smooth([self.at(*p) for p in points], rounds) if rounds else [self.at(*p) for p in points]
        self.poly(shape, color)
        if line:
            self.limb([*shape, shape[0]], line, INK)

    def stroke(self, points, line: float = 2.4, color: Color = INK) -> None:
        self.limb([self.at(*p) for p in points], line, color)

    def ring(self, x: float, y: float, wide: float, tall: float, color: Color, line: float = 2.4) -> None:
        self.ink([(x + wide * math.cos(a), y + tall * math.sin(a)) for a in (i * math.tau / 20 for i in range(20))], color, line, 0)

    def arc(self, x: float, y: float, wide: float, tall: float, start: float, end: float, line: float = 2.4, color: Color = INK) -> None:
        self.stroke([(x + wide * math.cos(math.radians(a)), y + tall * math.sin(math.radians(a))) for a in (start + (end - start) * i / 10 for i in range(11))], line, color)

    # --- behind the people ---

    def background(self, middle: Point) -> None:
        light, dark = BACKS[self.mood]
        wide, tall = self.SIZE
        self.art.fill(light)
        if self.mood in (ANGRY, LAUGH):    # rays
            for i in range(0, 32, 2):
                a, b = (i + self.pose * 0.5) * math.tau / 32, (i + 1 + self.pose * 0.5) * math.tau / 32
                self.poly([middle, (middle[0] + 460 * math.cos(a), middle[1] + 460 * math.sin(a)), (middle[0] + 460 * math.cos(b), middle[1] + 460 * math.sin(b))], dark)
        for j in range(tall // 8 + 2):    # printed in dots, denser towards the bottom
            for i in range(wide // 8 + 2):
                radius = 3.4 * (j * 8 / tall) ** 1.3
                if radius > 0.7:
                    self.circle((i * 8 + j % 2 * 4, j * 8), radius, mix(light, dark, 0.8) if self.mood in (DARE, SULK) else mix(light, dark, 0.55))

    # --- parts of faces ---

    def eye(self, x: float, y: float, size: float = 0.25, iris: Color = (60, 42, 40), white: Color = WHITE, look: float = 0.3) -> None:
        if self.mood == LAUGH:
            self.arc(x, y + 0.12, size, size * 0.9, 195, 345, 3.2)
            return
        wide = size * (1.15 if self.mood == ANGRY else 1)
        self.ring(x, y, wide, size * (1.0 if self.mood == ANGRY else 0.85), white, 2.0)
        pupil = size * (0.32 if self.mood == ANGRY else 0.5)
        self.ring(x + look * size, y + 0.02, pupil, pupil, iris, 0)
        if self.mood in (DARE, SULK):    # a heavy lid
            self.stroke([(x - wide, y - size * 0.35), (x + wide, y - size * 0.35)], 3.2)

    def brows(self, y: float, color: Color, thick: float = 5.0, apart: float = 0.4) -> None:
        for side in (-1, 1):
            inner, outer = {ANGRY: (0.24, -0.16), LAUGH: (-0.16, -0.02), SULK: (-0.12, 0.10)}.get(self.mood, (0.10, 0.0) if side < 0 else (-0.22, -0.16))
            points = [(side * (apart - 0.27), y + inner), (side * (apart + 0.30), y + outer)]
            self.stroke(points, thick + 2.4)
            self.stroke(points, thick, color)

    def mouth(self, y: float, wide: float = 0.5, lips: Color | None = None) -> None:
        if self.mood == LAUGH:
            tall = 0.62 if self.pose else 0.46
            shape = [(-wide, y - 0.1), (0, y - 0.02), (wide, y - 0.1), (wide * 0.86, y + tall * 0.55), (0, y + tall), (-wide * 0.86, y + tall * 0.55)]
            self.ink(shape, THROAT, 3.4 if lips else 2.6)
            self.ink([(-wide * 0.76, y - 0.03), (0, y + 0.02), (wide * 0.76, y - 0.03), (wide * 0.66, y + 0.13), (-wide * 0.66, y + 0.13)], TEETH, 0, 1)
            self.ink([(-wide * 0.4, y + tall * 0.62), (0, y + tall * 0.42), (wide * 0.4, y + tall * 0.62), (0, y + tall * 0.94)], TONGUE, 0)
        elif self.mood == ANGRY:
            tall = 0.42 if self.pose else 0.30
            shape = [(-wide * 0.8, y), (0, y - 0.12), (wide * 0.8, y), (wide, y + tall), (0, y + tall * 0.9), (-wide, y + tall)]
            self.ink(shape, TEETH, 2.8, 1)
            for i in (-2, -1, 0, 1, 2):
                self.stroke([(i * wide * 0.3, y + 0.0), (i * wide * 0.34, y + tall * 0.92)], 1.5)
            self.stroke([(-wide * 0.86, y + tall * 0.47), (wide * 0.86, y + tall * 0.47)], 1.6)
        elif self.mood == SULK:
            self.arc(0, y + 0.32, wide * 0.7, 0.24, 205, 335, 3.2)
        else:    # a crooked smile
            self.stroke([(-wide * 0.6, y + 0.1), (-wide * 0.1, y + 0.17), (wide * 0.5, y + 0.08), (wide * 0.86, y - 0.1)], 3.4)
            self.stroke([(wide * 0.78, y - 0.2), (wide * 0.98, y - 0.04)], 2.2)

    def nose(self, y: float, size: float = 0.2) -> None:
        self.stroke([(0.02, y - size), (size * 0.8, y + size * 0.4), (-size * 0.2, y + size * 0.55)], 2.4)

    def temper(self) -> None:
        """Steam, a swollen vein, tears of joy: whatever the mood brings along."""
        if self.mood == ANGRY:
            for side in (-1, 1):
                far = 0.12 * self.pose
                for dx, dy, r in ((1.42, -0.42, 0.17), (1.68 + far, -0.62, 0.24), (1.98 + far, -0.92, 0.17)):
                    self.ring(side * dx, dy, r, r * 0.9, WHITE, 2.0)
            for a in (0, 90, 180, 270):
                c, s = math.cos(math.radians(a + 20)), math.sin(math.radians(a + 20))
                self.stroke([(0.62 + 0.24 * c - 0.05 * s, -0.82 + 0.24 * s + 0.05 * c), (0.62 + 0.07 * (c - s), -0.82 + 0.07 * (s + c)), (0.62 - 0.24 * s - 0.05 * c, -0.82 + 0.24 * c - 0.05 * s)], 3.4, (214, 24, 40))
        elif self.mood == LAUGH:
            for side in (-1, 1):
                x, y = side * (0.98 + 0.1 * self.pose), 0.12 + 0.1 * self.pose
                self.ink([(x, y - 0.24), (x + side * 0.15, y + 0.06), (x, y + 0.18), (x - side * 0.10, y + 0.04)], (170, 232, 255), 1.8, 1)


# --- the five who want to race ---

def _bust(c: Panel, color: Color, wide: float = 1.5, neck: Color | None = None) -> None:
    if neck:
        c.ink([(-0.42, 0.6), (0.42, 0.6), (0.5, 1.7), (-0.5, 1.7)], neck, 2.4, 0)
    c.ink([(-wide, 3.2), (-wide * 0.96, 1.72), (-0.55, 1.24), (0.55, 1.24), (wide * 0.96, 1.72), (wide, 3.2)], color, 2.8, 1)


def _vega(c: Panel) -> None:
    """Vain: a mighty quiff, golden sunglasses, a chain and a collar turned up."""
    skin, hair, gold = (236, 178, 128), (250, 214, 96), (255, 206, 60)
    _bust(c, (255, 236, 236), 1.5, shade(skin, 0.86))
    for side in (-1, 1):
        c.ink([(side * 0.42, 1.95), (side * 1.62, 1.9), (side * 1.5, 0.95), (side * 0.66, 1.12)], (226, 60, 110), 2.6, 1)
    c.arc(0, 1.3, 0.42, 0.5, 10, 170, 4.6), c.arc(0, 1.3, 0.42, 0.5, 10, 170, 2.4, gold)
    for side in (-1, 1):
        c.ring(side * 0.98, 0.05, 0.17, 0.25, skin)
    c.ink([(-0.94, -0.7), (0.94, -0.7), (0.96, 0.25), (0.62, 0.92), (0.2, 1.12), (-0.2, 1.12), (-0.62, 0.92), (-0.96, 0.25)], skin)
    c.stroke([(0, 0.98), (0, 1.06)], 2)
    c.brows(-0.42, shade(hair, 0.75), 5)
    c.nose(0.2), c.mouth(0.52, 0.48)
    if c.mood == ANGRY:    # the glasses hang from one ear
        c.eye(-0.4, -0.08), c.eye(0.4, -0.08)
    drop, turn = (0.62, 0.30) if c.mood == ANGRY else (0.0, 0.0)
    for side in (-1, 1):
        y = -0.08 + drop + side * turn
        c.ink([(side * 0.08, y - 0.2), (side * 0.80, y - 0.24), (side * 0.72, y + 0.2), (side * 0.32, y + 0.26)], (60, 34, 72), 3.0, 1)
        c.stroke([(side * 0.44, y - 0.12), (side * 0.32, y + 0.08)], 2.6, (255, 170, 210))
    c.stroke([(-0.1, -0.16 + drop), (0.1, -0.16 + drop)], 4, gold)
    if c.mood == ANGRY:    # a disaster
        c.ink([(-1.02, -0.3), (-1.2, -1.0), (-0.95, -1.75), (-0.7, -1.25), (-0.35, -2.0), (-0.1, -1.35), (0.35, -1.95), (0.5, -1.3), (1.1, -1.6), (1.02, -0.9), (1.0, -0.3), (0.7, -0.72), (0, -0.62), (-0.7, -0.7)], hair, 2.8, 1)
    else:
        c.ink([(-1.02, -0.2), (-1.15, -0.95), (-0.9, -1.6), (-0.1, -1.95), (0.95, -1.95), (1.55, -1.45), (1.25, -1.05), (0.8, -1.05), (1.02, -0.72), (1.0, -0.22), (0.8, -0.72), (0, -0.8), (-0.78, -0.62)], hair, 2.8)
        c.stroke([(-0.7, -1.1), (0.1, -1.5), (1.0, -1.55)], 2), c.stroke([(-0.6, -0.86), (0.2, -1.18), (0.9, -1.25)], 2)
        c.poly([c.at(x, y) for x, y in ((0.98, 0.42), (1.06, 0.62), (1.26, 0.68), (1.06, 0.76), (0.98, 0.98), (0.9, 0.76), (0.7, 0.68), (0.9, 0.62))], WHITE)


def _kestrel(c: Panel) -> None:
    """Punk: a comb of turquoise spikes, headphones, a ring in the nose."""
    skin, hair, phones = (150, 98, 70), (40, 214, 214), (246, 70, 140)
    _bust(c, (44, 44, 58), 1.35, shade(skin, 0.86))
    for side in (-1, 1):
        for i in range(3):
            c.ink([(side * (0.75 + i * 0.24), 1.5 + i * 0.13), (side * (0.87 + i * 0.24), 1.16 + i * 0.13), (side * (0.97 + i * 0.24), 1.58 + i * 0.13)], (214, 220, 232), 1.8, 0)
    stretch = 1.25 if c.mood == ANGRY else 1.0
    spikes = [(-0.55, -0.7)]
    for i in range(5):
        x = -0.52 + i * 0.26
        spikes += [(x * 1.6 - 0.05, (-1.95 - 0.35 * math.sin((i + 0.5) / 5 * math.pi)) * stretch * (1.04 if (i + c.pose) % 2 else 0.96)), (x + 0.16, -1.05)]
    c.ink([*spikes, (0.55, -0.7)], hair, 2.8, 0)
    c.ink([(-0.88, -0.6), (-0.4, -1.02), (0.4, -1.02), (0.88, -0.6), (0.9, 0.2), (0.5, 0.86), (0, 1.08), (-0.5, 0.86), (-0.9, 0.2)], skin)
    c.ink([(-0.34, -0.98), (0.34, -0.98), (0.2, -0.62), (0, -0.52), (-0.2, -0.62)], hair, 2.2, 1)
    for side in (-1, 1):
        if c.mood != LAUGH:
            c.ink([(side * 0.08, -0.22), (side * 0.5, -0.36), (side * 0.92, -0.42), (side * 0.66, 0.0), (side * 0.36, 0.06)], (120, 44, 130), 0, 1)
    c.eye(-0.4, -0.08, 0.25, (30, 130, 120)), c.eye(0.4, -0.08, 0.25, (30, 130, 120))
    c.brows(-0.44, (28, 96, 104), 4.2)
    c.nose(0.24, 0.16), c.arc(0.02, 0.38, 0.09, 0.09, 0, 360, 2.6, (246, 220, 120))
    c.mouth(0.55, 0.42, (190, 40, 110))
    c.arc(0, -0.05, 1.02, 1.12, 200, 340, 7.5), c.arc(0, -0.05, 1.02, 1.12, 200, 340, 3.8, phones)
    for side in (-1, 1):
        c.ink([(side * 0.86, -0.36), (side * 1.24, -0.3), (side * 1.24, 0.36), (side * 0.86, 0.42)], phones, 2.6, 1)
        for i in range(2 if c.mood != SULK else 0):
            x, y = side * (1.5 + i * 0.36), -0.35 - i * 0.42 - 0.12 * ((c.pose + i) % 2)
            c.ring(x, y, 0.1, 0.08, INK, 0), c.stroke([(x + 0.08, y), (x + 0.08, y - 0.34), (x + 0.24, y - 0.26)], 2.4)


def _baron(c: Panel) -> None:
    """An old champion with a leather cap, a monocle, and a moustache with a will of its own."""
    skin, white, leather = (240, 188, 166), (240, 240, 246), (128, 80, 50)
    if c.mood == ANGRY:
        skin = (236, 122, 104)
    _bust(c, (104, 58, 160), 1.55, shade(skin, 0.86))
    c.ink([(-0.8, 1.25), (0.8, 1.2), (0.95, 1.62), (0.2, 1.7), (-0.9, 1.68)], WHITE, 2.6), c.ink([(0.3, 1.6), (0.75, 1.55), (0.95, 2.6), (0.4, 2.6)], WHITE, 2.4, 1)
    c.ink([(-0.92, -0.6), (0.92, -0.6), (1.0, 0.3), (0.72, 0.95), (0, 1.22), (-0.72, 0.95), (-1.0, 0.3)], skin)
    c.eye(-0.4, -0.06, 0.24, (70, 110, 160)), c.eye(0.4, -0.06, 0.24, (70, 110, 160))
    c.brows(-0.42, white, 7.5)
    c.ink([(-0.2, 0.05), (0.2, 0.05), (0.3, 0.42), (0, 0.52), (-0.3, 0.42)], shade(skin, 0.92), 2.4)
    c.mouth(0.72, 0.36)
    lift = {ANGRY: 0.34, LAUGH: -0.42 - 0.1 * c.pose}.get(c.mood, -0.22)
    for side in (-1, 1):
        c.ink([(0, 0.44), (side * 0.5, 0.46), (side * 1.0, 0.56 + lift * 0.4), (side * 1.42, 0.5 + lift), (side * 1.3, 0.78 + lift * 0.6), (side * 0.75, 0.86), (side * 0.12, 0.74)], white, 2.6)
    if c.mood == ANGRY:    # out of the eye, with a crack
        c.stroke([(0.95, 0.4), (1.3, 0.72), (1.42, 0.2)], 2, (200, 160, 60))
        c.ring(1.5, 0.0, 0.27, 0.27, (214, 240, 250), 5), c.stroke([(1.36, -0.2), (1.52, -0.02), (1.44, 0.08), (1.62, 0.22)], 1.8)
    else:
        c.arc(0.4, -0.06, 0.33, 0.33, 0, 360, 5.6), c.arc(0.4, -0.06, 0.33, 0.33, 0, 360, 3, (250, 208, 90))
        c.stroke([(0.7, 0.08), (0.92, 0.5), (0.86, 1.2)], 1.8, (200, 160, 60))
    c.ink([(-1.0, -0.45), (-1.06, -1.0), (-0.65, -1.55), (0, -1.72), (0.65, -1.55), (1.06, -1.0), (1.0, -0.45), (0.5, -0.66), (0, -0.7), (-0.5, -0.66)], leather, 2.8)
    for side in (-1, 1):
        c.ink([(side * 0.88, -0.6), (side * 1.14, -0.5), (side * 1.12, 0.4), (side * 0.92, 0.62), (side * 0.86, 0.2)], shade(leather, 0.86), 2.4, 1)
        c.ring(side * 0.44, -1.08, 0.36, 0.27, (176, 222, 226), 3.4), c.stroke([(side * 0.44 - 0.12, -1.0), (side * 0.44 + 0.08, -1.2)], 2.4, WHITE)
    c.stroke([(-0.1, -1.08), (0.1, -1.08)], 4)


def _nightjar(c: Panel) -> None:
    """Pale, in a hood; only one eye can be seen, and it glows."""
    skin, hood, hair = (214, 208, 232), (52, 44, 92), (24, 22, 40)
    eye = {ANGRY: (255, 40, 60)}.get(c.mood, (170, 90, 255))
    _bust(c, hood, 1.5)
    c.ink([(-1.25, 1.6), (-1.42, 0.2), (-1.1, -1.1), (-0.3, -1.85), (0.35, -2.05), (1.1, -1.1), (1.42, 0.2), (1.25, 1.6), (0, 1.9)], hood, 3)
    c.ink([(-1.02, 1.0), (-1.1, 0.1), (-0.85, -0.85), (0, -1.35), (0.85, -0.85), (1.1, 0.1), (1.02, 1.0), (0, 1.4)], (22, 18, 40), 2)
    c.ink([(-0.72, -0.75), (0.72, -0.75), (0.82, 0.15), (0.45, 0.85), (0, 1.14), (-0.45, 0.85), (-0.82, 0.15)], skin)
    c.glow(c.at(0.36, -0.06), 0.62 * c.unit, eye, 150)
    c.eye(0.36, -0.06, 0.24, eye, (250, 244, 255), 0.0)
    if c.mood == LAUGH:
        c.arc(0.36, 0.06, 0.24, 0.2, 195, 345, 2, eye)
    c.brows(-0.4, hair, 3.6, 0.36)
    c.stroke([(0.04, 0.2), (0.1, 0.34), (0.0, 0.36)], 2)
    if c.mood == LAUGH:    # without opening the mouth much
        c.ink([(-0.42, 0.5), (0, 0.6), (0.42, 0.48), (0.3, 0.74 + 0.08 * c.pose), (0, 0.8 + 0.1 * c.pose), (-0.3, 0.74)], THROAT, 2.4, 1)
        for x in (-0.2, 0.2):
            c.ink([(x - 0.07, 0.58), (x + 0.07, 0.58), (x, 0.72)], TEETH, 0, 0)
    else:
        c.mouth(0.58, 0.32)
    c.ink([(0.5, -1.0), (-0.4, -1.1), (-0.86, -0.6), (-0.92, 0.3), (-0.6, 0.78), (-0.5, 0.3), (-0.22, 0.42), (-0.16, -0.1), (0.1, -0.5)], hair, 2.4)
    c.stroke([(-0.1, -0.8), (-0.5, -0.3), (-0.62, 0.3)], 2, (90, 80, 140))
    c.ink([(-0.16, 1.38), (0.02, 1.62), (0.2, 1.38), (0.08, 1.3), (-0.06, 1.3)], (230, 232, 246), 2, 0)
    if c.mood == ANGRY:
        for side in (-1, 1):
            c.stroke([(side * 1.6, -1.5), (side * 1.4, -1.1), (side * 1.62, -1.0), (side * 1.46, -0.5)], 6), c.stroke([(side * 1.6, -1.5), (side * 1.4, -1.1), (side * 1.62, -1.0), (side * 1.46, -0.5)], 3, (255, 236, 120))


def _comet(c: Panel) -> None:
    """A mountain of muscles in a wrestler's mask, with a red beard. Knows no small letters."""
    skin, mask, flame, beard = (232, 164, 122), (255, 108, 48), (255, 226, 90), (176, 54, 30)
    c.ink([(-2.3, 3.2), (-2.2, 1.5), (-1.3, 0.75), (1.3, 0.75), (2.2, 1.5), (2.3, 3.2)], skin, 3)
    c.ink([(-1.2, 0.9), (-0.8, 0.9), (-0.3, 3.0), (-1.4, 3.0)], (60, 70, 170), 2.6, 0), c.ink([(1.2, 0.9), (0.8, 0.9), (0.3, 3.0), (1.4, 3.0)], (60, 70, 170), 2.6, 0)
    c.ink([(-0.98, -0.9), (-0.5, -1.3), (0.5, -1.3), (0.98, -0.9), (1.12, 0.3), (0.95, 1.0), (0, 1.3), (-0.95, 1.0), (-1.12, 0.3)], mask, 3)
    c.ink([(-0.26, -1.28), (0, -0.55), (0.26, -1.28)], flame, 2.2, 0)
    for side in (-1, 1):
        c.ink([(side * 0.08, -0.02), (side * 0.34, -0.52), (side * 0.5, -0.36), (side * 0.86, -0.72), (side * 0.84, -0.3), (side * 1.06, -0.2), (side * 0.72, 0.24), (side * 0.3, 0.26)], flame, 2.2, 1)
        c.ink([(side * 0.12, -0.02), (side * 0.4, -0.3), (side * 0.74, -0.2), (side * 0.66, 0.14), (side * 0.3, 0.18)], skin, 2, 1)
    c.eye(-0.42, -0.05, 0.2), c.eye(0.42, -0.05, 0.2)
    if c.mood != LAUGH:
        c.brows(-0.3, mask, 3.4)
    puff = 0.1 * c.pose
    c.ink([(-1.12, 0.25), (-0.6, 0.42), (0, 0.32), (0.6, 0.42), (1.12, 0.25), (1.3, 0.8), (1.0, 1.1), (1.05, 1.55 + puff), (0.55, 1.45), (0.3, 1.95 + puff), (0, 1.6), (-0.3, 1.95 + puff), (-0.55, 1.45), (-1.05, 1.55 + puff), (-1.0, 1.1), (-1.3, 0.8)], beard, 2.8, 1)
    c.ink([(-0.22, 0.12), (0.22, 0.12), (0.3, 0.4), (0, 0.5), (-0.3, 0.4)], skin, 2.4)
    c.mouth(0.7, 0.52)


# --- the two in the open car ---

def _driver(c: Panel) -> None:
    look = DRIVER
    _bust(c, look.top, 1.45, shade(look.skin, 0.86))
    for side in (-1, 1):
        c.ring(side * 0.94, 0.08, 0.17, 0.24, look.skin)
    c.ink([(-0.88, -0.7), (0.88, -0.7), (0.92, 0.25), (0.6, 0.88), (0, 1.12), (-0.6, 0.88), (-0.92, 0.25)], look.skin)
    c.eye(-0.38, -0.04, look=-0.3), c.eye(0.38, -0.04, look=-0.3), c.brows(-0.4, look.hair, 5), c.nose(0.24), c.mouth(0.56, 0.44)
    c.ink([(-1.0, -0.05), (-1.08, -0.8), (-0.6, -1.4), (0.1, -1.3), (0.5, -1.5), (1.08, -0.9), (1.0, -0.05), (0.8, -0.6), (0.3, -0.72), (-0.1, -0.52), (-0.7, -0.62)], look.hair, 2.6)


def _friend(c: Panel) -> None:
    look = FRIEND
    c.ink([(-0.7, -1.2), (0.7, -1.2), (1.3, -0.4), (1.2, 0.6), (1.5, 1.5), (0.7, 1.75), (-0.7, 1.75), (-1.5, 1.5), (-1.2, 0.6), (-1.3, -0.4)], shade(look.hair, 0.9), 2.8)
    _bust(c, look.top, 1.25, shade(look.skin, 0.88))
    c.ink([(-0.84, -0.7), (0.84, -0.7), (0.88, 0.2), (0.5, 0.86), (0, 1.08), (-0.5, 0.86), (-0.88, 0.2)], look.skin)
    c.brows(-0.42, shade(look.hair, 0.8), 3.6), c.stroke([(0.02, 0.2), (0.12, 0.32), (0, 0.36)], 2), c.mouth(0.55, 0.4, (190, 50, 60))
    for side in (-1, 1):
        c.ink([(side * 0.08, -0.22), (side * 0.8, -0.24), (side * 0.74, 0.16), (side * 0.22, 0.16)], (34, 38, 56), 2.6, 1), c.stroke([(side * 0.5, -0.12), (side * 0.38, 0.06)], 2.2, (150, 190, 230))
    c.stroke([(-0.12, -0.12), (0.12, -0.12)], 3)
    c.ink([(-1.02, 0.1), (-1.06, -0.75), (-0.5, -1.35), (0.4, -1.35), (1.06, -0.75), (1.02, 0.1), (0.72, -0.5), (0.1, -0.78), (-0.6, -0.44)], look.hair, 2.6)


FACES: dict[str, Callable[[Panel], None]] = {"Vega": _vega, "Kestrel": _kestrel, "Old Baron": _baron, "Nightjar": _nightjar, "Comet": _comet}
CRIES = {ANGRY: {"Vega": "NOOO!", "Kestrel": "#@*%!", "Old Baron": "HARRUMPH!", "Nightjar": "HISSS!", "Comet": "RAAARGH!"},
         LAUGH: {"Vega": "HA HA HA!", "Kestrel": "HA! HA!", "Old Baron": "HO HO HO!", "Nightjar": "HEH HEH...", "Comet": "HAR HAR!"}}


def _shout(target: Surface, text: str, at: Point, size: int, color: Color, tilt: float) -> None:
    """Big letters with a thick outline, drawn into the picture."""
    font = lettering(size)
    wide, tall = font.size(text)
    art = Surface((wide + 12, tall + 12), pygame.SRCALPHA)
    dark = font.render(text, True, INK)
    for i in range(16):
        art.blit(dark, (6 + 4 * math.cos(i * math.tau / 16), 6 + 4 * math.sin(i * math.tau / 16)))
    art.blit(font.render(text, True, color), (6, 6))
    art = pygame.transform.rotozoom(art, tilt, 1)
    target.blit(art, art.get_rect(center=at))


@dataclass(frozen=True)
class Quote:
    """Who says what in one panel, and how the others feel about it."""
    name: str                # of a rival, or "driver" and "friend"
    text: str
    mood: str


class ComicBook:
    """Paints every face once and puts words in its mouth. The faces are ready before the first race."""

    # corners of the two panels, not quite straight
    SHAPES = (((3, 3), (369, 3), (369, 160), (3, 176)), ((3, 18), (369, 3), (369, 176), (3, 176)))

    def __init__(self) -> None:
        self._art: dict[tuple[str, str, int], Surface] = {}
        self._masks: list[Surface] = []

    def prepare(self) -> Iterator[None]:
        for size in (*range(12, 20), 24):    # finding letters takes longest
            lettering(size).render("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,!?'", True, INK)
            yield
        self.panel(Quote(CHARACTERS[0].name, "...", ANGRY))
        yield
        for who in CHARACTERS:
            for mood in (DARE, ANGRY, LAUGH):
                for pose in (0, 1):
                    self._picture(who.name, mood, pose)
                    yield
        for name in ("driver", "friend"):
            for mood in (DARE, LAUGH, SULK):
                self._picture(name, mood, 0)
                yield

    def panel(self, quote: Quote, pose: int = 0) -> Surface:
        is_ours = quote.name not in FACES
        art = self._picture(quote.name, quote.mood, 0 if is_ours else pose).copy()
        self._bubble(art, quote, is_ours)
        if not is_ours:
            who = next(who for who in CHARACTERS if who.name == quote.name)
            text = lettering(13).render(f"{who.name}, {who.title}".upper(), True, INK)
            box = Rect(3, 143, text.get_width() + 14, 20)
            pygame.draw.rect(art, CAPTION, box), pygame.draw.rect(art, INK, box, 2)
            art.blit(text, text.get_rect(center=box.center))
        return self._cut(art, int(is_ours))

    def _picture(self, name: str, mood: str, pose: int) -> Surface:
        if (name, mood, pose) not in self._art:
            c = Panel(mood, pose)
            if name in FACES:
                shake = {ANGRY: (2 if pose else -2, 0), LAUGH: (0, -4 if pose else 1)}.get(mood, (0, 0))
                c.background((88, 90))
                big = 38 if name == "Comet" else 41
                c.face_at((88 + shake[0], 88 + shake[1]), big, {LAUGH: -9, DARE: 4}.get(mood, 0))
                FACES[name](c)
                c.temper()
            else:
                c.background((290, 90))
                people = [("friend", _friend, 30), ("driver", _driver, 32)]
                for who, paint, unit in sorted(people, key=lambda person: person[0] == name):    # the one who talks is in front, next to the words
                    c.face_at((252, 98) if who == name else (324, 100), unit * (1.1 if who == name else 0.94), {LAUGH: 7}.get(mood, -3))
                    paint(c)
            self._art[name, mood, pose] = c.finish()
        return self._art[name, mood, pose]

    @staticmethod
    def _rows(text: str, size: int, width: int) -> list[str]:
        rows = [""]
        for word in text.split():
            longer = f"{rows[-1]} {word}".strip()
            if rows[-1] and lettering(size).size(longer)[0] > width:
                rows.append(word)
            else:
                rows[-1] = longer
        return rows

    def _bubble(self, art: Surface, quote: Quote, is_ours: bool) -> None:
        room = Rect(12, 28, 186, 118) if is_ours else Rect(172, 14, 186, 128)
        is_loud = quote.mood == ANGRY
        cry = CRIES.get(quote.mood, {}).get(quote.name)
        if cry:
            room.y, room.h = 44, 114
        text, size = quote.text.upper(), 19
        while True:
            rows, high = self._rows(text, size, room.w - 34), lettering(size).get_linesize() - 4
            if size <= 12 or len(rows) * high <= room.h - 26 and max(lettering(size).size(row)[0] for row in rows) <= room.w - 30:
                break
            size -= 1
        wide, tall = max(lettering(size).size(row)[0] for row in rows) + 34, len(rows) * high + 26
        box = Rect(0, 0, max(90, wide), tall)
        box.center = room.center
        fine = 3
        big = Surface((art.get_width() * fine, art.get_height() * fine), pygame.SRCALPHA)
        points, count = [], 26 if is_loud else 60
        for i in range(count):    # nearly a box, with round corners, or with spikes
            a = i * math.tau / count
            c, s = math.cos(a), math.sin(a)
            r = (1.06 if i % 2 else 0.93) if is_loud else 1.0
            points.append((box.centerx + math.copysign(abs(c) ** 0.55, c) * box.w / 2 * r, box.centery + math.copysign(abs(s) ** 0.55, s) * box.h / 2 * r))
        y = min(box.bottom - 14, max(box.y + 24, 112))
        tip = (box.right + 24, y + 12) if is_ours else (box.x - 26, y + 6)
        edge = box.right - 5 if is_ours else box.x + 5
        tail = [(edge, y - 11), tip, (edge, y + 7)]
        for grow, color in ((3.0, INK), (0, PAPER)):
            for shape in (tail, points):
                scaled = [(x * fine, y * fine) for x, y in shape]
                pygame.draw.polygon(big, color, scaled)
                if grow:
                    for a, b in zip(scaled, scaled[1:] + scaled[:1]):
                        pygame.draw.line(big, color, a, b, int(grow * 2 * fine)), pygame.draw.circle(big, color, a, grow * fine)
        art.blit(pygame.transform.smoothscale(big, art.get_size()), (0, 0))
        for i, row in enumerate(rows):
            image = lettering(size).render(row, True, INK)
            art.blit(image, image.get_rect(center=(box.centerx, box.centery + (i - (len(rows) - 1) / 2) * high)))
        if cry:
            _shout(art, cry, (264, 27), 24, (255, 236, 90) if quote.mood == ANGRY else WHITE, 3)

    def _cut(self, art: Surface, number: int) -> Surface:
        """To its shape, with a black frame on white paper."""
        if not self._masks:
            wide, tall = Panel.SIZE
            for shape in self.SHAPES:
                big = Surface((wide * 3, tall * 3), pygame.SRCALPHA)
                pygame.draw.polygon(big, WHITE, [(x * 3, y * 3) for x, y in shape])
                self._masks.append(pygame.transform.smoothscale(big, (wide, tall)))
        result = Surface(art.get_size(), pygame.SRCALPHA)
        result.blit(art, (0, 0))
        shape = self.SHAPES[number]
        for thick, color in ((13, WHITE), (6, INK)):
            for a, b in zip(shape, shape[1:] + shape[:1]):
                pygame.draw.line(result, color, a, b, thick) if a[0] == b[0] or a[1] == b[1] else self._slanted(result, a, b, thick, color)
        result.blit(self._masks[number], (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        return result

    @staticmethod
    def _slanted(target: Surface, a: Point, b: Point, thick: float, color: Color) -> None:
        points = [(a[0], a[1] - thick / 2), (b[0], b[1] - thick / 2), (b[0], b[1] + thick / 2), (a[0], a[1] + thick / 2)]
        pygame.draw.polygon(target, color, points), pygame.draw.aalines(target, color, True, points)


class Strip:
    """Two panels at the right of the road: first the rival, then the answer."""

    PLACES = (884, 150), (884, 318)
    ANSWER_AFTER, LASTS = 1.7, 6.4

    def __init__(self, book: ComicBook, theirs: Quote, ours: Quote) -> None:
        self._work = [(0, theirs, 0), (0, theirs, 1), (1, ours, 0)]    # one on each frame, so that nothing stutters
        self._book, self._frames = book, ([], [])
        self.age = 0.0
        self._is_calm = theirs.mood == DARE

    @property
    def is_over(self) -> bool:
        return self.age > self.LASTS

    def draw(self, target: Surface) -> None:
        if self._work:
            place, quote, pose = self._work.pop(0)
            self._frames[place].append(self._book.panel(quote, pose))
        for (x, y), frames, start in zip(self.PLACES, self._frames, (0.0, self.ANSWER_AFTER)):
            age = self.age - start
            if age <= 0 or not frames:
                continue
            panel = frames[0 if self._is_calm else int(age * 7) % len(frames)]
            leaving = max(0.0, 1 - (self.LASTS - self.age) / 0.25)
            if age < 0.22:    # it pops up
                t = age / 0.22
                panel = pygame.transform.smoothscale_by(panel, 0.3 + 0.7 * t + 0.25 * math.sin(t * math.pi))
            middle = x + Panel.SIZE[0] // 2 + int(420 * leaving ** 2), y + Panel.SIZE[1] // 2
            target.blit(panel, panel.get_rect(center=middle))
