"""The places of the longer road: a mine, a river, a town of ghosts. Walls are grouped by what they are made of, so that dust/view can build the same walls."""
from __future__ import annotations

from .props import Prop
from .space import Box

Group = dict[str, tuple[Box, ...]]


def _all(groups: Group) -> tuple[Box, ...]:
    return tuple(box for boxes in groups.values() for box in boxes)


def _rows(*rows: tuple) -> list[Prop]:
    return [Prop(*row) for row in rows]


# --- the mine: a gallery with niches from z 34 to 10, a cave behind it, a wide tunnel in the north ---

CAVE, CAVE_HIGH, LEDGE = 12.0, 9.0, 3.1
NICHES = (-1, 24.0, 22.0), (1, 20.5, 18.5), (-1, 17.0, 15.0)          # side, from z to z


def _gallery() -> list[Box]:
    boxes, high = [], 3.4
    for side in (-1, 1):
        at = 34.0
        for s, a, b in (*(n for n in NICHES if n[0] == side), (side, 10.0, 10.0)):
            x0, x1 = sorted((side * 2.4, side * 5.4))
            if at > a:
                boxes.append(Box((x0, 0, a), (x1, high, at), "dust"))
            if a > b:                 # the end of a niche
                x0, x1 = sorted((side * 4.6, side * 5.4))
                boxes.append(Box((x0, 0, b), (x1, high, a), "dust"))
            at = b
    return [*boxes, Box((-5.4, 3.1, 10), (5.4, 3.6, 34.4), "dust"), Box((-2.6, 0, 34), (2.6, high, 34.5), "dust")]


MINE_WALLS: Group = {
    "rock": (*_gallery(),
             Box((-CAVE - 1, 0, -30), (-CAVE, CAVE_HIGH, 10.4), "dust"), Box((CAVE, 0, -30), (CAVE + 1, CAVE_HIGH, 10.4), "dust"), Box((-CAVE - 1, CAVE_HIGH, -31), (CAVE + 1, CAVE_HIGH + 1, 10.4), "dust"),
             Box((-CAVE, 0, 10), (-5.4, CAVE_HIGH, 10.4), "dust"), Box((5.4, 0, 10), (CAVE, CAVE_HIGH, 10.4), "dust"), Box((-5.4, 3.6, 10), (5.4, CAVE_HIGH, 10.4), "dust"),
             Box((-CAVE, 0, -31), (-3.0, CAVE_HIGH, -30), "dust"), Box((3.0, 0, -31), (CAVE, CAVE_HIGH, -30), "dust"), Box((-3.0, 4.8, -31), (3.0, CAVE_HIGH, -30), "dust"),
             Box((-3.6, 0, -46), (-3.0, 4.8, -31), "dust"), Box((3.0, 0, -46), (3.6, 4.8, -31), "dust"), Box((-3.6, 0, -47), (3.6, 4.8, -46), "dust"), Box((-3.6, 4.8, -47), (3.6, 5.2, -31), "dust")),
    "pillar": (Box((-5.8, 0, -15.0), (-4.6, CAVE_HIGH, -13.8), "dust"), Box((5.2, 0, -10.6), (6.4, CAVE_HIGH, -9.4), "dust")),
    "ledge": (Box((-CAVE, LEDGE - 0.3, -18), (-8.4, LEDGE, -3)), Box((8.4, LEDGE - 0.3, -22), (CAVE, LEDGE, -8)))}
MINE_SOLIDS = _all(MINE_WALLS)


def mine() -> list[Prop]:
    return _rows(("lantern", 0.0, 2.5, 27.4), ("lantern", 0.0, 2.5, 13.0), ("crate", -1.8, 0, 19.0), ("barrel", 1.8, 0, 16.4), ("bottle", 1.8, 0.98, 16.4), ("tnt", 1.9, 0, 23.4), ("gold", -1.8, 0.85, 19.0), ("horseshoe", 0.9, 2.3, 21.6),
                 ("crate", -2.9, 0, -5.4), ("crate", -3.8, 0, -5.8), ("barrel", 3.2, 0, -6.6), ("barrel", 2.5, 0, -6.9), ("crate", 0.6, 0, -13.6), ("tnt", -7.6, 0, -11.0), ("tnt", 7.4, 0, -13.6), ("gold", -3.8, 0.85, -5.8), ("gold", 9.6, LEDGE, -10.2),
                 ("lantern", -8.8, 4.8, -6.0), ("lantern", 8.8, 4.8, -17.0), ("lantern", -2.2, 3.6, -29.8), ("lantern", 2.2, 3.6, -29.8), ("horseshoe", -10.6, 3.5, -16.0))


