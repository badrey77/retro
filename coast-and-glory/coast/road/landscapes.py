"""What the country around a stage looks like."""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from enum import Enum

from ..color import mix

Color = tuple[int, int, int]


class PlantKind(Enum):
    """Things beside the road, with the solid part as a share of their radius."""

    LEAFY = ("leafy", 0.30)
    PINE = ("pine", 0.28)
    PALM = ("palm", 0.16)
    CACTUS = ("cactus", 0.40)
    ROCK = ("rock", 0.80)
    HOUSE = ("house", 0.95)
    PARASOL = ("parasol", 0.10)
    BARE = ("bare", 0.18)
    TOWER = ("tower", 0.95)
    LAMP = ("lamp", 0.10)
    WINDMILL = ("windmill", 0.45)
    LIGHTHOUSE = ("lighthouse", 0.45)
    HEDGE = ("hedge", 0.0)          # rows of lavender or vines, soft enough to drive through
    LAVA = ("lava", 0.0)            # glowing cracks in the ground
    SHEEP = ("sheep", 0.40)
    BALLOON = ("balloon", 0.0)      # hangs in the air
    RUIN = ("ruin", 0.70)
    BOOTH = ("booth", 0.80)
    CRYSTAL = ("crystal", 0.60)

    def __init__(self, label: str, solid: float) -> None:
        self.label, self.solid = label, solid

    @property
    def faces_road(self) -> bool:
        return self in (PlantKind.HOUSE, PlantKind.LAMP, PlantKind.TOWER, PlantKind.BOOTH)

    @property
    def is_flat(self) -> bool:
        return self in (PlantKind.HEDGE, PlantKind.LAVA)


@dataclass(frozen=True)
class Planting:
    """Plants of one kind, scattered over a belt beside the road or standing in a row along it."""
    kind: PlantKind
    per_1000: float                       # along the road, for both sides together
    belt: tuple[float, float]             # distance from the edge of the road
    size: tuple[float, float]
    colors: tuple[Color, ...]
    in_row: bool = False
    side: int = 0                         # -1 left, 1 right, 0 both


@dataclass(frozen=True)
class Air:
    """Light, sky and haze. The sky runs from high up down to the horizon."""
    sky: tuple[Color, Color, Color]
    fog: Color
    ambient: float = 0.62
    light: tuple[float, float, float] = (1.0, 1.0, 1.0)
    sun: tuple[float, float, float] = (-0.42, 0.78, 0.46)
    fog_range: tuple[float, float] = (2600.0, 9200.0)
    night: float = 0.0                    # how much the lamps matter

    def turned(self, angle: float) -> "Air":
        """With the sun somewhere else around the horizon."""
        x, y, z = self.sun
        c, s = math.cos(angle), math.sin(angle)
        return replace(self, sun=(x * c - z * s, y, x * s + z * c))

    def towards(self, other: "Air", t: float) -> "Air":
        def blend(a, b):
            return tuple(x + (y - x) * t for x, y in zip(a, b))

        return Air(tuple(mix(a, b, t) for a, b in zip(self.sky, other.sky)), mix(self.fog, other.fog, t),
                   self.ambient + (other.ambient - self.ambient) * t, blend(self.light, other.light),
                   blend(self.sun, other.sun), blend(self.fog_range, other.fog_range),
                   self.night + (other.night - self.night) * t)


@dataclass(frozen=True)
class Landscape:
    name: str
    air: Air
    far: Color                            # distant silhouettes
    near: Color
    verge: Color                          # beside the road
    ground: Color
    heights: Color                        # high ground
    summit: Color                         # and the very top
    asphalt: Color
    kerb: tuple[Color, Color]
    dust: Color
    plain: Color                          # the lowland far away, or the sea
    hills: float                          # height of the hills beside the road
    has_sea: bool = False                 # to the left
    terrace: float = 0.0                  # height of the steps of table mountains
    skyline: str = "hills"                # kind of silhouettes: see PanoramaPainter
    disc: tuple[Color, int, float, float] | None = None    # sun or moon: colour, size, height 0..1, place -1..1 from left to right
    stars: bool = False
    plants: tuple[Planting, ...] = field(default=())


_GREENS = ((64, 150, 70), (86, 168, 76), (52, 132, 72))
_PINES = ((44, 104, 78), (56, 122, 84), (36, 90, 74))

