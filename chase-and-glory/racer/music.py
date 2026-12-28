"""The soundtrack: short scores, played by a Synth."""
from __future__ import annotations

import math
import threading
from abc import ABC, abstractmethod
from enum import Enum
from functools import cached_property

from .synth import Synth


class Track(Enum):
    MENU = "menu"
    RACE = "race"
    ENDURANCE = "endurance"


class Song(ABC):
    """A loop. Time is counted in sixteenths, 16 to a bar; pitches are MIDI note numbers."""

    tempo: float                                      # quarter notes per minute
    chords: tuple[tuple[int, ...], ...]               # one per bar
    lead: tuple[tuple[int, int, int], ...] = ()       # (sixteenth, pitch, length)

    BASS = (1.0, 0.45, 0.25, 0.12)
    BRIGHT = (0.6, 0.0, 0.3, 0.0, 0.18, 0.0, 0.1)
    SOFT = (0.8, 0.2, 0.06)

    def __init__(self, synth: Synth) -> None:
        self._synth = synth
        self._notes: dict[tuple, list[float]] = {}
        self._sixteenth = 15 / self.tempo
        self._mix = [0.0] * int(len(self.chords) * 16 * self._sixteenth * synth.rate)

    def render(self) -> list[float]:
        for bar, chord in enumerate(self.chords):
            self.play_bar(bar, bar * 16, chord)
        for at, pitch, length in self.lead:
            self.note(at, pitch, length, self.BRIGHT, 0.17, decay=2.2)
        peak = max(map(abs, self._mix))
        return [sample * 0.85 / peak for sample in self._mix]

    @abstractmethod
    def play_bar(self, bar: int, start: int, chord: tuple[int, ...]) -> None:
        """Accompaniment of one bar."""

    def _place(self, samples: list[float], at: float, loudness: float) -> None:
        self._synth.add(self._mix, samples, int(at * self._sixteenth * self._synth.rate), loudness)

    def note(self, at: float, pitch: int, length: float, sound: tuple[float, ...], loudness: float,
             decay: float = 5.0, attack: float = 0.004) -> None:
        key = (pitch, length, sound, decay, attack)
        if key not in self._notes:
            self._notes[key] = self._synth.pluck(440 * 2 ** ((pitch - 69) / 12), length * self._sixteenth,
                                                 sound, decay, attack)
        self._place(self._notes[key], at, loudness)

    @cached_property
    def _kick(self) -> list[float]:
        return self._synth.render(0.22, lambda t: math.sin(math.tau * (48 * t + 3.2 * (1 - math.exp(-t * 32))))
                                  * math.exp(-t * 14))

    @cached_property
    def _snare(self) -> list[float]:
        return self._synth.noise(0.16, 0.25, lambda t: math.exp(-t * 24) * 1.4)

    @cached_property
    def _hat(self) -> list[float]:
        return self._synth.noise(0.05, 0.0, lambda t: math.exp(-t * 80), seed=2)

    def drums(self, start: int, kicks=(), snares=(), hats=()) -> None:
        for beats, sound, loudness in ((kicks, self._kick, 0.55), (snares, self._snare, 0.30), (hats, self._hat, 0.10)):
            for beat in beats:
                self._place(sound, start + beat, loudness)


class MenuSong(Song):
    """Relaxed: soft chords and a slow arpeggio."""

    tempo = 92
    chords = ((57, 60, 64, 67), (53, 57, 60, 64), (48, 55, 60, 64), (55, 59, 62, 69)) * 2
    lead = ((68, 76, 6), (76, 74, 4), (84, 72, 8), (100, 71, 6), (108, 74, 4), (116, 71, 10))

    def play_bar(self, bar: int, start: int, chord: tuple[int, ...]) -> None:
        for pitch in chord:
            self.note(start, pitch, 16, self.SOFT, 0.09, decay=0.7, attack=0.08)
        for i, step in enumerate((0, 2, 1, 3, 2, 1, 3, 2)):
            self.note(start + i * 2, chord[step] + 12, 3, self.SOFT, 0.10)
        for at in (0, 6, 10):
            self.note(start + at, chord[0] - 12, 4, self.BASS, 0.20)
        self.drums(start, kicks=(0, 10), snares=(4, 12), hats=range(0, 16, 2))


