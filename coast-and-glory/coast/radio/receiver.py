"""The radio in the car: which station it is tuned to, and what it shows."""
from __future__ import annotations

from .stations import STATIONS, Song, Station, station_of


class Receiver:
    SHOWN = 3.6              # seconds for which the dial lights up

    def __init__(self, name: str = "") -> None:
        self.station: Station = station_of(name)
        self.number = 0      # of the song
        self.is_on = True
        self.shown_for = 0.0
        self.needle = self.station.frequency
        self.changes = 0     # how often somebody has turned the knob

    @property
    def song(self) -> Song:
        return self.station.songs[self.number % len(self.station.songs)]

    def show(self) -> None:
        self.shown_for = self.SHOWN

    def tune(self, step: int) -> None:
        """To the next station. If the radio is off, it goes on first."""
        if self.is_on:
            self.station = STATIONS[(STATIONS.index(self.station) + step) % len(STATIONS)]
            self.number = 0
            self.changes += 1
        self.is_on = True
        self.show()

    def next_song(self) -> None:
        self.number += 1
        self.show()

    def switch(self) -> None:
        self.is_on = not self.is_on
        self.show()

    def step(self, dt: float) -> None:
        self.shown_for = max(0.0, self.shown_for - dt)
        self.needle += (self.station.frequency - self.needle) * min(1.0, 9 * dt)