COAST = Landscape(
    "Azure Coast",
    Air(((24, 116, 206), (96, 192, 236), (222, 244, 246)), (176, 222, 234), 0.66),
    far=(98, 164, 176), near=(74, 150, 118), verge=(240, 214, 156), ground=(112, 178, 92), heights=(150, 168, 118),
    summit=(196, 188, 164), asphalt=(98, 100, 108), kerb=((226, 60, 52), (244, 244, 240)), dust=(238, 214, 164),
    plain=(28, 146, 190), hills=520, has_sea=True, skyline="islands",
    plants=(Planting(PlantKind.PALM, 8.0, (46, 46), (30, 38), ((70, 168, 84), (92, 180, 78)), in_row=True),
            Planting(PlantKind.PALM, 7, (90, 420), (24, 40), ((70, 168, 84), (110, 184, 80))),
            Planting(PlantKind.LEAFY, 9, (180, 1700), (34, 62), _GREENS, side=1),
            Planting(PlantKind.HOUSE, 3.2, (170, 900), (44, 62), ((250, 246, 236), (252, 226, 190), (246, 214, 206)), side=1),
            Planting(PlantKind.PARASOL, 6, (80, 200), (15, 19), ((236, 74, 66), (250, 190, 50), (50, 150, 214), (250, 250, 246)), side=-1),
            Planting(PlantKind.ROCK, 3, (120, 600), (14, 34), ((186, 176, 160),))))

CANYON = Landscape(
    "Red Canyon",
    Air(((70, 104, 176), (244, 170, 116), (255, 222, 160)), (246, 196, 144), 0.60, (1.06, 0.95, 0.84), (-0.62, 0.52, 0.40)),
    far=(206, 122, 84), near=(180, 92, 62), verge=(228, 168, 108), ground=(216, 142, 84), heights=(196, 98, 62),
    summit=(222, 140, 92), asphalt=(116, 98, 94), kerb=((206, 74, 48), (246, 232, 206)), dust=(236, 180, 120),
    plain=(214, 146, 92), hills=640, terrace=170, skyline="tables",
    plants=(Planting(PlantKind.CACTUS, 9, (70, 1300), (22, 40), ((84, 142, 84), (100, 150, 80))),
            Planting(PlantKind.ROCK, 9, (80, 1300), (16, 60), ((200, 112, 74), (182, 94, 62), (222, 142, 96))),
            Planting(PlantKind.BARE, 3, (90, 800), (24, 36), ((150, 108, 82),))))

ALPS = Landscape(
    "Silver Pass",
    Air(((44, 48, 112), (150, 110, 168), (250, 184, 160)), (206, 166, 180), 0.58, (1.0, 0.90, 0.96), (0.56, 0.48, -0.42)),
    far=(110, 104, 150), near=(82, 88, 122), verge=(150, 172, 104), ground=(104, 154, 92), heights=(140, 132, 144),
    summit=(238, 236, 246), asphalt=(82, 84, 98), kerb=((236, 186, 54), (44, 46, 58)), dust=(170, 166, 160),
    plain=(92, 118, 116), hills=1250, skyline="peaks",
    plants=(Planting(PlantKind.PINE, 30, (60, 1300), (26, 46), _PINES),
            Planting(PlantKind.ROCK, 6, (70, 900), (16, 44), ((142, 142, 152), (122, 124, 136))),
            Planting(PlantKind.HOUSE, 0.8, (170, 500), (46, 58), ((176, 126, 88), (158, 108, 76)))))

_P, _K = Planting, PlantKind
_WHITE = (250, 250, 250)

DUNES = Landscape(
    "Dune Sea",
    Air(((30, 128, 210), (150, 208, 226), (255, 240, 196)), (250, 226, 174), 0.70, (1.05, 1.0, 0.90), (-0.30, 0.86, 0.40)),
    far=(232, 188, 120), near=(240, 200, 128), verge=(246, 214, 146), ground=(242, 202, 126), heights=(236, 186, 108),
    summit=(250, 220, 154), asphalt=(126, 116, 106), kerb=((40, 130, 160), (250, 240, 214)), dust=(248, 214, 142),
    plain=(240, 204, 132), hills=430, skyline="dunes",
    plants=(_P(_K.PALM, 5, (70, 380), (28, 42), ((84, 160, 84), (110, 170, 76))),
            _P(_K.ROCK, 4, (90, 1000), (14, 44), ((222, 176, 116), (204, 156, 100))),
            _P(_K.HOUSE, 1.6, (150, 600), (44, 60), ((244, 220, 176), (236, 206, 160))),
            _P(_K.BARE, 2, (80, 700), (20, 32), ((176, 140, 98),))))

