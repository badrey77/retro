"""Where a chapter takes place: what stops a bullet there, what stands around, and whether the ground runs away below.
How it looks is in dust/view: town.py, train.py, prison.py."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from pygame import Vector3

from . import far_places as far
from . import town
from .props import Prop, furnish
from .space import Box


@dataclass(frozen=True)
class Place:
    key: str
    solids: tuple[Box, ...]
    furnish: Callable[[], list[Prop]]
    speed: float = 0.0          # metres a second at which the ground runs to the south (+z)
    rumble: float = 0.0         # how much the camera is shaken
    sound: str = ""
    ground: str = "dust"

    @property
    def flow(self) -> Vector3:
        return Vector3(0, 0, self.speed)


# --- the train: it runs to the north, everything on it stands still ---

CAR_WIDE, CAR_FLOOR, CAR_ROOF = 1.5, 1.1, 3.9
CARS = {"caboose": (42.0, 30.0), "coach": (28.0, 14.0), "flat": (12.0, 0.0), "gold": (-2.0, -14.0), "tender": (-16.0, -22.0), "engine": (-23.0, -35.0)}     # from z to z
TENDER = 2.7
BENCHES = tuple((x, z) for z in (24.4, 22.0, 19.6, 17.2) for x in (-1.0, 1.0))


def _train_solids() -> tuple[Box, ...]:
    w, f, r, t = CAR_WIDE, CAR_FLOOR, CAR_ROOF, 0.1
    boxes = [Box((-w, 0.5, end), (w, f, start)) for start, end in CARS.values()]
    for key in ("caboose", "gold"):
        start, end = CARS[key]
        boxes.append(Box((-w, f, end), (w, r, start)))
    start, end = CARS["coach"]
    boxes += [Box((-w, f, end), (-w + t, f + 1.0, start)), Box((w - t, f, end), (w, f + 1.0, start)), Box((-w - 0.1, r - 0.15, end), (w + 0.1, r, start))]
    for z in (start - t, end):
        boxes += [Box((-w, f, z), (-0.5, r, z + t)), Box((0.5, f, z), (w, r, z + t)), Box((-0.5, f + 2.2, z), (0.5, r, z + t))]
    boxes += [Box((x - 0.42, f, z - 0.08), (x + 0.42, f + 1.05, z + 0.08)) for x, z in BENCHES]
    boxes += [Box((-w, f, -22.0), (w, TENDER, -16.0)), Box((-1.5, f, -25.6), (1.5, 4.2, -23.0), "iron"), Box((-1.0, f, -35), (1.0, 3.2, -25.6), "iron")]
    return tuple(boxes)


def _load() -> list[Prop]:
    f = CAR_FLOOR
    return [Prop(*row) for row in (
        ("crate", -0.9, f, 9.4), ("crate", -0.9, f + 0.85, 9.4), ("crate", 0.95, f, 6.4), ("barrel", -0.95, f, 4.0), ("barrel", -0.25, f, 3.8), ("tnt", 0.3, f, 5.4), ("crate", 0.9, f, 1.6), ("tnt", -0.9, f, 1.3),
        ("gold", 0.95, f + 0.85, 6.4), ("gold", 0.9, f + 0.85, 1.6), ("melon", -0.95, f + 0.98, 4.0), ("horseshoe", 0.0, 3.35, 14.2),
        ("lantern", 0.0, 3.25, 21.0), ("lantern", 0.0, 3.25, 17.4), ("bottle", -1.0, f + 1.05, 19.6), ("bottle", 1.0, f + 1.05, 24.4),
        ("gatling", 0.0, TENDER, -17.0), ("tnt", -1.0, TENDER, -20.6), ("gold", 1.05, TENDER, -17.6), ("lantern", 0.9, 3.9, 29.2), ("lantern", -0.9, 3.9, 12.6))]


TRAIN = Place("train", _train_solids(), _load, 17.0, 1.0, "train")

# --- the prison ---

CELL_WALLS = 30.0, 26.4, 22.8, 19.2, 15.6, 12.0
BLOCK_END, YARD, WALL_HIGH, NORTH = 8.0, 17.0, 5.0, -32.0
GATE_WIDE, WALKWAY = 2.3, 3.4
TOWERS = (-11.5, -27.5), (11.5, -27.5)
TOWER = 5.2


def _prison_solids() -> tuple[Box, ...]:
    s = "iron"
    boxes = [Box((-5.3, 0, 8), (-5.1, 4, 30), s), Box((5.1, 0, 8), (5.3, 4, 30), s), Box((-5.3, 3.3, 8), (5.3, 4, 30.2), s), Box((-5.3, 0, 30), (5.3, 4, 30.2), s),
             Box((-5.3, 0, 7.8), (-0.9, 4.8, 8), s), Box((0.9, 0, 7.8), (5.3, 4.8, 8), s), Box((-0.9, 2.5, 7.8), (0.9, 4.8, 8), s)]
    boxes += [Box((x0, 0, z - 0.1), (x1, 3.3, z + 0.1), s) for z in CELL_WALLS[1:] for x0, x1 in ((-5.1, -2.0), (2.0, 5.1))]
    boxes += [Box((-YARD - 0.6, 0, NORTH), (-YARD, WALL_HIGH, 8), s), Box((YARD, 0, NORTH), (YARD + 0.6, WALL_HIGH, 8), s),
              Box((-YARD, 0, NORTH - 0.6), (-GATE_WIDE, WALL_HIGH, NORTH), s), Box((GATE_WIDE, 0, NORTH - 0.6), (YARD, WALL_HIGH, NORTH), s), Box((-GATE_WIDE, 4.4, NORTH - 0.6), (GATE_WIDE, WALL_HIGH, NORTH), s),
              Box((-9, WALKWAY - 0.2, NORTH), (-GATE_WIDE, WALKWAY, NORTH + 1.4)), Box((GATE_WIDE, WALKWAY - 0.2, NORTH), (9, WALKWAY, NORTH + 1.4))]
    boxes += [Box((x - 1.4, TOWER - 0.2, z - 1.4), (x + 1.4, TOWER, z + 1.4)) for x, z in TOWERS]
    boxes += [Box((x - 1.4, TOWER, z + 1.3), (x + 1.4, TOWER + 0.8, z + 1.4)) for x, z in TOWERS]
    return tuple(boxes)


def _jail() -> list[Prop]:
    return [Prop(*row) for row in (
        ("lantern", -1.7, 2.7, 24.6), ("lantern", 1.7, 2.7, 21.0), ("lantern", -1.7, 2.7, 17.4), ("barrel", 1.5, 0, 14.0), ("crate", -1.4, 0, 10.6), ("bottle", 1.5, 0.98, 14.0), ("horseshoe", 3.6, 1.8, 12.3),
        ("crate", -7.2, 0, -0.6), ("crate", -6.2, 0, -1.0), ("barrel", 2.4, 0, -6.5), ("barrel", 3.2, 0, -6.8), ("wagon", 6.6, 0, -13.5, 90), ("tnt", 5.0, 0, -9.4), ("crate", -3.6, 0, -14.5), ("melon", -3.6, 0.85, -14.5),
        ("trough", -9.5, 0, -11.0), ("lamp", -11.5, 6.9, -26.6), ("lamp", 11.5, 6.9, -26.6), ("crate", 5.6, 0, -24.0), ("barrel", -5.4, 0, -24.4), ("gate", 0, 0, NORTH - 0.3), ("tnt", -1.3, 0, -30.6), ("tnt", -9.4, 0, -22.0),
        ("barrel", 0.6, 0, -20.6), ("barrel", 1.4, 0, -20.4), ("lantern", -2.6, 3.0, -31.8), ("lantern", 2.6, 3.0, -31.8))]


PRISON = Place("prison", _prison_solids(), _jail, sound="night")

# --- on the back of a wagon, looking at those who come after it ---

DESERT = Place("desert", (Box((-1.3, 0.7, -2.4), (1.3, 0.95, 1.4)), Box((-1.3, 0.95, 1.3), (1.3, 1.35, 1.4))),
               lambda: [Prop("crate", -0.95, 0.95, 0.75), Prop("barrel", 1.0, 0.95, 0.8)], 13.0, 1.5, "hooves")
TOWN = Place("town", tuple(town.SOLIDS), furnish)
MINE = Place("mine", far.MINE_SOLIDS, far.mine, sound="cave")
SHAFT = Place("shaft", far.SHAFT_SOLIDS, list, 15.0, 1.3, "cart")
RIVER = Place("river", far.RIVER_SOLIDS, far.river, 5.0, 0.0, "water")
GHOST = Place("ghost", far.GHOST_SOLIDS, far.ghost, sound="wind")
SIEGE = Place("siege", TOWN.solids, far.siege, sound="night")
PLACES = {place.key: place for place in (TOWN, TRAIN, PRISON, DESERT, MINE, SHAFT, RIVER, GHOST, SIEGE)}
