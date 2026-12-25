"""Visual and physical flavour of a circuit."""
from __future__ import annotations

from dataclasses import dataclass

Color = tuple[int, int, int]


@dataclass(frozen=True)
class Surface:
    name: str
    grip: float   # multiplier on the car's grip
    drag: float   # extra slowdown proportional to speed


@dataclass(frozen=True)
class Theme:
    name: str
    ground: Color
    ground_alt: Color
    detail: Color
    shoulder: Color
    asphalt: Color
    groove: Color
    kerb: tuple[Color, Color]
    foliage: tuple[Color, ...]
    dust: Color
    road: Surface
    offroad: Surface


THEMES = (
    Theme("Meadow", (92, 148, 70), (100, 158, 76), (124, 180, 92), (150, 134, 96), (70, 72, 78), (62, 64, 70),
          ((204, 44, 44), (240, 238, 230)), ((46, 104, 52), (58, 122, 58), (76, 134, 54)), (142, 122, 84),
          Surface("asphalt", 1.0, 0.0), Surface("grass", 0.55, 1.1)),
    Theme("Desert", (214, 172, 110), (221, 181, 120), (190, 146, 88), (184, 140, 86), (92, 84, 80), (82, 75, 72),
          ((38, 110, 150), (244, 236, 218)), ((98, 128, 74), (120, 142, 80), (150, 104, 72)), (222, 186, 130),
          Surface("asphalt", 1.0, 0.0), Surface("sand", 0.60, 1.4)),
    Theme("Winter", (226, 234, 240), (218, 228, 236), (198, 212, 224), (184, 196, 208), (82, 90, 102), (73, 81, 93),
          ((214, 72, 40), (250, 250, 250)), ((52, 92, 88), (66, 110, 102), (190, 208, 216)), (240, 246, 250),
          Surface("cold asphalt", 0.9, 0.0), Surface("snow", 0.42, 0.9)),
)