class RaceSong(Song):
    """Fast, with a driving bass; the melody comes in for the second half."""

    tempo = 144
    chords = ((52, 59, 64, 67), (48, 55, 60, 64), (55, 59, 62, 67), (50, 57, 62, 66)) * 4
    lead = tuple((128 + at, pitch, length) for at, pitch, length in (
        (0, 76, 6), (6, 79, 4), (12, 78, 4), (16, 76, 6), (22, 72, 8), (32, 74, 6), (38, 79, 4), (44, 83, 4),
        (48, 81, 8), (58, 78, 5), (64, 76, 4), (68, 79, 4), (72, 83, 6), (80, 84, 6), (86, 83, 4), (92, 79, 4),
        (96, 83, 6), (102, 79, 4), (108, 74, 4), (112, 78, 6), (118, 81, 8)))

    def play_bar(self, bar: int, start: int, chord: tuple[int, ...]) -> None:
        for i in range(8):
            self.note(start + i * 2, chord[0] - 12 + 12 * (i in (3, 6)), 2, self.BASS, 0.25)
        for i, step in enumerate((1, 2, 3, 2, 1, 3, 2, 3) * 2):
            self.note(start + i, chord[step] + 12, 1.5, self.BRIGHT, 0.07, decay=9)
        self.drums(start, kicks=(0, 4, 8, 12), snares=(4, 12) if bar % 4 < 3 else (4, 12, 14, 15),
                   hats=range(2, 16, 4) if bar < 4 else range(0, 16, 2))


class EnduranceSong(Song):
    """A steady groove for a long drive."""

    tempo = 118
    chords = ((50, 57, 60, 65), (46, 53, 58, 62), (53, 57, 60, 65), (48, 55, 60, 64)) * 3
    lead = tuple((64 + at, pitch, length) for at, pitch, length in (
        (0, 74, 10), (12, 77, 4), (16, 74, 6), (24, 70, 8), (32, 72, 10), (44, 77, 4), (48, 76, 12),
        (64, 77, 6), (72, 81, 6), (80, 82, 8), (90, 81, 5), (96, 79, 6), (104, 77, 6), (112, 76, 14)))

    def play_bar(self, bar: int, start: int, chord: tuple[int, ...]) -> None:
        for at, lift in ((0, 0), (3, 0), (6, 12), (8, 0), (11, 0), (14, 7)):
            self.note(start + at, chord[0] - 12 + lift, 2.5, self.BASS, 0.24)
        for at in (2, 5, 10, 13):
            for pitch in chord[1:]:
                self.note(start + at, pitch + 12, 2, self.SOFT, 0.06, decay=8)
        self.drums(start, kicks=(0, 6, 8), snares=(4, 12), hats=range(0, 16, 2))


class Soundtrack:
    """Composes in the background, since it takes a moment; each song can be fetched once it is ready."""

    SONGS = {Track.MENU: MenuSong, Track.RACE: RaceSong, Track.ENDURANCE: EnduranceSong}

    def __init__(self, rate: int, channels: int) -> None:
        self._rate, self._channels = rate, channels
        self._ready: dict[Track, bytes] = {}
        threading.Thread(target=self._compose, name="soundtrack", daemon=True).start()

    def _compose(self) -> None:
        for track, song in self.SONGS.items():
            self._ready[track] = Synth.pack(song(Synth(self._rate)).render(), self._channels)

    def take(self, track: Track) -> bytes | None:
        """The sound data, or None if it is still being composed."""
        return self._ready.pop(track, None)