LAVENDER = Landscape(
    "Lavender Hills",
    Air(((72, 120, 206), (180, 190, 230), (255, 228, 190)), (228, 212, 214), 0.66, (1.04, 0.98, 0.92), (-0.56, 0.62, -0.36)),
    far=(140, 134, 176), near=(120, 140, 120), verge=(196, 186, 128), ground=(134, 172, 92), heights=(150, 176, 110),
    summit=(176, 172, 130), asphalt=(100, 98, 110), kerb=((136, 92, 190), (246, 244, 250)), dust=(222, 206, 158),
    plain=(150, 168, 118), hills=460,
    plants=(*(_P(_K.HEDGE, 38, (e, e), (15, 18), ((146, 100, 206), (160, 112, 218), (132, 88, 190)), in_row=True) for e in (80, 118, 156, 194)),
            _P(_K.LEAFY, 6, (260, 1700), (30, 52), _GREENS), _P(_K.PINE, 5, (240, 800), (30, 44), ((58, 116, 74),)),
            _P(_K.HOUSE, 1.6, (260, 800), (46, 60), ((246, 230, 200), (238, 214, 180))),
            _P(_K.WINDMILL, 0.7, (300, 900), (52, 62), ((246, 240, 228),))))

FJORD = Landscape(
    "Pine Fjord",
    Air(((70, 110, 146), (150, 184, 198), (222, 230, 226)), (190, 206, 208), 0.68, (0.94, 0.98, 1.02), (0.36, 0.70, 0.50), (1900.0, 8200.0)),
    far=(120, 146, 158), near=(92, 122, 130), verge=(140, 150, 122), ground=(84, 128, 92), heights=(110, 122, 124),
    summit=(226, 232, 238), asphalt=(80, 86, 94), kerb=((200, 60, 50), (240, 240, 240)), dust=(160, 160, 150),
    plain=(44, 98, 118), hills=1150, has_sea=True, skyline="peaks",
    plants=(_P(_K.PINE, 30, (60, 1100), (26, 48), _PINES), _P(_K.ROCK, 9, (70, 700), (14, 42), ((128, 134, 138), (108, 116, 122))),
            _P(_K.HOUSE, 2.2, (140, 420), (42, 54), ((186, 62, 52), (226, 186, 84), (240, 240, 236)), side=1),
            _P(_K.LIGHTHOUSE, 0.16, (150, 170), (60, 64), (_WHITE,), side=-1)))

SALT = Landscape(
    "Salt Flats",
    Air(((84, 90, 180), (236, 152, 178), (255, 214, 170)), (250, 206, 190), 0.70, (1.04, 0.94, 0.94), (-0.70, 0.42, 0.20), (3200.0, 10500.0)),
    far=(190, 130, 160), near=(206, 150, 160), verge=(248, 236, 230), ground=(244, 230, 226), heights=(214, 170, 166),
    summit=(196, 146, 150), asphalt=(104, 96, 110), kerb=((230, 90, 110), (252, 246, 242)), dust=(250, 240, 236),
    plain=(246, 228, 224), hills=70, skyline="tables", disc=((255, 236, 190), 74, 0.30, -0.12),
    plants=(_P(_K.ROCK, 4, (80, 1100), (12, 46), ((222, 190, 186), (238, 220, 216))), _P(_K.CACTUS, 1.5, (90, 700), (24, 40), ((112, 140, 104),)),
            _P(_K.BARE, 2, (90, 800), (22, 34), ((170, 124, 120),))))

AUTUMN = Landscape(
    "Autumn Vale",
    Air(((80, 112, 170), (240, 188, 130), (255, 226, 176)), (240, 206, 164), 0.62, (1.06, 0.95, 0.82), (-0.60, 0.50, -0.42)),
    far=(176, 124, 90), near=(154, 102, 60), verge=(190, 160, 92), ground=(158, 144, 72), heights=(176, 120, 66),
    summit=(150, 112, 88), asphalt=(94, 88, 92), kerb=((210, 90, 36), (250, 240, 220)), dust=(206, 166, 106),
    plain=(150, 130, 78), hills=620,
    plants=(_P(_K.LEAFY, 32, (56, 1500), (30, 56), ((226, 120, 40), (240, 168, 48), (204, 74, 40), (186, 150, 54))),
            _P(_K.HOUSE, 1.4, (180, 600), (44, 58), ((214, 180, 140), (190, 96, 66))), _P(_K.ROCK, 3, (80, 800), (14, 34), ((150, 138, 126),))))

