"""Redwater: where the houses stand and what stops a bullet. How it looks is in dust/view/town.py."""
from __future__ import annotations

from dataclasses import dataclass

from .space import Box

FRONT, WALK, WALK_HIGH = 8.0, 5.8, 0.25       # the house fronts, the edge of the wooden walk, its height
ROOF = 3.25                                    # of the porch; a balcony where there is one


@dataclass(frozen=True)
class House:
    key: str
    side: int              # -1 west, 1 east
    south: float
    north: float
    high: float            # the walls
    front: float           # the false front
    color: tuple[int, int, int]
    trim: tuple[int, int, int]
    sign: str
    door: float            # z
    windows: tuple[float, ...]
    has_balcony: bool = False
    is_hollow: bool = False
    deep: float = 12.0

    @property
    def middle(self) -> float:
        return (self.south + self.north) / 2


HOUSES = (
    House("store", -1, 27, 16, 4.0, 5.6, (150, 96, 62), (226, 206, 160), "GENERAL STORE", 21.5, (24.6, 18.4)),
    House("bank", -1, 13, 2, 4.4, 6.0, (176, 160, 132), (112, 60, 44), "BANK OF REDWATER", 7.5, (10.8, 4.2)),
    House("sheriff", -1, -1, -10, 3.9, 5.2, (124, 112, 92), (236, 224, 190), "SHERIFF", -5.5, (-2.9, -8.1)),
    House("saloon", -1, -13, -27, 5.9, 7.2, (158, 62, 44), (240, 214, 140), "SALOON", -20, (-15.8, -24.2), True, True, 16.0),
    House("smith", 1, 27, 15, 4.2, 5.4, (112, 84, 66), (190, 160, 118), "BLACKSMITH", 21, (24.6, 17.4)),
    House("hotel", 1, 12, -1, 6.4, 7.6, (96, 128, 124), (238, 228, 200), "GRAND HOTEL", 5.5, (9.4, 1.6), True),
    House("undertaker", 1, -4, -12, 3.8, 5.2, (74, 70, 80), (190, 186, 178), "UNDERTAKER", -8, (-5.7, -10.3)),
    House("barber", 1, -15, -26, 4.1, 5.6, (186, 170, 146), (186, 60, 56), "BARBER & DENTIST", -20.5, (-17.6, -23.4)))
SALOON = next(h for h in HOUSES if h.key == "saloon")
FLOOR, CEILING = WALK_HIGH, 5.6
GALLERY, GALLERY_HIGH = -20.6, 3.0             # where it begins inside the saloon, and how high it is
BAR = (-20.0, -11.6), (-25.1, -24.2)           # x and z
DOOR_WIDE, DOOR_HIGH = 1.9, 2.5
CHURCH = 0.0, -58.0
CLOCK = 0.0, 10.4, -53.95


def _solids() -> list[Box]:
    boxes = []
    for h in HOUSES:
        outer, inner = h.side * (FRONT + h.deep), h.side * FRONT
        x0, x1 = min(outer, inner), max(outer, inner)
        if h.is_hollow:
            t = 0.15
            boxes += [Box((x0, 0, h.south - t), (x1, h.high, h.south)), Box((x0, 0, h.north), (x1, h.high, h.north + t)), Box((x0, 0, h.north), (x0 + t, h.high, h.south)),
                      Box((x0, h.high - 0.3, h.north), (x1, h.high, h.south))]
            a, b = h.door - DOOR_WIDE / 2, h.door + DOOR_WIDE / 2       # the front, with a hole for the door
            boxes += [Box((x1 - t, 0, b), (x1, h.front, h.south)), Box((x1 - t, 0, h.north), (x1, h.front, a)), Box((x1 - t, FLOOR + DOOR_HIGH, a), (x1, h.front, b))]
        else:
            boxes.append(Box((x0, 0, h.north), (x1, h.high, h.south)))
            boxes.append(Box((min(inner, inner + h.side * 0.2), h.high, h.north), (max(inner, inner + h.side * 0.2), h.front, h.south)))
        a, b = sorted((h.side * WALK, h.side * FRONT))
        boxes.append(Box((a, ROOF - 0.15, h.north), (b, ROOF, h.south)))
        boxes.append(Box((a, 0, h.north), (b, WALK_HIGH, h.south)))
    (bx0, bx1), (bz0, bz1) = BAR
    boxes += [Box((bx0, FLOOR, bz0), (bx1, FLOOR + 1.12, bz1)), Box((-23.85, GALLERY_HIGH - 0.2, -26.85), (GALLERY, GALLERY_HIGH, -13.15)),
              Box((CHURCH[0] - 4, 0, CHURCH[1] - 6), (CHURCH[0] + 4, 7, CHURCH[1] + 4))]
    return boxes


SOLIDS = _solids()
