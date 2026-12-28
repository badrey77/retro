"""The twenty-five stages of the map, six rows of them, and the shape of their roads."""
from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random

from . import landscapes as land
from .landscapes import Landscape
from .outings import OUTINGS, Outing
from .road import Section
from .road import Section as S


def winding(seed: str, bends: tuple[float, float], radius: float, hills: float, rise: float = 0.0, crests: float = 0.2,
            length: float = 31000.0) -> tuple[Section, ...]:
    """Makes up a road that wanders from side to side but keeps its general direction. The same seed gives the same road."""
    rng, sections, heading, height, total, side = Random(seed), [S(1500, 0, max(20.0, hills * 0.4))], 0.0, hills * 0.4, 1500.0, 1
    floor = 0.0
    while total < length - 5400:
        kind = rng.random()
        if kind < crests and height >= floor:
            top = rng.uniform(100, 140)
            new = [S(900, 0, top), S(1100, 0, -top)]
        elif kind < crests + 0.13:
            new = [S(rng.uniform(1300, 2000), 0, rng.uniform(-0.5, 0.8) * hills)]
        else:
            side = -side if rng.random() < 0.75 else side
            if abs(heading) > 22:
                side = -1 if heading > 0 else 1
            angle = side * min(rng.uniform(*bends), 62 - side * heading)
            size = max(rng.uniform(1.0, 1.7) * radius, 620, math.radians(abs(angle)) / (1 - S.EASE) * radius * rng.uniform(1.0, 1.4))
            new = [S(size, angle, rng.uniform(-1, 1) * hills)]
        wanted = rise * total / length
        for section in new:
            climb = section.climb
            if len(new) == 1:    # follow the general rise or fall, without steep ramps or dips below the start
                climb += (wanted - height) * 0.35
                climb = max(-0.09 * section.length, min(0.09 * section.length, climb))
                if height + climb < floor + min(0.0, wanted) or total < 4000:
                    climb = abs(climb)
            sections.append(S(section.length, section.turn, climb))
            heading, height, total = heading + section.turn, height + climb, total + section.length
    back = max(-40.0, min(40.0, -heading))
    return (*sections, S(1700, back), S(3600, 0))


@dataclass(frozen=True)
class Ending:
    """What it is like to arrive."""
    title: str
    line: str
    shower: str                         # what is in the air: see Shower
    colors: tuple[tuple[int, int, int], ...]     # of it, and of the fireworks


@dataclass(frozen=True)
class Stage:
    landscape: Landscape
    sections: tuple[Section, ...]
    seconds: float                      # added to the clock on arrival
    adverts: tuple[tuple[str, tuple], ...]
    calm: float = 1.0                   # more room between the traffic
    ending: Ending | None = None        # for the last row

    @property
    def name(self) -> str:
        return self.landscape.name

    @property
    def outing(self) -> Outing:
        return OUTINGS[self.name]


COAST_ROAD = (S(2400), S(2200, 30), S(1900, -42, 70), S(1400, 0, -70), S(2200, -56), S(1500, 34, 120), S(1500, 24, -120),
              S(1900, 58), S(900, 0, 130), S(1100, 0, -130), S(1900, -66), S(1300, 40, 90), S(1500, 26, 60),
              S(2000, -58, -150), S(1300, 44), S(1500, 0, 100), S(1500, -40, -100), S(1600, 36), S(3600, 14))

CANYON_ROAD = (S(2000, 0, 90), S(1900, 52, -90), S(1500), S(1900, -62, 140), S(1500, 0, 90), S(1600, 0, -160),
               S(1700, 60), S(1500, -52, -40), S(900, 0, 120), S(1100, 0, -120), S(2100, 54, 60), S(1400, -62), S(1300, 0, 110),
               S(1300, 0, -110), S(1500, 58), S(1500, -56), S(1500, 20), S(1800))