CHERRY = Landscape(
    "Cherry Valley",
    Air(((104, 110, 190), (238, 178, 206), (255, 226, 214)), (244, 210, 220), 0.68, (1.03, 0.95, 0.98), (0.52, 0.56, 0.44)),
    far=(170, 146, 186), near=(140, 140, 160), verge=(178, 196, 128), ground=(126, 178, 112), heights=(150, 156, 142),
    summit=(240, 236, 244), asphalt=(92, 90, 104), kerb=((226, 84, 130), (252, 246, 250)), dust=(250, 206, 222),
    plain=(140, 172, 134), hills=900, skyline="peaks",
    plants=(_P(_K.LEAFY, 7, (52, 52), (32, 42), ((250, 170, 200), (252, 190, 214)), in_row=True),
            _P(_K.LEAFY, 20, (110, 1300), (28, 50), ((250, 170, 200), (246, 150, 188), (110, 164, 92))),
            _P(_K.HOUSE, 2, (170, 500), (42, 54), ((250, 244, 232), (200, 80, 66))), _P(_K.ROCK, 3, (80, 600), (14, 30), ((140, 140, 148),))))

GLACIER = Landscape(
    "Glacier Road",
    Air(((36, 70, 140), (130, 170, 220), (236, 226, 236)), (208, 220, 238), 0.70, (0.94, 0.98, 1.08), (0.60, 0.46, -0.40)),
    far=(150, 180, 216), near=(176, 200, 226), verge=(226, 234, 244), ground=(234, 240, 248), heights=(170, 200, 228),
    summit=(248, 250, 255), asphalt=(78, 88, 108), kerb=((40, 110, 200), (246, 250, 255)), dust=(244, 248, 255),
    plain=(206, 220, 236), hills=1300, skyline="peaks",
    plants=(_P(_K.PINE, 18, (60, 1000), (26, 44), ((176, 206, 212), (200, 220, 226), (120, 164, 164))),
            _P(_K.ROCK, 9, (70, 900), (16, 52), ((150, 200, 236), (190, 222, 244), (130, 144, 164)))))

NEON = Landscape(
    "Neon City",
    Air(((8, 10, 34), (40, 28, 88), (150, 60, 128)), (64, 36, 88), 0.52, (0.80, 0.78, 1.0), (-0.40, 0.70, 0.40), (1800.0, 8200.0), 1.0),
    far=(46, 40, 92), near=(28, 26, 62), verge=(70, 70, 92), ground=(54, 56, 78), heights=(50, 50, 76),
    summit=(60, 58, 88), asphalt=(58, 60, 78), kerb=((250, 60, 150), (70, 226, 236)), dust=(120, 120, 150),
    plain=(34, 32, 62), hills=40, skyline="city", disc=((236, 226, 250), 40, 0.86, 0.16), stars=True,
    plants=(_P(_K.LAMP, 7, (24, 24), (30, 30), ((255, 214, 150),), in_row=True),
            _P(_K.TOWER, 9, (150, 190), (58, 74), ((74, 78, 116), (92, 70, 112), (58, 86, 120)), in_row=True),
            _P(_K.TOWER, 17, (320, 1700), (64, 110), ((74, 78, 116), (92, 70, 112), (58, 86, 120), (52, 54, 88))),
            _P(_K.PALM, 4, (62, 62), (28, 34), ((60, 140, 130),), in_row=True)))

SUNSET = Landscape(
    "Sunset Beach",
    Air(((60, 40, 120), (244, 110, 110), (255, 206, 112)), (250, 160, 110), 0.58, (1.10, 0.84, 0.76), (-0.72, 0.34, -0.10), (2600.0, 9200.0), 0.3),
    far=(150, 80, 120), near=(120, 70, 100), verge=(244, 190, 132), ground=(150, 140, 84), heights=(166, 116, 90),
    summit=(190, 130, 110), asphalt=(92, 80, 98), kerb=((240, 80, 70), (255, 236, 214)), dust=(246, 194, 140),
    plain=(150, 70, 116), hills=420, has_sea=True, skyline="islands", disc=((255, 240, 160), 128, 0.10, -0.10),
    plants=(_P(_K.PALM, 11, (46, 46), (32, 42), ((60, 120, 80), (84, 130, 70)), in_row=True), _P(_K.PALM, 9, (90, 460), (26, 42), ((60, 120, 80), (92, 130, 72))),
            _P(_K.PARASOL, 8, (80, 190), (15, 19), ((250, 90, 80), (255, 200, 70), (250, 250, 246)), side=-1),
            _P(_K.HOUSE, 3, (160, 700), (44, 60), ((255, 226, 196), (250, 200, 180)), side=1), _P(_K.LIGHTHOUSE, 0.12, (150, 170), (60, 60), (_WHITE,), side=-1)))

