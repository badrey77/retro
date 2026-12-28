"""Models of everything strange. Some come in two poses, which take turns when they move."""
from __future__ import annotations

import math
from collections.abc import Callable

from ..drive.vehicles import Vehicle
from .cars import AXLES, Axles, CarBuilder, vehicle_shape
from .mesh import MeshBuilder

SKIN, BLACK, WHITE = (232, 178, 142), (26, 28, 36), (246, 246, 242)
WOOD, STEEL = (150, 104, 68), (150, 156, 172)


def _person(m: MeshBuilder, pose: int, top, legs, hat=None, arms: str = "down", face=SKIN) -> None:
    for side in (-1, 1):
        m.box((-1.6, 0, side * 2 - 1.5), (1.6, 8.5, side * 2 + 1.5), legs)
        if arms == "up":
            hand = (1, 27, side * 6.5)
        elif arms == "wave" and side > 0:
            hand = (2, 26, 5 + 6 * pose)
        else:
            hand = (1.5, 9, side * 6.6)
        m.cone((0, 17, side * 4), hand, 1.5, 1.2, top, sides=5)
        m.blob(hand, 1.5, face, detail=0)
    m.box((-2.6, 8, -4), (2.6, 18.6, 4), top, narrower=0.4)
    m.blob((0, 22.4, 0), 3.5, face)
    for side in (-1, 1):
        m.blob((3.2, 22.9, side * 1.3), 0.55, BLACK, detail=0)
    if hat:
        m.cone((0, 24, 0), (0, 27, 0), 3.7, 3.0, hat, sides=9)
        m.cone((0, 23.9, 0), (0, 24.6, 0), 5.4, 5.2, hat, sides=9)


def alien(m: MeshBuilder, pose: int) -> None:
    green, dark = (122, 224, 120), (84, 172, 96)
    for side in (-1, 1):
        m.cone((0, 0, side * 2.4), (0, 8, side * 1.6), 1.5, 1.2, dark, sides=5)
        m.cone((0, 13.5, side * 2.6), (1, 25 if pose else 15, side * (7.5 if pose else 10)), 1.1, 0.9, green, sides=5)
        m.blob((1, 25.5 if pose else 15, side * (7.6 if pose else 10.4)), 1.7, green, detail=0)
        m.blob((4.6, 21.6, side * 2.7), 2.2, (20, 24, 40), 0, 0.2, squash=1.35)
        m.blob((6.2, 22.8, side * 2.3), 0.6, WHITE, 0, 1, detail=0)
        m.cone((0, 25, side * 2), (0, 32, side * 4.4), 0.5, 0.4, dark, sides=4)
        m.blob((0, 32.6, side * 4.6), 1.3, (255, 240, 130), 0, 1, detail=0)
    m.blob((0, 11, 0), 3.8, green, squash=1.3)
    m.blob((0, 21, 0), 6.2, green, squash=0.92)
    m.box((5.0, 17.4, -1.4), (5.9, 18.2, 1.4), (44, 90, 60))


def ufo(m: MeshBuilder, pose: int) -> None:
    grey, dark = (190, 198, 216), (120, 128, 154)
    for low, high, a, b, color in ((0, 12, 34, 92, dark), (12, 20, 92, 90, grey), (20, 34, 90, 40, grey), (-6, 0, 20, 34, (150, 255, 190))):
        m.cone((0, low, 0), (0, high, 0), a, b, color, sides=20)
    m.blob((0, 36, 0), 34, (120, 220, 246), 0, 0.45, squash=0.85)
    for i in range(12):
        a = i * math.tau / 12
        m.blob((91 * math.cos(a), 16, 91 * math.sin(a)), 5, ((255, 90, 160), (255, 226, 110), (110, 240, 255))[i % 3], 0, 1, detail=0)
    for i in range(3):
        a = i * math.tau / 3 + 0.4
        m.cone((44 * math.cos(a), 5, 44 * math.sin(a)), (66 * math.cos(a), -26, 66 * math.sin(a)), 3, 2.4, dark, sides=5)
        m.cone((66 * math.cos(a), -28, 66 * math.sin(a)), (66 * math.cos(a), -25, 66 * math.sin(a)), 8, 6, dark, sides=8)


