"""Where fights happen. How it looks there is in brawl/view/arena.py and brawl/view/arenas.py."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Place:
    key: str
    name: str
    note: str
    ring: float        # metres from the middle to each edge


TEMPLE = Place("temple", "Mountain temple", "High above the clouds, the ring of the old schools.", 5.5)
ROOFTOP = Place("rooftop", "Neon rooftop", "Thirty floors up. A small ring: mind the edge.", 4.6)
HALL = Place("hall", "Saturday hall", "Sold out, and everybody has an opinion.", 5.0)
HARBOUR = Place("harbour", "Frozen harbour", "Nothing sails until spring. A wide ring.", 6.2)
BEACH = Place("beach", "Palm beach", "Planks, sun and a long way to a doctor.", 5.8)
GARDEN = Place("garden", "Bamboo garden", "Behind the tea house. Please do not break the lanterns.", 4.9)
PLACES = TEMPLE, ROOFTOP, HALL, HARBOUR, BEACH, GARDEN