VINEYARD = Landscape(
    "Moonlit Vineyards",
    Air(((12, 18, 56), (42, 58, 118), (140, 130, 176)), (74, 80, 128), 0.56, (0.80, 0.88, 1.10), (0.40, 0.70, 0.40), (2200.0, 8800.0), 0.8),
    far=(62, 70, 122), near=(46, 58, 92), verge=(124, 120, 100), ground=(82, 112, 84), heights=(80, 98, 100),
    summit=(96, 100, 120), asphalt=(70, 74, 94), kerb=((150, 50, 90), (230, 228, 236)), dust=(150, 146, 140),
    plain=(62, 82, 88), hills=520, disc=((250, 246, 224), 62, 0.62, 0.12), stars=True,
    plants=(*(_P(_K.HEDGE, 38, (e, e), (16, 20), ((70, 124, 70), (84, 136, 74), (100, 60, 100)), in_row=True) for e in (84, 126, 168, 210)),
            _P(_K.LAMP, 2.4, (24, 24), (28, 28), ((255, 206, 130),), in_row=True), _P(_K.PINE, 6, (250, 700), (34, 50), ((40, 84, 70),)),
            _P(_K.HOUSE, 2, (260, 700), (48, 64), ((236, 214, 184), (224, 196, 166))), _P(_K.LEAFY, 6, (260, 1500), (30, 48), ((52, 104, 74), (64, 116, 76)))))

EMBER = Landscape(
    "Ember Island",
    Air(((18, 8, 18), (92, 24, 30), (240, 96, 40)), (110, 44, 40), 0.56, (1.08, 0.82, 0.76), (0.46, 0.60, -0.40), (2000.0, 8400.0), 0.7),
    far=(70, 34, 42), near=(48, 28, 34), verge=(92, 74, 72), ground=(70, 58, 62), heights=(58, 46, 52),
    summit=(150, 60, 40), asphalt=(62, 58, 66), kerb=((255, 130, 40), (50, 40, 46)), dust=(130, 110, 106),
    plain=(196, 66, 30), hills=900, skyline="volcano",
    plants=(_P(_K.LAVA, 14, (70, 900), (30, 80), ((255, 120, 40), (255, 160, 60), (240, 84, 30))), _P(_K.BARE, 9, (60, 900), (24, 42), ((84, 66, 66), (60, 50, 54))),
            _P(_K.ROCK, 16, (70, 1100), (16, 62), ((76, 62, 66), (58, 48, 54), (96, 72, 70)))))

AURORA = Landscape(
    "Northern Lights",
    Air(((6, 12, 40), (20, 44, 92), (70, 110, 150)), (52, 80, 124), 0.58, (0.76, 0.92, 1.12), (0.30, 0.76, 0.40), (2200.0, 8800.0), 0.9),
    far=(50, 74, 120), near=(70, 98, 144), verge=(170, 188, 214), ground=(182, 200, 226), heights=(124, 154, 194),
    summit=(214, 228, 246), asphalt=(58, 68, 92), kerb=((60, 220, 170), (226, 238, 250)), dust=(210, 224, 244),
    plain=(110, 140, 180), hills=1150, skyline="aurora", stars=True,
    plants=(_P(_K.PINE, 32, (58, 1100), (28, 50), ((108, 148, 160), (150, 184, 200), (70, 116, 126))), _P(_K.ROCK, 5, (80, 800), (14, 40), ((130, 160, 196),)),
            _P(_K.HOUSE, 1.8, (150, 420), (42, 52), ((150, 84, 62), (120, 70, 58))), _P(_K.LAMP, 1.6, (24, 24), (28, 28), ((255, 206, 130),), in_row=True)))

# --- the way to the endings ---