# --- the runaway cart: the tunnel runs, the cart stands ---

SHAFT, SHAFT_HIGH, TRACKS = 5.4, 4.6, (-3.0, 0.0, 3.0)
SHAFT_SOLIDS = (Box((-SHAFT - 1, 0, -90), (-SHAFT, SHAFT_HIGH, 20), "dust"), Box((SHAFT, 0, -90), (SHAFT + 1, SHAFT_HIGH, 20), "dust"), Box((-SHAFT, SHAFT_HIGH, -90), (SHAFT, SHAFT_HIGH + 1, 20), "dust"),
                Box((-0.75, 0.35, -0.95), (0.75, 1.10, -0.85), "iron"))

# --- the river: the boat stands, the water runs ---

DECK, UPPER, BOAT = 1.0, 4.2, 4.5
RIVER_WALLS: Group = {
    "hull": (Box((-BOAT, -0.3, -46), (BOAT, DECK, -10)),),
    "wall": (*(Box((min(s * 3.1, s * 3.3), y0, z0), (max(s * 3.1, s * 3.3), y1, z1)) for s in (-1, 1) for z0, z1 in ((-25.4, -14.0), (-40.0, -27.0)) for y0, y1 in ((DECK, 2.0), (3.3, 4.0))),
             *(Box((min(s * 0.65, s * 3.3), DECK, z), (max(s * 0.65, s * 3.3), 4.0, z + 0.2)) for s in (-1, 1) for z in (-14.2, -40.2)),
             Box((-0.65, 3.4, -14.2), (0.65, 4.0, -14.0)), Box((-0.65, 3.4, -40.2), (0.65, 4.0, -40.0))),
    "deck": (Box((-BOAT, 4.0, -43), (BOAT, UPPER, -12)),),
    "cabin": (Box((-1.7, UPPER, -39), (1.7, 6.9, -36)),),
    "chimney": (Box((-3.4, UPPER, -31.4), (-2.6, 11, -30.6), "iron"), Box((2.6, UPPER, -31.4), (3.4, 11, -30.6), "iron")),
    "wheel": (Box((-3.3, 0, -9.6), (3.3, 3.7, -5.4)),)}
RIVER_SOLIDS = (*_all(RIVER_WALLS), Box((1.2, -0.1, 8.6), (5.2, 0.32, 13.4)))


def river() -> list[Prop]:
    d, u = DECK, UPPER
    return _rows(("table", 0.0, d, -21.4), ("lantern", 0.0, 3.35, -20.0), ("lantern", 0.0, 3.35, -30.0), ("bottle", 0.3, d + 0.86, -21.3), ("gold", -2.7, d, -18.6), ("crate", -2.4, d, -29.0), ("barrel", 2.4, d, -31.0), ("flipped", -1.4, d, -34.0),
                 ("bottle", -2.4, d + 0.85, -29.0), ("melon", 2.4, d + 0.98, -31.0), ("horseshoe", 0.0, 3.0, -39.6),
                 ("crate", -2.9, u, -21.0), ("barrel", 3.0, u, -19.0), ("barrel", 2.3, u, -19.4), ("crate", 3.0, u, -26.6), ("tnt", -3.2, u, -26.2), ("tnt", 3.4, u, -23.0), ("cannon", 0.0, u, -31.6),
                 ("crate", -3.0, u, -13.2), ("barrel", 2.9, u, -13.3), ("tnt", 0.2, u, -13.4), ("lantern", -4.2, 3.2, -11.0), ("lantern", 4.2, 3.2, -11.0), ("gold", -2.9, u + 0.85, -21.0), ("lantern", -1.4, 6.2, -35.8), ("lantern", 1.4, 6.2, -35.8))


# --- Hollow Creek: a street, a graveyard in the west, a theatre in the north ---

