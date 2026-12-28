"""Poses, and small things that appear in several pictures."""
from __future__ import annotations

from ..color import shade
from .canvas import Canvas

UP, WIDE = [(-0.9, -1.2), (-0.7, -2.9)], [(-1.4, 0.3), (-2.7, -0.5)]
STAND = ([(-0.1, 2.1), (-0.15, 4.1)], [(0.1, 2.1), (0.15, 4.1)])
SIT = ([(-0.5, 1.0), (-0.5, 2.9)], [(0.5, 1.0), (0.5, 2.9)])
FLAT = ([(-1.5, 0.35), (-2.9, 0.9)], [(1.2, 0.5), (2.6, 1.0)])      # on the ground
DOWN = [(-0.35, 1.3), (-0.2, 2.6)]
WOOD, DARK_WOOD = (170, 118, 78), (122, 82, 56)


def mirrored(arm):
    return [(-x, y) for x, y in arm]


def cone_of_ice(c: Canvas, x: float, y: float, s: float, *scoops) -> None:
    c.poly([(x - 0.5 * s, y), (x + 0.5 * s, y), (x, y + 1.5 * s)], (224, 166, 92))
    for i, color in enumerate(scoops):
        c.circle((x, y - 0.25 * s - i * 0.75 * s), 0.6 * s, color)


def cup(c: Canvas, x: float, y: float, s: float, color=(250, 248, 242), steam=(255, 255, 255)) -> None:
    c.curve((x + 0.62 * s, y - 0.45 * s), 0.28 * s, 0.26 * s, -90, 90, 0.14 * s, color)
    c.poly([(x - 0.6 * s, y - 0.95 * s), (x + 0.6 * s, y - 0.95 * s), (x + 0.42 * s, y), (x - 0.42 * s, y)], color)
    c.oval((x, y - 0.95 * s), 0.6 * s, 0.14 * s, (110, 70, 46))
    for dx in (-0.2, 0.2):
        c.limb([(x + dx * s, y - 1.3 * s), (x + (dx + 0.14) * s, y - 1.6 * s), (x + dx * s, y - 1.95 * s)], 0.09 * s, steam)


def table(c: Canvas, x: float, y: float, wide: float, tall: float, color=WOOD) -> None:
    for side in (-1, 1):
        c.limb([(x + side * wide * 0.8, y), (x + side * wide * 0.86, y + tall)], 9, shade(color, 0.75))
    c.box(x - wide, y - 7, wide * 2, 16, color, 6)


def fire(c: Canvas, x: float, y: float, s: float) -> None:
    c.glow((x, y - 20 * s), 130 * s, (255, 150, 60), 100)
    for a, b in (((-34, 6), (30, -8)), ((34, 6), (-30, -8))):
        c.limb([(x + a[0] * s, y + a[1] * s), (x + b[0] * s, y + b[1] * s)], 12 * s, DARK_WOOD)
    for wide, tall, color in ((30, 84, (255, 110, 40)), (21, 58, (255, 176, 60)), (11, 32, (255, 240, 170))):
        c.poly([(x - wide * s, y - 4 * s), (x - wide * 0.8 * s, y - tall * 0.4 * s), (x - wide * 0.3 * s, y - tall * 0.55 * s), (x + wide * 0.1 * s, y - tall * s), (x + wide * 0.5 * s, y - tall * 0.5 * s), (x + wide * s, y - 4 * s)], color)
        c.oval((x, y - 6 * s), wide * s, 11 * s, color)


def torch(c: Canvas, x: float, y: float) -> None:
    c.limb([(x, y), (x, y + 44)], 9, DARK_WOOD)
    c.glow((x, y - 10), 74, (255, 160, 60), 100)
    c.oval((x, y - 12), 11, 20 + 3 * c.swing(11, x), (255, 150, 50))
    c.oval((x, y - 7), 6, 11, (255, 230, 150))


def sheep(c: Canvas, x: float, y: float, s: float, side: int = 1) -> None:
    dark = (62, 54, 56)
    for dx in (-0.55, -0.25, 0.3, 0.6):
        c.limb([(x + dx * s, y - 0.5 * s), (x + dx * s, y)], 0.14 * s, dark)
    for dx, dy, r in ((-0.55, 0.85, 0.42), (0, 0.98, 0.5), (0.5, 0.88, 0.42), (-0.2, 0.68, 0.42), (0.3, 0.68, 0.42)):
        c.circle((x + dx * s, y - dy * s), r * s, (250, 248, 240) if dy > 0.8 else (232, 228, 220))
    head = x + side * 0.98 * s, y - 1.0 * s
    c.oval(head, 0.24 * s, 0.32 * s, dark)
    c.oval((head[0] - side * 0.2 * s, head[1] - 0.12 * s), 0.17 * s, 0.08 * s, dark)
    c.circle((head[0], head[1] - 0.28 * s), 0.2 * s, (250, 248, 240))
    c.circle((head[0] + side * 0.05 * s, head[1] - 0.04 * s), 0.055 * s, (255, 255, 255))


def balloon(c: Canvas, x: float, y: float, r: float, colors) -> None:
    """The middle of the ball is given."""
    c.poly([(x - 0.86 * r, y + 0.5 * r), (x + 0.86 * r, y + 0.5 * r), (x + 0.24 * r, y + 1.4 * r), (x - 0.24 * r, y + 1.4 * r)], shade(colors[0], 0.9))
    c.circle((x, y), r, colors[0])
    c.oval((x, y), 0.66 * r, r, colors[1])
    c.poly([(x - 0.62 * r, y + 0.4 * r), (x + 0.62 * r, y + 0.4 * r), (x + 0.17 * r, y + 1.4 * r), (x - 0.17 * r, y + 1.4 * r)], colors[1])
    c.oval((x, y), 0.28 * r, r, colors[0])
    c.poly([(x - 0.27 * r, y + 0.3 * r), (x + 0.27 * r, y + 0.3 * r), (x + 0.07 * r, y + 1.4 * r), (x - 0.07 * r, y + 1.4 * r)], colors[0])