_BRIGHT = ((236, 74, 66), (250, 190, 50), (50, 150, 214), (120, 90, 200), (60, 170, 110))

PRAIRIE = Landscape(
    "Golden Prairie",
    Air(((62, 110, 196), (240, 198, 140), (255, 232, 178)), (246, 216, 164), 0.66, (1.07, 0.98, 0.84), (-0.66, 0.46, 0.30), (3000.0, 10000.0)),
    far=(200, 150, 96), near=(184, 146, 76), verge=(214, 184, 104), ground=(222, 186, 92), heights=(196, 160, 88),
    summit=(176, 150, 100), asphalt=(104, 98, 98), kerb=((60, 110, 190), (250, 244, 226)), dust=(234, 204, 134),
    plain=(214, 178, 94), hills=170, disc=((255, 246, 200), 80, 0.36, 0.10),
    plants=(*(_P(_K.HEDGE, 38, (e, e), (17, 20), ((238, 200, 96), (246, 212, 116), (226, 184, 80)), in_row=True) for e in (84, 122, 160, 198, 236)),
            _P(_K.BALLOON, 1.3, (500, 1900), (40, 56), _BRIGHT), _P(_K.WINDMILL, 0.6, (320, 900), (50, 60), ((236, 226, 206),)),
            _P(_K.HOUSE, 1.6, (290, 800), (46, 60), ((186, 60, 50), (246, 240, 226))), _P(_K.LEAFY, 4, (290, 1500), (32, 52), ((120, 150, 70), (150, 160, 74)))))

CORAL = Landscape(
    "Coral Keys",
    Air(((16, 110, 200), (70, 206, 226), (240, 250, 226)), (190, 236, 232), 0.72, (1.05, 1.0, 0.92), (-0.36, 0.84, 0.40), (3000.0, 9800.0)),
    far=(90, 180, 186), near=(80, 176, 150), verge=(252, 232, 188), ground=(236, 218, 160), heights=(130, 186, 120),
    summit=(160, 196, 140), asphalt=(108, 110, 116), kerb=((255, 120, 110), (255, 250, 240)), dust=(250, 232, 186),
    plain=(40, 196, 206), hills=150, has_sea=True, skyline="islands",
    plants=(_P(_K.PALM, 9, (46, 46), (30, 42), ((70, 176, 96), (100, 190, 90)), in_row=True), _P(_K.PALM, 16, (90, 1100), (24, 44), ((70, 176, 96), (110, 190, 84))),
            _P(_K.PARASOL, 9, (80, 200), (15, 19), _BRIGHT, side=-1), _P(_K.LIGHTHOUSE, 0.14, (150, 170), (60, 64), (_WHITE,), side=-1),
            _P(_K.HOUSE, 4, (160, 800), (40, 56), ((255, 190, 180), (170, 226, 220), (255, 236, 170)), side=1)))

HIGHLANDS = Landscape(
    "Emerald Highlands",
    Air(((92, 112, 156), (176, 190, 204), (236, 226, 196)), (200, 208, 200), 0.68, (1.0, 0.98, 0.90), (0.54, 0.50, 0.40), (1900.0, 8000.0)),
    far=(112, 138, 130), near=(84, 126, 92), verge=(140, 170, 92), ground=(84, 150, 76), heights=(110, 144, 84),
    summit=(140, 130, 116), asphalt=(84, 86, 94), kerb=((40, 100, 80), (240, 236, 220)), dust=(160, 160, 120),
    plain=(86, 134, 84), hills=820,
    plants=(_P(_K.SHEEP, 16, (60, 420), (11, 15), ((250, 248, 240), (240, 234, 222))), _P(_K.RUIN, 1.2, (160, 700), (34, 48), ((156, 152, 144),)),
            _P(_K.ROCK, 9, (70, 1000), (12, 40), ((138, 138, 134), (118, 120, 118))), _P(_K.PINE, 7, (200, 1200), (28, 46), _PINES),
            _P(_K.HOUSE, 1.2, (170, 600), (42, 54), ((226, 222, 210), (200, 196, 186)))))