THEATRE, STAGE = 9.0, 1.0
FRAMES = tuple((x, STAGE, -25.6 - abs(x) * 0.12) for x in (-5.6, -2.8, 0.0, 2.8, 5.6))
GHOST_WALLS: Group = {
    "ruin": (Box((-14, 0, 26), (-7, 4.2, 35)), Box((-14, 0, 12.6), (-7, 3.7, 21.6)), Box((-14, 0, -2), (-7, 4.4, 9)), Box((7, 0, 27), (14, 3.8, 36)), Box((7, 0, 13), (14, 4.5, 23)), Box((7, 0, -2), (14, 3.9, 9.4))),
    "theatre": (Box((-THEATRE, 0, -8.3), (-1.3, 7.6, -8)), Box((1.3, 0, -8.3), (THEATRE, 7.6, -8)), Box((-1.3, 2.9, -8.3), (1.3, 7.6, -8)), Box((-THEATRE - 0.3, 0, -32), (-THEATRE, 7.6, -8)), Box((THEATRE, 0, -32), (THEATRE + 0.3, 7.6, -8)),
                Box((-THEATRE, 0, -32.3), (THEATRE, 7.6, -32)), Box((-THEATRE, 7.3, -32), (THEATRE, 7.6, -8))),
    "stage": (Box((-THEATRE, 0, -32), (THEATRE, STAGE, -22)),),
    "crypt": (Box((-45, 0, 11), (-41, 3.4, 18), "iron"),)}
GHOST_SOLIDS = _all(GHOST_WALLS)
GRAVES = ((-27.0, 12.0), (-28.5, 16.6), (-27.4, 20.6), (-31.5, 10.4), (-32.6, 14.4), (-32.0, 18.6), (-35.6, 12.2), (-36.4, 16.6), (-35.4, 20.6), (-30.4, 23.4), (-31.2, 7.0), (-38.8, 9.4))


def ghost() -> list[Prop]:
    return _rows(("barrel", -4.4, 0, 21.0), ("crate", 4.2, 0, 19.6), ("crate", 5.0, 0, 20.2), ("wagon", -2.6, 0, 9.6, 90), ("hay", 3.4, 0, 13.0), ("tnt", 2.2, 0, 10.6), ("trough", 4.8, 0, 25.4, 90), ("lantern", -6.6, 2.4, 19.0), ("bottle", 4.2, 0.85, 19.6),
                 *(("grave", x, 0, z, 90) for x, z in GRAVES), ("lantern", -40.8, 2.4, 14.5), ("tnt", -34.0, 0, 21.8), ("horseshoe", -40.8, 2.7, 12.2),
                 *(("mirror", x, y, z - 0.7) for x, y, z in FRAMES), ("lantern", -7.6, 3.6, -21.6), ("lantern", 7.6, 3.6, -21.6), ("chandelier", 0.0, 5.2, -17.5), ("horseshoe", 8.4, 2.6, -21.0))


# --- the siege: Redwater, with other things in the street ---

def siege() -> list[Prop]:
    return _rows(("wagon", -3.2, 0, 11.4, 90), ("wagon", 3.4, 0, 12.4, 90), ("crate", 0.2, 0, 9.6), ("hay", -5.0, 0, 8.0), ("tnt", -1.6, 0, 26.6), ("tnt", 2.6, 0, 31.5), ("barrel", 4.8, 0, 24.0), ("barrel", -4.8, 0, 17.4), ("lantern", -5.85, 2.6, 16.6), ("lantern", 5.85, 2.6, 15.6), ("melon", 0.2, 0.85, 9.6),
                 ("barrel", -4.4, 0, -11.0), ("crate", 4.2, 0, -13.4), ("wagon", 1.8, 0, -4.0), ("tnt", 3.6, 0, -4.4), ("hay", -4.4, 0, 0.6), ("crate", 3.0, 0, 5.0), ("barrel", -2.2, 0, -19.4), ("tnt", -5.0, 0, -8.6), ("bell", 0.0, 13.6, -56.0), ("horseshoe", 5.6, 2.9, -13.0),
                 ("hay", -4.2, 0, 31.8), ("hay", 4.2, 0, 31.8), ("crate", -5.3, 0, 31.6), ("crate", 5.4, 0, 31.6), ("horseshoe", -6.4, 1.2, 34.5), ("tnt", -7.0, 0, 44.0), ("tnt", 6.4, 0, 47.0), ("tnt", 0.4, 0, 53.0))
