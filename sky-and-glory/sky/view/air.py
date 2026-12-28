"""Light, sky and haze."""
from __future__ import annotations

from dataclasses import dataclass

Color = tuple[int, int, int]


@dataclass(frozen=True)
class Air:
    sky: tuple[Color, Color, Color] = ((38, 104, 190), (104, 170, 226), (206, 228, 238))    # from high up down to the horizon
    fog: Color = (200, 222, 234)
    ambient: float = 0.60
    light: tuple[float, float, float] = (1.0, 1.0, 1.0)
    sun: tuple[float, float, float] = (-0.55, 0.62, 0.40)
    fog_range: tuple[float, float] = (3500.0, 30000.0)
    sea: Color = (30, 92, 132)


WEATHER = {
    "clear": Air(),
    "showers": Air(((70, 112, 160), (134, 168, 198), (212, 222, 226)), (196, 208, 216), 0.62, (0.97, 0.98, 1.0), (-0.40, 0.70, 0.45), (3000.0, 25000.0), (40, 92, 116)),
    "winter": Air(((104, 118, 134), (148, 160, 170), (190, 198, 202)), (176, 186, 192), 0.66, (0.92, 0.95, 1.0), (-0.30, 0.66, -0.50), (1500.0, 14000.0), (46, 74, 82)),
    "evening": Air(((40, 70, 140), (150, 130, 150), (250, 186, 130)), (228, 180, 148), 0.56, (1.12, 0.92, 0.76), (0.30, 0.32, -0.80), (3000.0, 26000.0), (52, 76, 108)),
    "broken": Air(((44, 96, 172), (120, 166, 210), (232, 222, 202)), (214, 214, 208), 0.60, (1.04, 1.0, 0.92), (-0.66, 0.50, -0.42), (3500.0, 27000.0), (36, 88, 122)),
}
STUDIO = Air(ambient=0.62, fog_range=(1e6, 2e6), sun=(0.3, 0.8, 0.55))
