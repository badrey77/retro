from __future__ import annotations

from dataclasses import dataclass

Color = tuple[int, int, int]


@dataclass(frozen=True)
class Light:
    """Noon in the desert."""
    sky: tuple[Color, Color, Color] = ((52, 122, 196), (142, 190, 214), (244, 218, 170))    # from high up down to the horizon
    fog: Color = (236, 206, 160)
    ambient: float = 0.52
    color: tuple[float, float, float] = (1.22, 1.08, 0.86)
    sun: tuple[float, float, float] = (0.46, 0.74, 0.50)
    fog_range: tuple[float, float] = (55.0, 460.0)
    clouds: float = 0.5
    disc: float = 1.0
    stars: float = 0.0
    aurora: float = 0.0


NIGHT = Light(((8, 12, 34), (22, 30, 62), (52, 58, 92)), (30, 36, 62), 0.60, (0.36, 0.44, 0.66), (0.40, 0.80, 0.45), (30.0, 260.0), 0.35, 0.8, 1.0)
DAWN = Light(((70, 92, 150), (226, 158, 138), (255, 214, 150)), (246, 196, 150), 0.52, (1.20, 0.88, 0.66), (0.55, 0.34, 0.60), (45.0, 380.0), 0.7)
EVENING = Light(((58, 60, 128), (214, 122, 96), (255, 188, 104)), (240, 158, 104), 0.50, (1.35, 0.86, 0.55), (-0.62, 0.42, 0.66), (45.0, 400.0), 0.8)
LIGHTS = {"noon": Light(), "evening": EVENING, "night": NIGHT, "dawn": DAWN}