def sheep(m: MeshBuilder, pose: int) -> None:
    for x, z in ((-5, -3), (-5, 3), (5, -3), (5, 3)):
        m.cone((x, 0, z), (x, 6, z), 1.1, 1.1, (60, 54, 56), sides=5)
    m.blob((0, 9, 0), 7.5, (250, 248, 240), squash=0.8)
    m.blob((8.4, 11.5, 0), 3.2, (60, 54, 56)), m.blob((6.6, 13.6, 0), 2.6, (250, 248, 240), detail=0)


def cone(m: MeshBuilder, pose: int) -> None:
    m.box((-3.6, 0, -3.6), (3.6, 0.8, 3.6), (236, 96, 40))
    for low, high, a, b, color in ((0.8, 4, 2.8, 2.0, (250, 110, 40)), (4, 6.4, 2.0, 1.4, WHITE), (6.4, 9.5, 1.4, 0.6, (250, 110, 40))):
        m.cone((0, low, 0), (0, high, 0), a, b, color, sides=8)


def arrows(m: MeshBuilder, pose: int) -> None:
    """The board itself; what is written on it comes with the actor."""
    m.box((-2, 8, -26), (2, 40, 26), (40, 42, 50))
    for z in (-20, 20):
        m.cone((0, -6, z), (0, 10, z), 1.8, 1.8, STEEL, sides=5)
    for z in (-25, 0, 25):
        m.blob((-1, 43, z), 3, (255, 176, 40), 0, 1.0 if (z == 0) == bool(pose) else 0.1, detail=0)


def barrel(m: MeshBuilder, pose: int) -> None:
    """It lies across, ready to roll."""
    m.cone((0, 6, -8.5), (0, 6, 8.5), 6, 6, (255, 255, 255), 1, sides=12)
    for z in (-8.7, -3, 3, 8.2):
        m.cone((0, 6, z), (0, 6, z + 0.7), 6.5, 6.5, (190, 190, 190), 1, sides=12)
    for side in (-1, 1):
        for i in range(3):
            a, z = i * math.tau / 3, 9.4 * side
            m.face([(0, 6, z), (5 * math.cos(a), 6 + 5 * math.sin(a), z), (5 * math.cos(a + 1), 6 + 5 * math.sin(a + 1), z)], BLACK, inside=(0, 6, 0))


def slime(m: MeshBuilder, pose: int) -> None:
    for x, z, r, color in ((0, 0, 17, (74, 190, 40)), (12, 9, 10, (74, 190, 40)), (-13, 6, 9, (74, 190, 40)), (3, -13, 10, (74, 190, 40)), (-1, 1, 12, (140, 240, 70)), (10, 8, 6, (140, 240, 70))):
        m.disc(color, 0, 0.55, 11, (x, 0.9 if r > 11 and color[0] < 100 else 1.0 if color[0] < 100 else 1.3, z), r)
    for x, z, r in ((-4, 4, 2.6), (5, -3, 3.4), (11, 10, 2), (-13, 7, 2.2)):
        m.blob((x, 1.4, z), r, (190, 255, 120), 0, 0.7, detail=0, squash=0.6)


def officer(m: MeshBuilder, pose: int) -> None:
    _person(m, pose, (40, 62, 120), (30, 36, 60), (24, 32, 66), "wave" if pose else "down")


def gangster(m: MeshBuilder, pose: int) -> None:
    _person(m, pose, (58, 58, 66), (44, 44, 52), (34, 34, 40), "up")


def cleaner(m: MeshBuilder, pose: int) -> None:
    yellow = (255, 214, 50)
    _person(m, pose, yellow, yellow, None, "wave", yellow)
    m.box((2.6, 20.6, -2.6), (3.9, 24.6, 2.6), (60, 80, 96))
    m.cone((-3, 9, -2.2), (-3, 18, -2.2), 2, 2, STEEL, sides=6), m.cone((-3, 9, 2.2), (-3, 18, 2.2), 2, 2, STEEL, sides=6)


def ranger(m: MeshBuilder, pose: int) -> None:
    _person(m, pose, (190, 160, 100), (110, 92, 64), (150, 112, 66), "wave")


def _parked(m: MeshBuilder, vehicle: Vehicle) -> None:
    m.data.extend(vehicle_shape(vehicle).data)
    axles = AXLES.get(vehicle, Axles())
    r = CarBuilder.WHEEL_RADIUS * axles.size
    for x, z in axles.places:
        for side in (-1, 1):
            m.cone((x, r, side * z - 2), (x, r, side * z + 2), r, r, (22, 22, 26), sides=12)
            m.cone((x, r, side * (z + 2)), (x, r, side * (z + 2.2)), r * 0.6, r * 0.6, STEEL, sides=8)


