"""Colours, and what a surface is like."""
from __future__ import annotations

import colorsys
from dataclasses import dataclass

Color = tuple[int, int, int]


def mixed(a: Color, b: Color, share: float) -> Color:
    return tuple(round(u + (v - u) * share) for u, v in zip(a, b))


def shaded(color: Color, much: float) -> Color:
    """much < 0: darker, and towards violet; much > 0: lighter, and towards yellow. Nicer than mixing with black and white."""
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in color))
    goal = 0.74 if much < 0 else 0.14
    off = (goal - h + 0.5) % 1 - 0.5
    h = (h + off * min(0.16, abs(much) * 0.22)) % 1
    if much < 0:
        s, v = min(1, s * (1 - much * 0.25)), v * (1 + much)
    else:
        s, v = s * (1 - much * 0.55), v + (1 - v) * much
    return tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h, s, v))


@dataclass(frozen=True)
class Paint:
    """volume: 0 is flat like paper, 1 is round like a ball, more is puffier.
    grain: (width, height, strength) of the texture: (3, 3, .2) is stone, (2, 14, .25) bark, (10, 2, .2) wood lying down.
    glow: 1 is not shaded at all, as for lights and eyes."""
    color: Color
    volume: float = 1.0
    grain: tuple[float, float, float] | None = None
    bottom: Color | None = None          # the colour at the lower end; it changes gradually
    glow: float = 0.0


def paint_of(what) -> Paint:
    return what if isinstance(what, Paint) else Paint(tuple(what))