ALPS_ROAD = (S(1300, -44, 130), S(1250, 62, 150), S(1300, -30, 130), S(1200, -58, 120), S(1200, 68, 100), S(800, 0, 100),
             S(900, 0, -110), S(1200, -70, 60), S(1300, 80, 60), S(1200, -44, -120), S(1100, 58, -120), S(1300, -78, -130),
             S(1400, 0, 110), S(1200, 64, -150), S(1200, -62, -120), S(1100, 58, -60), S(1500, 0, 120), S(1400, -50, -120), S(1600, 30), S(1500))

MAP: tuple[tuple[Stage, ...], ...] = (
    (Stage(land.COAST, COAST_ROAD, 75, (("Radio Mistral 98.6", ((250, 210, 60), (30, 60, 110))), ("Hotel Belvedere", ((250, 246, 236), (190, 50, 60))),
                                        ("Limonata Sole", ((255, 236, 90), (40, 130, 70))), ("Surf School", ((40, 160, 200), (255, 255, 255))),
                                        ("Gelateria Marina", ((255, 200, 210), (120, 40, 80)))), 1.1),),
    (Stage(land.CANYON, CANYON_ROAD, 58, (("Cactus Cafe", ((60, 130, 80), (255, 236, 180))), ("Last Fuel 80 km", ((220, 60, 40), (255, 255, 255))),
                                          ("Motel Coyote", ((40, 40, 70), (255, 190, 80))), ("Radio Mesa 101", ((240, 170, 60), (90, 30, 30)))), 1.15),
     Stage(land.ALPS, ALPS_ROAD, 52, (("Fondue at Rosa's", ((250, 220, 120), (110, 50, 30))), ("Ski Silver Pass", ((50, 90, 170), (255, 255, 255))),
                                      ("Grand Hotel Edelweiss", ((245, 245, 250), (60, 70, 120))), ("Hot Chocolate", ((110, 60, 40), (255, 230, 200)))))),
    (Stage(land.DUNES, winding("dunes", (18, 45), 1100, 90, 0, 0.30), 64, (("Oasis 12 km", ((40, 140, 160), (255, 246, 214))), ("Camel Crossing", ((250, 200, 60), (40, 40, 40))),
                                                                          ("Mint Tea Palace", ((60, 140, 90), (255, 240, 200)))), 1.2),
     Stage(land.LAVENDER, winding("lavender", (28, 56), 820, 90, 160), 61, (("Honey & Soap", ((150, 100, 200), (255, 244, 200))), ("Cafe du Moulin", ((250, 240, 220), (110, 60, 140))),
                                                                           ("Village Fair", ((230, 80, 80), (255, 250, 230)))), 1.05),
     Stage(land.FJORD, winding("fjord", (38, 70), 560, 70), 58, (("Smoked Salmon", ((230, 110, 90), (250, 246, 240))), ("Ferry to the Isles", ((30, 80, 130), (255, 255, 255))),
                                                                ("Wool Sweaters", ((180, 50, 60), (250, 246, 236)))))),
    (Stage(land.SALT, winding("salt", (14, 34), 1500, 18, 0, 0.0), 63, (("Speed Week", ((230, 70, 90), (255, 255, 255))), ("No Fuel. No Shade.", ((250, 236, 220), (110, 60, 90))),
                                                                      ("Mirage Motel", ((90, 80, 160), (255, 214, 180)))), 1.1),
     Stage(land.AUTUMN, winding("autumn", (28, 58), 760, 120, -120), 61, (("Apple Pie", ((200, 70, 40), (255, 240, 200))), ("Maple Inn", ((120, 60, 40), (255, 214, 130))),
                                                                        ("Pumpkins 2 for 1", ((240, 140, 40), (50, 40, 30)))), 1.05),
     Stage(land.CHERRY, winding("cherry", (36, 68), 580, 110, 260), 59, (("Tea House Sakura", ((250, 190, 210), (120, 30, 60))), ("Hot Springs", ((60, 120, 150), (255, 246, 240))),
                                                                       ("Noodles 24 h", ((200, 40, 50), (255, 240, 210))))),
     Stage(land.GLACIER, winding("glacier", (46, 82), 480, 130, 420), 58, (("Ice Cave Tours", ((60, 130, 210), (255, 255, 255))), ("Warm Socks", ((210, 60, 70), (250, 250, 255))),
                                                                         ("Yeti Diner", ((70, 80, 120), (220, 240, 255)))), 0.95)),
    (Stage(land.PRAIRIE, winding("prairie", (16, 40), 1200, 50, 0, 0.12), 62,
           (("Corn Bread", ((240, 190, 70), (110, 60, 30))), ("County Fair", ((200, 60, 50), (255, 255, 255))), ("Big Sky Motel", ((60, 110, 190), (255, 240, 200)))), 1.1),
     Stage(land.CORAL, winding("coral", (24, 50), 900, 40, 0, 0.25), 61,
           (("Coconut Bar", ((255, 130, 110), (255, 255, 255))), ("Glass Bottom Boats", ((30, 170, 190), (255, 255, 255))), ("Key Lime Pie", ((210, 240, 130), (50, 110, 60)))), 1.05),
     Stage(land.HIGHLANDS, winding("highlands", (30, 60), 700, 140, 80), 60,
           (("Tea & Scones", ((40, 100, 80), (250, 240, 214))), ("Wool, Fresh Today", ((250, 246, 234), (60, 90, 70))), ("Loch Boat Hire", ((50, 80, 130), (240, 236, 220)))), 1.05),
     Stage(land.JUNGLE, winding("jungle", (40, 74), 540, 110, 120), 59,
           (("Mango Juice", ((250, 170, 50), (110, 50, 30))), ("Mind the Monkeys", ((250, 210, 60), (40, 50, 40))), ("Rain Hats", ((40, 130, 100), (250, 246, 220)))), 1.0),
     Stage(land.CRYSTAL_LAKE, winding("crystal", (46, 80), 490, 120, 200), 58,
           (("Skates for Hire", ((120, 90, 220), (255, 255, 255))), ("Marshmallow Inn", ((250, 220, 230), (90, 60, 120))), ("Cocoa To Go", ((110, 60, 40), (255, 236, 210)))), 0.95)),
    (Stage(land.NEON, winding("neon", (20, 48), 900, 40, 0, 0.15), 63, (("Hotel Zero", ((20, 20, 50), (255, 80, 170))), ("Synth FM", ((40, 10, 60), (90, 240, 250))),
                                                                       ("Night Noodles", ((60, 10, 40), (255, 214, 90))), ("Club Orbit", ((10, 30, 60), (180, 255, 120)))), 1.0,
           Ending("The Night Is Yours", "The lights go on, and nobody thinks of sleep.", "confetti", ((255, 80, 170), (90, 240, 250), (255, 214, 90)))),
     Stage(land.COSMOS, winding("cosmos", (22, 50), 880, 40, 0, 0.2), 63,
           (("Moon Tickets", ((20, 30, 80), (180, 220, 255))), ("Star Diner", ((60, 120, 240), (255, 255, 255))), ("Zero G Bar", ((246, 248, 255), (40, 50, 110)))), 1.0,
           Ending("To the Stars", "The ground shakes, the night turns to day, and up it goes.", "sparks", ((255, 210, 120), (150, 200, 255), (255, 255, 255)))),
     Stage(land.SUNSET, winding("sunset", (24, 52), 860, 70, 0, 0.25), 62, (("Tiki Bar", ((240, 120, 60), (60, 30, 60))), ("Boards & Wax", ((40, 150, 170), (255, 240, 200))),
                                                                          ("Last Wave Hotel", ((120, 50, 100), (255, 200, 130)))), 1.0,
           Ending("One More Song", "Shoes off, feet in the sand, and the sun waits for you.", "sparks", ((255, 170, 70), (255, 220, 130), (255, 120, 80)))),
     Stage(land.CARNIVAL, winding("carnival", (28, 58), 760, 50, 0, 0.2), 62,
           (("Candy Floss", ((255, 150, 200), (255, 255, 255))), ("Shoot a Duck", ((250, 200, 50), (60, 40, 90))), ("The Big Wheel", ((120, 40, 110), (255, 214, 120)))), 1.0,
           Ending("The Whole World Below", "Music, lights, and nobody wants to get off.", "confetti", ((236, 74, 66), (250, 190, 50), (70, 170, 230), (255, 130, 190), (90, 200, 120)))),
     Stage(land.VINEYARD, winding("vineyard", (32, 66), 620, 110, 60), 61, (("Cellar Tours", ((110, 30, 60), (250, 236, 200))), ("Olive & Vine", ((80, 110, 60), (250, 246, 220))),
                                                                          ("Trattoria Luna", ((30, 40, 90), (255, 236, 180)))), 1.0,
           Ending("Two Chairs, One Moon", "A long table under the moon, and a place kept free.", "fireflies", ((255, 226, 140), (220, 255, 170)))),
     Stage(land.CASTLE, winding("castle", (36, 68), 600, 120, 160), 60,
           (("Glass Slippers", ((180, 200, 240), (60, 40, 100))), ("Royal Pumpkins", ((240, 140, 40), (50, 40, 60))), ("Ghost Tours", ((40, 36, 70), (220, 220, 255)))), 1.0,
           Ending("Once Upon a Night", "The doors stand open. They have been waiting for you.", "petals", ((255, 220, 140), (255, 190, 210), (210, 190, 255)))),
     Stage(land.EMBER, winding("ember", (42, 78), 510, 130, 200), 59, (("Lava Lounge", ((60, 20, 20), (255, 150, 50))), ("Fire Insurance", ((240, 230, 220), (180, 40, 30))),
                                                                     ("Crater View Rooms", ((90, 40, 50), (255, 210, 150)))), 0.95,
           Ending("Fire Mountain", "The mountain grumbles. You brought marshmallows.", "sparks", ((255, 130, 40), (255, 200, 90), (255, 80, 40)))),
     Stage(land.TEMPLE, winding("temple", (44, 80), 500, 130, 160), 59,
           (("Maps, Half True", ((230, 200, 140), (90, 50, 30))), ("Torches 2 for 1", ((240, 140, 40), (50, 40, 30))), ("Snake Free Rooms", ((60, 110, 60), (250, 240, 200)))), 0.95,
           Ending("The Lost Gold", "The stone moves aside, and everything shines.", "fireflies", ((255, 220, 100), (255, 246, 180), (180, 255, 140)))),
     Stage(land.AURORA, winding("aurora", (48, 84), 460, 140, 300, 0.25), 57, (("Cabin No. 7", ((120, 70, 50), (240, 246, 255))), ("Reindeer Ahead", ((250, 200, 60), (30, 40, 60))),
                                                                             ("Hot Soup", ((180, 50, 50), (240, 250, 255)))), 0.9,
           Ending("The Sky Dances", "Green, then violet, then gold. Nobody says a word.", "snow", ((255, 255, 255), (190, 255, 230)))),
     Stage(land.CLOUDS, winding("clouds", (50, 86), 450, 150, 520, 0.25), 57,
           (("Oxygen & Coffee", ((90, 120, 200), (255, 255, 255))), ("Last Shop Below Sky", ((255, 140, 100), (255, 255, 255))), ("Balloon Rides", ((236, 74, 66), (255, 246, 220)))), 0.9,
           Ending("Above Everything", "No road goes higher. So you take off.", "petals", ((255, 255, 255), (255, 226, 210), (255, 200, 190))))),
)
ENDINGS = tuple(stage.name for stage in MAP[-1])


def beyond(row: int, column: int) -> tuple[tuple[int, int], ...]:
    """The two places behind the fork: shared with the neighbours, or, where there is room for all, just for this one."""
    if row == len(MAP) - 1:
        return ()
    left = column * 2 if len(MAP[row + 1]) == 2 * len(MAP[row]) else column
    return (row + 1, left), (row + 1, left + 1)