def police_car(m: MeshBuilder, pose: int) -> None:
    _parked(m, Vehicle.POLICE)


def gang_car(m: MeshBuilder, pose: int) -> None:
    _parked(m, Vehicle.GANGSTER)


def _on_its_side(m: MeshBuilder, part: MeshBuilder, height: float) -> None:
    """Turned by a quarter round the long axis."""
    data = part.data
    for i in range(0, len(data), MeshBuilder.FLOATS):
        x, y, z, nx, ny, nz, *look = data[i:i + MeshBuilder.FLOATS]
        m.data.extend((x, height - z, y - 20, nx, -nz, ny, *look))


def lorry_wreck(m: MeshBuilder, pose: int) -> None:
    lorry = MeshBuilder()
    _parked(lorry, Vehicle.HAULER)
    _on_its_side(m, lorry, 14)


def cage(m: MeshBuilder, pose: int) -> None:
    """The transport of the Dino Park, with a hole in its side."""
    lorry = MeshBuilder()
    _parked(lorry, Vehicle.TRUCK)
    _on_its_side(m, lorry, 14)
    for i in range(9):
        a = i * 0.7
        m.cone((-70 + i * 7, 0, 30), (-76 + i * 9, 16 + 12 * math.sin(a * 3), 42 + 8 * math.cos(a)), 1.8, 1.4, STEEL, sides=5)
    for x in (-66, -30, 6):
        m.box((x, 0, 44), (x + 26, 1.6, 58), WOOD)


def lizard_print(m: MeshBuilder, pose: int) -> None:
    dark = (44, 40, 44)
    m.disc(dark, 0, 0, 9, (-3, 1.0, 0), 8)
    for z, x in ((-7, 9), (0, 14), (7, 9)):
        m.face([(-1, 1.0, z * 0.6 - 2.6), (x + 5, 1.0, z * 1.4), (-1, 1.0, z * 0.6 + 2.6)], dark)


def egg(m: MeshBuilder, pose: int) -> None:
    for i in range(9):
        a = i * math.tau / 9
        m.cone((20 * math.cos(a), 1, 20 * math.sin(a)), (17 * math.cos(a + 0.9), 7, 17 * math.sin(a + 0.9)), 3.4, 3, (190, 150, 84), sides=5)
    m.blob((0, 19, 0), 15, (250, 240, 218), squash=1.32)
    for x, y, z in ((-12, 24, 5), (-13, 14, -4), (-9, 31, -5), (12, 20, 6), (2, 26, 13), (-3, 14, -13.4)):
        m.blob((x, y, z), 3.6, (120, 190, 110), detail=0)


def mushroom(m: MeshBuilder, pose: int) -> None:
    m.cone((0, -4, 0), (2, 40, 0), 9, 6, (236, 226, 206), sides=8)
    m.cone((2, 30, 0), (2, 34, 0), 12, 10, (214, 202, 180), sides=10)
    m.blob((2, 40, 0), 27, (190, 70, 200), 0, 0.35, squash=0.62)
    for i in range(8):
        a = i * 2.4
        m.blob((2 + 20 * math.cos(a), 49 - i % 3 * 2, 20 * math.sin(a)), 4, (180, 255, 130), 0, 1, detail=0, squash=0.6)


def chicken(m: MeshBuilder, pose: int) -> None:
    white, orange, red = (252, 250, 240), (255, 160, 50), (226, 50, 50)
    step = 9 if pose else -9
    for side in (-1, 1):
        foot = side * step
        m.cone((foot, 1, side * 8), (0, 26, side * 7), 1.9, 2.6, orange, sides=5)
        for z in (-5, 0, 5):
            m.cone((foot - 2, 1.4, side * 8), (foot + 10, 1.0, side * 8 + z), 1.4, 0.6, orange, sides=4)
        m.blob((-3, 38, side * 16), 12, (236, 232, 216), squash=0.72)
    m.blob((0, 38, 0), 20, white, squash=0.9)
    m.cone((8, 44, 0), (17, 66, 0), 12, 7, white, sides=9)
    m.blob((18, 69, 0), 9, white)
    m.cone((25, 68, 0), (36, 66, 0), 3.6, 0.3, orange, sides=6)
    m.blob((25, 61, 0), 3.4, red, squash=1.4)
    for x, y in ((12, 78), (17, 80), (22, 78)):
        m.blob((x, y, 0), 4, red, detail=0)
    for side in (-1, 1):
        m.blob((23, 71, side * 6.4), 2.3, BLACK, detail=0), m.blob((24, 72, side * 7.6), 0.9, WHITE, 0, 1, detail=0)
        m.cone((-12, 44, side * 4), (-32, 62, side * 9), 7, 2, white, sides=6)
    m.cone((-12, 44, 0), (-34, 66, 0), 8, 2, white, sides=6)


