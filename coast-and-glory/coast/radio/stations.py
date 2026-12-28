"""Who is on the air, from left to right on the dial."""
from __future__ import annotations

from dataclasses import dataclass

from . import songs
from .mistral import NightRide, OpenRoad


@dataclass(frozen=True)
class Song:
    title: str
    artist: str
    score: type                      # makes the layers

    @property
    def key(self) -> str:
        return self.score.__name__


@dataclass(frozen=True)
class Station:
    name: str
    frequency: float                 # MHz
    style: str
    color: tuple[int, int, int]
    jingle: tuple[tuple[float, float, float], ...]    # (start, semitones above A4, length)
    songs: tuple[Song, ...]


STATIONS = (
    Station("Café Minuit", 89.3, "Jazz", (226, 170, 96), ((0, 3, 0.12), (0.16, 8, 0.12), (0.26, 10, 0.12), (0.42, 14, 0.5)),
            (Song("Slow Lane Swing", "The Handbrakes", songs.SlowLaneSwing), Song("Rain on the Windscreen", "Dolores Diesel", songs.RainOnTheWindscreen))),
    Station("Palm Island", 93.7, "Reggae & bossa nova", (112, 214, 128), ((0, -2, 0.12), (0.14, 2, 0.12), (0.28, 5, 0.12), (0.42, 10, 0.4)),
            (Song("Coconut Postman", "Ziggy Pebble", songs.CoconutPostman), Song("Hammock Bossa", "Trio Limonada", songs.HammockBossa))),
    Station("Radio Classico", 96.1, "Classical", (236, 226, 200), ((0, 5, 0.3), (0.24, 1, 0.3), (0.48, -4, 0.3), (0.72, 5, 0.6)),
            (Song("In the Hall of the Mountain King", "Edvard Grieg", songs.MountainKing), Song("Convertible Waltz", "Belvedere Salon Orchestra", songs.ConvertibleWaltz))),
    Station("Radio Mistral", 98.6, "Sunny pop & funk", (255, 214, 72), ((0, 3, 0.14), (0.12, 7, 0.14), (0.24, 10, 0.14), (0.36, 15, 0.45)),
            (Song("Open Road", "The Convertibles", OpenRoad), Song("Night Ride", "The Convertibles", NightRide))),
    Station("Neon FM", 101.5, "Synthwave", (255, 96, 196), ((0, 0, 0.1), (0.1, 7, 0.1), (0.2, 12, 0.1), (0.3, 19, 0.5)),
            (Song("Chrome Horizon", "Laser Palms", songs.ChromeHorizon), Song("Midnight Arcade", "VHS Romance", songs.MidnightArcade))),
    Station("Thunder", 104.0, "Rock", (255, 92, 72), ((0, -5, 0.14), (0.14, -5, 0.14), (0.28, -2, 0.14), (0.42, 0, 0.5)),
            (Song("Gasoline Heart", "Iron Hubcaps", songs.GasolineHeart), Song("Loud and Late", "The Speeding Tickets", songs.LoudAndLate))),
    Station("Pulse", 107.9, "House & techno", (120, 170, 255), ((0, 3, 0.08), (0.12, 3, 0.08), (0.24, 6, 0.08), (0.36, 10, 0.4)),
            (Song("Strobe Garden", "DJ Clutch", songs.StrobeGarden), Song("Pistons", "Motor Function", songs.Pistons))),
)
FIRST = "Radio Mistral"


def station_of(name: str) -> Station:
    return next((station for station in STATIONS if station.name == name), next(station for station in STATIONS if station.name == FIRST))
