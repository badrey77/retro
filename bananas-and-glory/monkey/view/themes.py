"""The air, the light and the colours of each world."""
from __future__ import annotations

from dataclasses import dataclass

Color = tuple[int, int, int]
Light = tuple[float, float, float]


@dataclass(frozen=True)
class Theme:
    sky: tuple[Light, Light, Light]        # from the horizon up
    haze: Light
    haze_range: tuple[float, float]
    above: Light                           # soft light from the sky, and from the ground
    below: Light
    sun: Light
    sun_color: Light
    top: Color                             # of the ground, its sides, and the stones in between
    side: Color
    stone: Color
    wall: Color
    deep: Color                            # what is under everything
    level: float = -6.0
    clouds: float = 0.0
    stars: float = 0.0
    aurora: float = 0.0
    floor: int = 0                         # what the deep is: 0 water, 1 lava, 2 sand
    is_dark: bool = False


THEMES = {
    "jungle": Theme(((0.80, 0.90, 0.72), (0.42, 0.74, 0.88), (0.16, 0.46, 0.82)), (0.66, 0.84, 0.74), (32, 125), (0.50, 0.60, 0.62), (0.24, 0.30, 0.18), (0.45, 0.85, 0.42), (1.05, 0.96, 0.74),
                    (92, 178, 58), (122, 82, 50), (168, 118, 70), (134, 92, 56), (40, 142, 158), clouds=0.8),
    "cave": Theme(((0.03, 0.03, 0.07), (0.02, 0.02, 0.05), (0.01, 0.01, 0.03)), (0.035, 0.035, 0.085), (12, 62), (0.20, 0.20, 0.34), (0.10, 0.07, 0.18), (0.30, 0.90, 0.35), (0.20, 0.20, 0.30),
                  (112, 104, 138), (74, 66, 96), (138, 122, 156), (96, 84, 122), (22, 40, 92), is_dark=True),
    "desert": Theme(((1.00, 0.84, 0.60), (0.62, 0.78, 0.90), (0.20, 0.48, 0.84)), (0.97, 0.84, 0.64), (38, 150), (0.52, 0.50, 0.52), (0.42, 0.32, 0.22), (-0.45, 0.80, 0.30), (1.10, 0.92, 0.66),
                    (238, 200, 128), (196, 140, 84), (222, 176, 112), (202, 152, 96), (206, 160, 98), clouds=0.12, floor=2),
    "pole": Theme(((0.24, 0.34, 0.58), (0.10, 0.16, 0.38), (0.03, 0.05, 0.18)), (0.22, 0.31, 0.53), (34, 130), (0.36, 0.44, 0.68), (0.22, 0.28, 0.44), (0.40, 0.75, 0.50), (0.50, 0.55, 0.72),
                  (236, 244, 255), (142, 178, 222), (196, 224, 250), (170, 206, 244), (22, 56, 104), stars=1.0, aurora=0.9),
    "volcano": Theme(((0.62, 0.20, 0.08), (0.26, 0.08, 0.09), (0.08, 0.03, 0.07)), (0.40, 0.14, 0.08), (26, 115), (0.36, 0.26, 0.32), (0.80, 0.30, 0.10), (-0.40, 0.75, 0.45), (0.85, 0.52, 0.38),
                     (92, 78, 82), (62, 48, 52), (128, 104, 100), (84, 66, 68), (190, 60, 20), clouds=0.0, floor=1)}