def raptor(m: MeshBuilder, pose: int) -> None:
    """In the colour of the actor."""
    body, pale = (255, 255, 255), (230, 230, 220)
    m.prism([(-10, 12, -4), (9, 13, -4.5), (9, 13, 4.5), (-10, 12, 4)], [(-10, 20, -2.6), (9, 22, -3), (9, 22, 3), (-10, 20, 2.6)], body, 1)
    m.cone((-9, 16.5, 0), (-34, 20 + 3 * pose, 0), 4.4, 0.4, body, 1, sides=6)
    m.cone((7, 18, 0), (15, 28, 0), 4.2, 2.9, body, 1, sides=6)
    m.prism([(12, 26, -2.9), (27, 26.4, -1.7), (27, 26.4, 1.7), (12, 26, 2.9)], [(12, 32, -2.5), (26, 29.4, -1.3), (26, 29.4, 1.3), (12, 32, 2.5)], body, 1)
    m.prism([(14, 24.2 - pose, -2.1), (25, 23.6 - pose, -1.3), (25, 23.6 - pose, 1.3), (14, 24.2 - pose, 2.1)], [(14, 25.8, -2.1), (25, 25.0 - pose * 0.4, -1.3), (25, 25.0 - pose * 0.4, 1.3), (14, 25.8, 2.1)], pale, 0.7)
    for side in (-1, 1):
        step = side * (8 if pose else -8)
        knee, ankle = (5 + step * 0.5, 9, side * 4.6), (-3 + step, 4.5, side * 4.8)
        m.cone((-2, 16, side * 3.6), knee, 3.2, 2.0, body, 1, sides=5)
        m.cone(knee, ankle, 1.7, 1.2, body, 1, sides=5)
        m.cone(ankle, (2 + step, 0.6, side * 4.8), 1.2, 1.4, pale, 0.7, sides=5)
        m.cone((8, 16, side * 3.6), (13, 12.5, side * 4.4), 1.1, 0.6, body, 1, sides=4)
        m.blob((18.5, 30.4, side * 2.4), 1.0, (255, 230, 60), 0, 0.8, detail=0)
        for i in range(5):
            m.cone((16 + i * 2.2, 26.4, side * 1.8), (16 + i * 2.2, 25, side * 1.8), 0.5, 0.1, WHITE, sides=3)
    for i in range(6):
        x = 6 - i * 5
        m.cone((x, 20.5 - max(0, i - 3) * 0.6, 0), (x - 2.4, 25 - i * 0.5, 0), 1.3, 0.1, (60, 60, 60), 0.5, sides=4)


GIANT, BELLY = (104, 142, 128), (190, 200, 176)


def giant(m: MeshBuilder, pose: int) -> None:
    """A long-necked one that stands with two legs on either side of the road."""
    for x in (-112, 112):
        for side in (-1, 1):
            m.cone((x, -14, side * 172), (x * 0.92, 130, side * 160), 27, 33, GIANT, sides=9)
            m.cone((x * 0.92, 130, side * 160), (x * 0.8, 226, side * 74), 34, 56, GIANT, sides=9)
            for i in range(3):
                m.blob((x - 26, 4, side * 172 - 14 + i * 14), 6.5, (232, 226, 206), detail=0)
    for x, y, r in ((-120, 236, 74), (-60, 250, 92), (10, 256, 98), (80, 248, 88), (130, 240, 66)):
        m.blob((x, y, 0), r, GIANT, squash=0.86)
    m.blob((0, 222, 0), 92, BELLY, squash=0.72)
    tail = [(-150, 236), (-250, 220), (-340, 176), (-430, 150), (-520, 158)]
    for i, (a, b) in enumerate(zip(tail, tail[1:])):
        m.cone((a[0], a[1], i * i * 7), (b[0], b[1], (i + 1) ** 2 * 7), 60 - i * 14, 46 - i * 14, GIANT, sides=9)
    for i, (x, y, z, r) in enumerate(((-40, 326, 30, 16), (20, 338, -26, 20), (70, 322, 24, 14), (-90, 300, -28, 15), (0, 330, 48, 12))):
        m.blob((x, y, z), r, (86, 118, 112), detail=1, squash=0.45)


