"""Visual and physical flavour of a circuit."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum, auto

from ..config import TrackConfig

Color = tuple[int, int, int]


@dataclass(frozen=True)
class Surface:
    name: str
    grip: float   # multiplier on the car's grip
    drag: float   # extra slowdown proportional to speed


class Texture(Enum):
    """What the ground is covered with."""

    GRASS = auto()
    RIPPLES = auto()
    PEBBLES = auto()
    TILES = auto()
    CRACKS = auto()


class PlantKind(Enum):
    """Things beside the road, with the solid part as a share of the visible radius."""

    LEAFY = ("leafy", 0.38)
    PINE = ("pine", 0.34)
    PALM = ("palm", 0.26)
    CACTUS = ("cactus", 0.45)
    ROCK = ("rock", 0.86)
    BUILDING = ("building", 0.98)
    BARE = ("bare", 0.26)

    def __init__(self, label: str, solid: float) -> None:
        self.label = label
        self.solid = solid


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
    texture: Texture = Texture.GRASS
    plants: tuple[PlantKind, ...] = (PlantKind.LEAFY,)    # repeat one to make it more common
    clumps: int = 170                                     # how much stands beside the road
    layout: dict[str, float] = field(default_factory=dict, hash=False)    # TrackConfig values of its own

    @property
    def label(self) -> str:
        return self.name

    def shape(self, base: TrackConfig) -> TrackConfig:
        """The kind of circuit found in this landscape."""
        return replace(base, **self.layout)


_ASPHALT = Surface("asphalt", 1.0, 0.0)
_LEAFY, _PINE, _PALM, _CACTUS, _ROCK, _BUILDING, _BARE = PlantKind

# The seed picks from these three if no landscape is chosen. Changing them would change existing tracks.
SEEDED_THEMES = (
    Theme("Meadow", (92, 148, 70), (100, 158, 76), (124, 180, 92), (150, 134, 96), (70, 72, 78), (62, 64, 70),
          ((204, 44, 44), (240, 238, 230)), ((46, 104, 52), (58, 122, 58), (76, 134, 54)), (142, 122, 84),
          Surface("asphalt", 1.0, 0.0), Surface("grass", 0.55, 1.1)),
    Theme("Desert", (214, 172, 110), (221, 181, 120), (190, 146, 88), (184, 140, 86), (92, 84, 80), (82, 75, 72),
          ((38, 110, 150), (244, 236, 218)), ((98, 128, 74), (120, 142, 80), (150, 104, 72)), (222, 186, 130),
          Surface("asphalt", 1.0, 0.0), Surface("sand", 0.60, 1.4), Texture.RIPPLES, (_CACTUS, _CACTUS, _LEAFY)),
    Theme("Winter", (226, 234, 240), (218, 228, 236), (198, 212, 224), (184, 196, 208), (82, 90, 102), (73, 81, 93),
          ((214, 72, 40), (250, 250, 250)), ((52, 92, 88), (66, 110, 102), (190, 208, 216)), (240, 246, 250),
          Surface("cold asphalt", 0.9, 0.0), Surface("snow", 0.42, 0.9), plants=(_PINE,)),
)

THEMES = SEEDED_THEMES + (
    Theme("Mountain", (124, 126, 118), (131, 133, 125), (96, 100, 96), (108, 102, 92), (74, 76, 82), (65, 67, 73),
          ((236, 180, 40), (40, 42, 48)), ((48, 88, 62), (60, 102, 70), (118, 122, 130)), (150, 146, 136),
          _ASPHALT, Surface("gravel", 0.50, 1.5), Texture.PEBBLES, (_PINE, _PINE, _ROCK), 210,
          {"wildness": 0.60, "min_radius": 140.0, "road_width": 162.0, "control_points": 16}),
    Theme("Forest", (112, 104, 58), (120, 111, 62), (170, 112, 50), (120, 96, 66), (68, 68, 72), (60, 60, 64),
          ((204, 44, 44), (240, 238, 230)), ((196, 92, 36), (214, 140, 44), (164, 58, 40), (110, 118, 52)),
          (128, 106, 74), _ASPHALT, Surface("leaves", 0.50, 1.2), clumps=330,
          layout={"wildness": 0.50, "min_radius": 160.0, "road_width": 168.0}),
    Theme("Beach", (238, 214, 156), (243, 221, 167), (214, 186, 128), (206, 176, 124), (96, 98, 104), (86, 88, 94),
          ((32, 164, 172), (250, 250, 246)), ((66, 150, 74), (92, 168, 80)), (240, 220, 170),
          _ASPHALT, Surface("sand", 0.58, 1.5), Texture.RIPPLES, (_PALM,), 150,
          {"wildness": 0.34, "min_radius": 235.0, "road_width": 208.0}),
    Theme("City", (58, 62, 74), (63, 67, 80), (74, 79, 94), (92, 96, 108), (44, 46, 54), (38, 40, 47),
          ((236, 110, 160), (90, 210, 224)), ((92, 104, 132), (124, 104, 118), (84, 112, 116), (112, 112, 124)),
          (120, 124, 136), _ASPHALT, Surface("pavement", 0.80, 1.3), Texture.TILES, (_BUILDING,), 230,
          {"wildness": 0.30, "min_radius": 135.0, "road_width": 176.0, "control_points": 11}),
    Theme("Volcano", (52, 46, 48), (57, 50, 52), (226, 92, 36), (76, 62, 58), (84, 78, 80), (74, 68, 70),
          ((236, 110, 36), (48, 40, 42)), ((72, 64, 66), (92, 80, 78), (60, 54, 58)), (104, 88, 84),
          _ASPHALT, Surface("ash", 0.48, 1.0), Texture.CRACKS, (_ROCK, _BARE, _BARE), 170,
          {"wildness": 0.52, "min_radius": 155.0, "road_width": 172.0, "control_points": 14}),
)
