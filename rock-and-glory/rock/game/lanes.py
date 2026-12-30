"""The seven things a drummer can hit, from left to right, and the foot."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Lane:
    index: int
    letter: str          # in the drum patterns of the songs
    name: str
    color: tuple[int, int, int]
    is_cymbal: bool = False


HAT = Lane(0, "h", "Hi-hat", (255, 214, 64), True)
CRASH = Lane(1, "c", "Crash", (84, 232, 128), True)
SNARE = Lane(2, "s", "Snare", (255, 66, 78))
TOM = Lane(3, "t", "Tom", (64, 146, 255))
RIDE = Lane(4, "r", "Ride", (196, 112, 255), True)
FLOOR = Lane(5, "f", "Floor tom", (255, 138, 44))
KICK = Lane(6, "k", "Kick", (240, 236, 255))

LANES = HAT, CRASH, SNARE, TOM, RIDE, FLOOR, KICK
BY_LETTER = {lane.letter: lane for lane in LANES}
