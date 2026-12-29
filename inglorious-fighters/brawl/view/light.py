from __future__ import annotations

from dataclasses import dataclass

Color = tuple[int, int, int]


@dataclass(frozen=True)
class Light:
    """An evening in the mountains."""
    sky: tuple[Color, Color, Color] = ((44, 74, 150), (178, 138, 160), (255, 196, 136))    # from high up down to the horizon
    fog: Color = (236, 182, 150)
    ambient: float = 0.56
    color: tuple[float, float, float] = (1.10, 0.98, 0.84)
    sun: tuple[float, float, float] = (-0.52, 0.66, 0.54)
    fog_range: tuple[float, float] = (40.0, 420.0)
    clouds: float = 0.55
    disc: float = 1.0          # the sun or the moon itself
    stars: float = 0.0
    aurora: float = 0.0
