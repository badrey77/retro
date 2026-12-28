"""Where the songs are recorded: notes, chords, instruments and a drum kit."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from functools import cached_property, lru_cache

from ..synth import Synth


class Recorder:
    """Places notes on one layer. Time is counted in sixteenths; pitches are MIDI note numbers."""

    def __init__(self, synth: Synth, tempo: float, bars: int) -> None:
        self._synth, self._sixteenth = synth, 15 / tempo
        self._notes: dict[tuple, list[float]] = {}
        self.samples = [0.0] * int(bars * 16 * self._sixteenth * synth.rate)

    def place(self, samples: list[float], at: float, loudness: float) -> None:
        self._synth.add(self.samples, samples, int(at * self._sixteenth * self._synth.rate), loudness)

    def note(self, at: float, pitch: int, length: float, sound: tuple[float, ...], loudness: float, decay: float = 5.0, attack: float = 0.004) -> None:
        key = (pitch, length, sound, decay, attack)
        if key not in self._notes:
            self._notes[key] = self._synth.pluck(440 * 2 ** ((pitch - 69) / 12), length * self._sixteenth, sound, decay, attack)
        self.place(self._notes[key], at, loudness)


@dataclass(frozen=True)
class Voice:
    """An instrument. The harmonics give its colour; drive makes it rough; vibrato in semitones."""
    harmonics: tuple[float, ...]
    decay: float = 5.0
    attack: float = 0.004
    drive: float = 0.0
    vibrato: float = 0.0


NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
QUALITIES = {"": (0, 4, 7), "m": (0, 3, 7), "5": (0, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "m6": (0, 3, 7, 9), "6": (0, 4, 7, 9),
             "9": (0, 4, 10, 14), "m9": (0, 3, 10, 14), "m7b5": (0, 3, 6, 10), "sus": (0, 5, 7)}


def pitch_of(name: str) -> int:
    """C4 is 60; sharps are written with #, flats with b."""
    letter, rest = NOTES[name[0]], name[1:]
    while rest[0] in "#b":
        letter, rest = letter + (1 if rest[0] == "#" else -1), rest[1:]
    return letter + 12 * (int(rest) + 1)


@lru_cache(maxsize=None)
def chord(name: str, low: int = 55) -> tuple[int, tuple[int, ...]]:
    """The bass note between E1 and D#2, and the tones of the chord from the low note on."""
    split = 2 if name[1:2] in ("#", "b") else 1
    root = pitch_of(name[:split] + "0") % 12
    tones = sorted(low + (root + step - low) % 12 for step in QUALITIES[name[split:]])
    return 28 + (root - 28) % 12, tuple(tones)


@lru_cache(maxsize=None)
def tune(text: str) -> tuple[tuple[float, int, float], ...]:
    """Reads "E5/3 -/2 C5/8": names and lengths in sixteenths, a dash for silence, bar lines for the eye."""
    at, notes = 0.0, []
    for word in text.replace("|", " ").split():
        name, length = word.split("/")
        if name != "-":
            notes.append((at, pitch_of(name), float(length)))
        at += float(length)
    return tuple(notes)


class Studio(Recorder):
    """One layer, with more to choose from."""

    def __init__(self, synth: Synth, tempo: float, sixteenths: int) -> None:
        super().__init__(synth, tempo, 1)
        self._voiced: dict[tuple, list[float]] = {}
        self.samples = [0.0] * int(sixteenths * self._sixteenth * synth.rate)

    def play(self, at: float, pitch: int, length: float, voice: Voice, loudness: float) -> None:
        key = (pitch, length, voice)
        if key not in self._voiced:
            self._voiced[key] = self._synth.voice(440 * 2 ** ((pitch - 69) / 12), length * self._sixteenth, voice.harmonics, voice.decay, voice.attack, voice.drive, voice.vibrato)
        self.place(self._voiced[key], at, loudness)

    def sing(self, melody, voice: Voice, loudness: float, start: float = 0.0, shift: int = 0, echo: float = 0.0, swing: bool = False, hold: float = 1.0) -> None:
        for at, pitch, length in melody:
            if swing and at % 4 == 2:
                at += 0.67
            self.play(start + at, pitch + shift, length * hold, voice, loudness)
            if echo:
                self.play(start + at + 3, pitch + shift, length * hold, voice, loudness * echo)

    def hit(self, sound: list[float], loudness: float, start: float, beats) -> None:
        for beat in beats:
            self.place(sound, start + beat, loudness)


