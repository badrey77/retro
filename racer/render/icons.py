"""Power-up icons, drawn from shapes on a 100 x 100 canvas."""
from __future__ import annotations

from functools import lru_cache

import pygame
from pygame import Rect, Surface, Vector2

from ..garage import PowerUp


class IconPainter:
    CANVAS = 100
    DETAIL = 4

    def __init__(self) -> None:
        self._painters = {
            PowerUp.LIGHTNING: self._lightning, PowerUp.COMET: self._comet, PowerUp.FLAME: self._flame,
            PowerUp.FEATHER: self._feather, PowerUp.ROCK: self._rock, PowerUp.ANCHOR: self._anchor,
        }

    def paint(self, power_up: PowerUp, size: int) -> Surface:
        side = self.CANVAS * self.DETAIL
        self._art = Surface((side, side), pygame.SRCALPHA)
        self._painters[power_up]()
        return pygame.transform.smoothscale(self._art, (size, size))

    def _shape(self, color, *points) -> None:
        pygame.draw.polygon(self._art, color, [Vector2(p) * self.DETAIL for p in points])

    def _line(self, color, start, end, width: float) -> None:
        self._stroke(color, (start, end), width)

    def _stroke(self, color, points, width: float) -> None:
        """A thick line with round ends and joints."""
        a = [Vector2(p) * self.DETAIL for p in points]
        for start, end in zip(a, a[1:]):
            side = (end - start).normalize().rotate(90) * width * self.DETAIL / 2
            pygame.draw.polygon(self._art, color, (start - side, end - side, end + side, start + side))
        for p in a:
            pygame.draw.circle(self._art, color, p, width * self.DETAIL / 2)

    def _disc(self, color, centre, radius: float) -> None:
        pygame.draw.circle(self._art, color, Vector2(centre) * self.DETAIL, radius * self.DETAIL)

    def _lightning(self) -> None:
        self._shape((214, 146, 20), (62, 4), (18, 56), (45, 56), (34, 97), (84, 40), (56, 40), (74, 4))
        self._shape((255, 210, 62), (60, 4), (18, 54), (47, 54), (36, 90), (78, 41), (52, 41), (70, 4))

    def _comet(self) -> None:
        for color, spread in (((108, 78, 190), 24), ((158, 128, 232), 15), ((214, 198, 255), 7)):
            self._shape(color, (4, 6), (68 + spread * .7, 68 - spread * .7), (68 - spread * .7, 68 + spread * .7))
        self._disc((108, 78, 190), (68, 68), 25)
        self._disc((236, 228, 255), (68, 68), 19)
        self._disc((196, 178, 246), (62, 73), 5)
        self._disc((196, 178, 246), (75, 63), 4)

    def _flame(self) -> None:
        outer = ((52, 3), (62, 24), (80, 42), (86, 64), (76, 86), (52, 97), (27, 88), (15, 66), (20, 46),
                 (31, 30), (36, 46), (46, 30))
        self._shape((236, 78, 36), *outer)
        self._shape((255, 164, 48), *(Vector2(52, 92) + (Vector2(p) - Vector2(52, 92)) * 0.68 for p in outer))
        self._shape((255, 232, 130), *(Vector2(52, 90) + (Vector2(p) - Vector2(52, 90)) * 0.36 for p in outer))

    def _feather(self) -> None:
        self._shape((150, 214, 226), (92, 6), (62, 10), (36, 28), (22, 52), (20, 78), (46, 76), (68, 62),
                    (62, 58), (80, 46), (74, 41), (88, 28))
        self._shape((214, 242, 248), (92, 6), (62, 10), (36, 28), (22, 52), (20, 78))
        self._line((82, 142, 160), (84, 14), (9, 93), 4)

    def _rock(self) -> None:
        self._shape((104, 108, 118), (8, 74), (18, 42), (42, 18), (68, 20), (90, 48), (94, 76), (76, 88), (24, 88))
        self._shape((162, 166, 176), (18, 42), (42, 18), (68, 20), (58, 44), (32, 52))
        self._shape((134, 138, 148), (68, 20), (90, 48), (94, 76), (66, 66), (58, 44))
        self._shape((118, 122, 132), (32, 52), (58, 44), (66, 66), (44, 88), (24, 88))

    def _anchor(self) -> None:
        blue = (92, 160, 232)
        self._disc(blue, (50, 16), 13)
        pygame.draw.circle(self._art, (0, 0, 0, 0), Vector2(50, 16) * self.DETAIL, 6 * self.DETAIL)
        self._line(blue, (50, 30), (50, 88), 9)
        self._line(blue, (30, 40), (70, 40), 9)
        self._stroke(blue, ((14, 60), (19, 74), (32, 86), (50, 91), (68, 86), (81, 74), (86, 60)), 9)
        self._shape(blue, (4, 66), (13, 46), (27, 62))
        self._shape(blue, (96, 66), (87, 46), (73, 62))


@lru_cache(maxsize=None)
def power_up_icon(power_up: PowerUp, size: int) -> Surface:
    return IconPainter().paint(power_up, size)


def draw_icon(target: Surface, power_up: PowerUp, rect: Rect) -> None:
    target.blit(power_up_icon(power_up, rect.w), rect)