JUNGLE = Landscape(
    "Misty Jungle",
    Air(((40, 92, 96), (110, 168, 140), (220, 232, 186)), (150, 192, 164), 0.64, (0.98, 1.02, 0.88), (-0.40, 0.76, -0.40), (1200.0, 6200.0)),
    far=(80, 134, 116), near=(50, 110, 84), verge=(110, 140, 72), ground=(56, 118, 62), heights=(70, 124, 74),
    summit=(120, 130, 110), asphalt=(76, 82, 82), kerb=((230, 160, 40), (40, 60, 50)), dust=(150, 130, 90),
    plain=(50, 104, 74), hills=980, skyline="tables",
    plants=(_P(_K.PALM, 24, (52, 900), (30, 54), ((40, 130, 70), (70, 150, 60), (30, 110, 74))), _P(_K.LEAFY, 28, (64, 1300), (34, 64), ((36, 116, 62), (60, 136, 54), (30, 96, 66))),
            _P(_K.RUIN, 0.9, (120, 500), (34, 46), ((126, 134, 110),)), _P(_K.ROCK, 4, (70, 700), (14, 40), ((92, 106, 90),))))

CRYSTAL_LAKE = Landscape(
    "Crystal Lake",
    Air(((30, 36, 96), (110, 110, 190), (246, 186, 200)), (170, 170, 214), 0.64, (0.94, 0.92, 1.08), (0.60, 0.40, 0.36), (2400.0, 9000.0), 0.35),
    far=(120, 124, 190), near=(140, 156, 210), verge=(206, 214, 238), ground=(200, 212, 240), heights=(150, 170, 220),
    summit=(240, 240, 255), asphalt=(70, 74, 100), kerb=((120, 90, 220), (240, 244, 255)), dust=(230, 236, 252),
    plain=(150, 190, 226), hills=1050, skyline="peaks", disc=((255, 244, 236), 48, 0.66, -0.14), stars=True,
    plants=(_P(_K.CRYSTAL, 10, (66, 800), (18, 46), ((150, 220, 250), (190, 170, 250), (210, 240, 255))), _P(_K.PINE, 20, (60, 1000), (26, 46), ((170, 196, 220), (140, 170, 200), (200, 216, 236))),
            _P(_K.HOUSE, 1.6, (160, 480), (42, 52), ((150, 96, 80), (110, 80, 90))), _P(_K.LAMP, 1.6, (24, 24), (28, 28), ((255, 214, 150),), in_row=True)))

COSMOS = Landscape(
    "Cosmos Bay",
    Air(((10, 14, 52), (60, 56, 140), (250, 150, 130)), (120, 90, 140), 0.58, (0.96, 0.86, 1.02), (-0.70, 0.36, -0.20), (2600.0, 9400.0), 0.7),
    far=(80, 70, 130), near=(60, 60, 110), verge=(196, 176, 160), ground=(110, 124, 110), heights=(110, 110, 130),
    summit=(140, 130, 150), asphalt=(70, 72, 90), kerb=((60, 120, 240), (246, 248, 255)), dust=(200, 184, 170),
    plain=(52, 62, 130), hills=130, has_sea=True, skyline="islands", disc=((250, 246, 230), 92, 0.60, -0.10), stars=True,
    plants=(_P(_K.LAMP, 5, (24, 24), (30, 30), ((180, 220, 255),), in_row=True), _P(_K.PALM, 7, (70, 400), (28, 40), ((50, 110, 100), (64, 124, 96))),
            _P(_K.TOWER, 2.4, (230, 900), (50, 70), ((226, 230, 240), (190, 196, 214)), side=1), _P(_K.HOUSE, 3, (170, 700), (46, 60), ((236, 238, 246), (200, 206, 224)), side=1)))

CARNIVAL = Landscape(
    "Carnival Harbour",
    Air(((26, 16, 74), (120, 50, 130), (255, 150, 110)), (150, 80, 120), 0.58, (1.0, 0.86, 0.96), (-0.60, 0.44, 0.30), (2200.0, 8800.0), 0.8),
    far=(96, 56, 120), near=(70, 44, 96), verge=(214, 170, 140), ground=(120, 104, 110), heights=(116, 90, 112),
    summit=(150, 110, 130), asphalt=(74, 66, 88), kerb=((255, 200, 50), (220, 40, 90)), dust=(206, 170, 150),
    plain=(70, 50, 116), hills=120, has_sea=True, skyline="city", stars=True,
    plants=(_P(_K.LAMP, 7, (24, 24), (29, 29), ((255, 190, 120), (255, 150, 200), (150, 220, 255)), in_row=True), _P(_K.BOOTH, 9, (84, 84), (22, 27), _BRIGHT, in_row=True),
            _P(_K.BOOTH, 6, (170, 500), (24, 32), _BRIGHT, side=1), _P(_K.BALLOON, 0.9, (300, 1200), (34, 46), _BRIGHT),
            _P(_K.HOUSE, 5, (240, 900), (46, 62), ((250, 200, 150), (240, 150, 150), (170, 190, 230)), side=1), _P(_K.PALM, 4, (52, 52), (28, 36), ((60, 130, 90),), in_row=True)))