class Kit:
    """The drums, each made once."""

    def __init__(self, synth: Synth) -> None:
        self._synth = synth

    def _boom(self, pitch: float, drop: float, seconds: float, decay: float) -> list[float]:
        return self._synth.render(seconds, lambda t: math.sin(math.tau * (pitch * t + drop * (1 - math.exp(-t * 30)))) * math.exp(-t * decay))

    @cached_property
    def kick(self) -> list[float]:
        return self._boom(50, 3, 0.24, 13)

    @cached_property
    def deep_kick(self) -> list[float]:
        return self._boom(46, 4.5, 0.32, 9)

    @cached_property
    def snare(self) -> list[float]:
        body = self._boom(185, 0.6, 0.2, 24)
        return [a + 0.45 * b for a, b in zip(self._synth.noise(0.2, 0.2, lambda t: math.exp(-t * 20) * 1.3), body)]

    @cached_property
    def big_snare(self) -> list[float]:
        """With a hall that is shut suddenly, as in the eighties."""
        return self._synth.noise(0.34, 0.25, lambda t: 1.5 * (math.exp(-t * 16) + 0.32) * (1 if t < 0.27 else max(0.0, 1 - (t - 0.27) / 0.05)))

    @cached_property
    def clap(self) -> list[float]:
        return self._synth.noise(0.2, 0.3, lambda t: 1.5 * (math.exp(-(t % 0.011) * 200) if t < 0.033 else math.exp(-(t - 0.033) * 26)), seed=5)

    @cached_property
    def rim(self) -> list[float]:
        return self._synth.render(0.06, lambda t: math.exp(-t * 70) * (math.sin(math.tau * 1700 * t) + 0.6 * math.sin(math.tau * 830 * t)))

    @cached_property
    def hat(self) -> list[float]:
        return self._synth.noise(0.05, 0.0, lambda t: math.exp(-t * 85), seed=2)

    @cached_property
    def open_hat(self) -> list[float]:
        return self._synth.noise(0.2, 0.0, lambda t: math.exp(-t * 17), seed=2)

    @cached_property
    def shaker(self) -> list[float]:
        return self._synth.noise(0.09, 0.0, lambda t: math.sin(math.pi * min(1, t / 0.09)), seed=3)

    @cached_property
    def brush(self) -> list[float]:
        return self._synth.noise(0.26, 0.45, lambda t: math.sin(math.pi * min(1, t / 0.26)) ** 2 * 1.4, seed=7)

    @cached_property
    def ride(self) -> list[float]:
        bell = self._synth.render(0.5, lambda t: math.exp(-t * 9) * sum(math.sin(math.tau * f * t) for f in (3150, 4270, 5390)) / 3)
        return [a + 0.5 * b for a, b in zip(bell, self._synth.noise(0.5, 0.0, lambda t: math.exp(-t * 14), seed=6))]

    @cached_property
    def crash(self) -> list[float]:
        return self._synth.noise(1.3, 0.05, lambda t: math.exp(-t * 3.4), seed=8)

    def tom(self, pitch: float) -> list[float]:
        return self._boom(pitch, 0.8, 0.26, 12)


class Track(ABC):
    """A song in three layers of the same length: one always plays, the others join in while the flow meter fills."""

    TEMPO = 120.0
    CHORDS = ""              # one for every bar
    BAR = 16                 # sixteenths
    LOUDNESS, PEAK = 0.105, 0.9    # of the first layer on average, and of everything at most

    def __init__(self, synth: Synth) -> None:
        self._synth = synth
        self.kit = Kit(synth)
        self.chords = [chord(name) for name in self.CHORDS.split()]

    def layers(self) -> list[list[float]]:
        layers = [Studio(self._synth, self.TEMPO, len(self.chords) * self.BAR) for _ in range(3)]
        self.record(*layers)
        base = layers[0].samples
        usual = math.sqrt(sum(sample * sample for sample in base) / len(base))
        peak = max(abs(a + b + c) for a, b, c in zip(*(layer.samples for layer in layers)))
        factor = min(self.LOUDNESS / usual, self.PEAK / peak)
        return [[sample * factor for sample in layer.samples] for layer in layers]

    def bars(self):
        """Number, first sixteenth, bass note and tones."""
        for number, (bass, tones) in enumerate(self.chords):
            yield number, number * self.BAR, bass, tones

    @abstractmethod
    def record(self, base: Studio, drums: Studio, lead: Studio) -> None: ...