def giant_neck(m: MeshBuilder, pose: int) -> None:
    way = [(-140, 262, 0), (-210, 330, -20), (-262, 396, -36), (-318, 420, -44)]
    for i, (a, b) in enumerate(zip(way, way[1:])):
        m.cone(a, b, 50 - i * 11, 40 - i * 10, GIANT, sides=9)
        m.blob(b, 40 - i * 10, GIANT)
    m.blob((-344, 412, -48), 31, GIANT, squash=0.8), m.blob((-372, 400, -52), 21, GIANT, squash=0.75)
    m.box((-394, 391, -64), (-366, 394, -40), (70, 90, 84))
    for side in (-1, 1):
        m.blob((-352, 430, -48 + side * 22), 8, WHITE), m.blob((-358, 431, -48 + side * 25), 4.4, BLACK, detail=0)


def flyer(m: MeshBuilder, pose: int) -> None:
    skin, lift = (150, 112, 120), 13 if pose else -9
    m.blob((0, 0, 0), 7, skin, squash=0.8)
    m.cone((5, 2, 0), (17, 5, 0), 3, 2.4, skin, sides=5), m.cone((16, 5, 0), (32, 1, 0), 3, 0.3, (220, 170, 100), sides=5), m.cone((17, 6, 0), (6, 14, 0), 2.2, 0.3, (220, 90, 80), sides=4)
    for side in (-1, 1):
        for shift in (0, -0.5):    # seen from above and from below
            m.face([(6, 1 + shift, side * 4), (2, lift + shift, side * 36), (-12, lift * 0.7 + shift, side * 34), (-9, shift, side * 4)], skin, inside=(0, 90 if shift else -90, 0))


def helicopter(m: MeshBuilder, pose: int) -> None:
    navy = (36, 52, 104)
    m.blob((0, 0, 0), 20, navy, squash=0.9), m.blob((10, 1, 0), 15, (130, 190, 220), squash=0.85)
    m.box((-6, -9, -17.6), (8, 1, 17.6), WHITE, narrower=1)
    m.cone((-12, 3, 0), (-66, 9, 0), 6.5, 2, navy, sides=7), m.box((-70, 5, -1), (-60, 24, 1), WHITE)
    m.cone((0, 16, 0), (0, 23, 0), 2, 2, STEEL, sides=5)
    for side in (-1, 1):
        m.cone((-16, -21, side * 13), (20, -21, side * 13), 1.3, 1.3, STEEL, sides=5)
        for x in (-8, 10):
            m.cone((x, -21, side * 13), (x, -12, side * 9), 1, 1, STEEL, sides=4)
    for x, color in ((-2, (255, 50, 40)), (3, (60, 110, 255))):
        m.blob((x, -18, 0), 3, color, 0, 1, detail=0)


def rotor(m: MeshBuilder, pose: int) -> None:
    for a in (0, math.pi / 2):
        c, s = math.cos(a), math.sin(a)
        m.face([(64 * c - 3 * s, 0, 64 * s + 3 * c), (64 * c + 3 * s, 0, 64 * s - 3 * c), (-64 * c + 3 * s, 0, -64 * s - 3 * c), (-64 * c - 3 * s, 0, -64 * s + 3 * c)], (40, 44, 56))


FIGURES: dict[str, tuple[Callable[[MeshBuilder, int], None], float]] = {    # the second number: changes of pose per second
    "alien": (alien, 5), "ufo": (ufo, 0), "sheep": (sheep, 0), "cone": (cone, 0), "arrows": (arrows, 3), "barrel": (barrel, 0), "slime": (slime, 0),
    "officer": (officer, 1.5), "gangster": (gangster, 0), "cleaner": (cleaner, 3), "ranger": (ranger, 4), "police_car": (police_car, 0), "gang_car": (gang_car, 0),
    "lorry_wreck": (lorry_wreck, 0), "cage": (cage, 0), "print": (lizard_print, 0), "egg": (egg, 0), "mushroom": (mushroom, 0), "chicken": (chicken, 5), "raptor": (raptor, 7),
    "giant": (giant, 0), "giant_neck": (giant_neck, 0), "flyer": (flyer, 4), "helicopter": (helicopter, 0), "rotor": (rotor, 0),
}