CASTLE = Landscape(
    "Starlight Castle",
    Air(((14, 14, 60), (70, 60, 140), (220, 170, 190)), (110, 104, 160), 0.60, (0.88, 0.88, 1.10), (0.46, 0.62, 0.36), (2200.0, 9000.0), 0.7),
    far=(84, 80, 150), near=(60, 70, 116), verge=(120, 130, 110), ground=(74, 116, 88), heights=(92, 110, 116),
    summit=(150, 150, 176), asphalt=(78, 78, 100), kerb=((220, 180, 70), (90, 40, 110)), dust=(150, 150, 146),
    plain=(64, 90, 100), hills=760, disc=((255, 250, 226), 100, 0.62, 0.14), stars=True, skyline="peaks",
    plants=(_P(_K.HEDGE, 38, (74, 74), (13, 15), ((60, 120, 76), (72, 132, 84)), in_row=True), _P(_K.LAMP, 5, (24, 24), (28, 28), ((255, 214, 140),), in_row=True),
            _P(_K.LEAFY, 7, (112, 112), (30, 38), ((90, 110, 160), (130, 100, 160)), in_row=True), _P(_K.PINE, 14, (180, 1200), (30, 52), ((44, 88, 84), (54, 100, 90))),
            _P(_K.RUIN, 1.0, (170, 500), (34, 46), ((170, 166, 180),)), _P(_K.HOUSE, 1.6, (200, 600), (42, 56), ((214, 206, 214), (190, 180, 200)))))

TEMPLE = Landscape(
    "Lost Temple",
    Air(((20, 40, 56), (70, 120, 100), (250, 200, 120)), (120, 130, 92), 0.60, (1.06, 0.96, 0.78), (-0.60, 0.42, 0.34), (1500.0, 7000.0), 0.5),
    far=(80, 110, 84), near=(52, 88, 64), verge=(170, 146, 90), ground=(82, 112, 60), heights=(110, 116, 74),
    summit=(150, 136, 100), asphalt=(108, 98, 82), kerb=((214, 160, 50), (70, 60, 50)), dust=(190, 160, 110),
    plain=(62, 92, 60), hills=880, disc=((255, 236, 170), 96, 0.24, 0.12), skyline="tables",
    plants=(_P(_K.RUIN, 7, (76, 76), (30, 40), ((190, 176, 136), (170, 160, 126)), in_row=True), _P(_K.PALM, 20, (110, 900), (32, 54), ((50, 120, 64), (80, 136, 56))),
            _P(_K.LEAFY, 20, (130, 1300), (34, 62), ((44, 104, 56), (70, 122, 50))), _P(_K.RUIN, 3, (180, 700), (36, 60), ((176, 164, 128),)),
            _P(_K.ROCK, 6, (70, 700), (14, 44), ((160, 150, 118),))))

CLOUDS = Landscape(
    "Cloud Summit",
    Air(((70, 100, 190), (250, 170, 170), (255, 236, 190)), (255, 220, 206), 0.72, (1.06, 0.96, 0.94), (-0.56, 0.40, 0.30), (2400.0, 9000.0)),
    far=(190, 160, 200), near=(214, 180, 206), verge=(210, 200, 170), ground=(140, 170, 130), heights=(170, 160, 168),
    summit=(255, 252, 250), asphalt=(94, 92, 110), kerb=((255, 140, 100), (255, 250, 244)), dust=(240, 226, 216),
    plain=(255, 238, 236), hills=1000, skyline="clouds", disc=((255, 250, 210), 120, 0.40, -0.10),
    plants=(_P(_K.BALLOON, 3.4, (280, 1900), (40, 64), (*_BRIGHT, (255, 150, 190))), _P(_K.PINE, 16, (60, 1000), (26, 46), ((90, 140, 116), (110, 156, 126))),
            _P(_K.ROCK, 10, (70, 900), (16, 52), ((200, 186, 196), (226, 212, 216))), _P(_K.SHEEP, 3, (70, 300), (11, 14), (_WHITE,))))
