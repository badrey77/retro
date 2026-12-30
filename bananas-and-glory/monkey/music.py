"""One tune for every world, one for the menu and one for running away. Each is a loop without a seam."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from random import Random

import numpy as np

from .synth import RATE, TAU, band, hat, hertz, kick, room, shaped, snare, soft_ends, stereo, string, times, tom


@dataclass(frozen=True)
class Tune:
    beats: int                    # per minute
    root: int                     # MIDI pitch
    scale: tuple[int, ...]
    chords: tuple[int, ...]       # steps of the scale, one per bar
    lead: str                     # the instrument, and what it plays: steps of the scale for every half beat, . is a rest
    melody: tuple[str, ...]
    comp: str
    drums: dict[str, str]         # sixteenths of a bar
    bass: str = "x..x..x.x..x..x."
    wet: float = 0.18


MAJOR, MINOR, DORIAN, HIJAZ = (0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 10), (0, 2, 3, 5, 7, 9, 10), (0, 1, 4, 5, 7, 8, 10)

TUNES = {
    "menu": Tune(112, 60, MAJOR, (0, 3, 4, 0, 5, 3, 4, 4), "whistle",
                 ("4.2.4.7.", "5.3.5.7.", "6.4.6.8.", "7.......", "7.5.7.9.", "8.7.5.3.", "4.6.8.6.", "4......."), "marimba",
                 {"k": "x.....x.x.......", "h": "..x...x...x...x.", "s": "....x.......x..."}),
    "jungle": Tune(118, 57, MAJOR, (0, 0, 3, 0, 5, 3, 4, 0), "marimba",
                   ("0.2.4.2.", "7.4.2.4.", "5.3.5.7.", "4.2.0...", "5.7.9.7.", "8.7.5.3.", "4.6.8.4.", "7..4.0.."), "pluck",
                   {"k": "x..x..x.x..x..x.", "t": "..x..x....x..x.x", "f": "x.......x.......", "h": "x.x.x.x.x.x.x.x."}),
    "cave": Tune(84, 50, MINOR, (0, 0, 5, 5, 3, 3, 4, 4), "bell",
                 ("0...4...", "..7...4.", "5...7...", "..9...7.", "3...5...", "..7.8.7.", "4...6...", "..8.6.4."), "pad",
                 {"k": "x.........x.....", "t": "......x.......x.", "h": "....x.......x..."}, "x.......x...x...", 0.42),
    "desert": Tune(102, 50, HIJAZ, (0, 0, 1, 0, 3, 1, 1, 0), "flute",
                   ("0.1.2.1.", "2.3.4...", "4.3.2.1.", "2.1.0...", "7.5.4.3.", "4.3.2.1.", "2.1.2.3.", "0......."), "pluck",
                   {"f": "x.....x.x.......", "t": "...x......x.x.x.", "h": "x.xxx.xxx.xxx.xx"}, "x.....x.x...x...", 0.22),
    "pole": Tune(96, 62, MAJOR, (0, 4, 5, 3, 0, 4, 3, 3), "bell",
                 ("7.4.2.4.", "8.6.4.6.", "9.7.5.7.", "7.5.3.5.", "4.7.9.11.", "8.6.4...", "5.7.10.9.", "7......."), "pad",
                 {"k": "x.......x.......", "h": "x...x.x.x...x.x."}, "x...x...x...x...", 0.36),
    "volcano": Tune(126, 45, MINOR, (0, 0, 5, 6, 0, 0, 3, 4), "brass",
                    ("0..0.2..", "4...2...", "5..5.7..", "6...4...", "7..7.6..", "4...2...", "3.4.5.7.", "8...6..."), "pluck",
                    {"k": "x...x...x...x...", "f": "..x..x....x..x.x", "s": "....x.......x...", "h": "x.x.x.x.x.x.x.x."}, "x.xx.xx.x.xx.xx."),
    "chase": Tune(158, 45, DORIAN, (0, 0, 3, 0, 6, 3, 4, 4), "brass",
                  ("0.0.2.0.", "4.2.0...", "3.3.5.3.", "7.4.2...", "6.6.8.6.", "7.5.3...", "4.4.6.4.", "8.6.4.6."), "marimba",
                  {"k": "x..x..x.x..x..x.", "s": "....x..x.x..x...", "t": "x.......x.x.....", "h": "xxxxxxxxxxxxxxxx"}, "x.x.x.x.x.x.x.x.")}


@lru_cache(maxsize=256)
def _note(instrument: str, pitch: int, seconds: float) -> np.ndarray:
    f = hertz(pitch)
    if instrument == "marimba":
        t = times(0.7)
        return soft_ends((np.sin(TAU * f * t) + 0.35 * np.sin(TAU * 3.93 * f * t) * np.exp(-t * 25)) * np.exp(-t * 7.5) * 0.55)
    if instrument == "bell":
        t = times(2.2)
        return soft_ends(sum(a * np.sin(TAU * f * k * t) * np.exp(-t * d) for k, a, d in ((1, 0.4, 2), (2.0, 0.22, 3), (2.76, 0.16, 4.5), (5.4, 0.08, 8))))
    if instrument == "pluck":
        return string(f, 0.9, dark=0.12) * 0.55
    t = times(seconds)
    vibrato = 0.006 * np.minimum(1, t * 3) * np.sin(TAU * 5.4 * t)
    phase = TAU * f * t + vibrato * f
    if instrument == "whistle":
        wave = np.sin(phase) + 0.10 * np.sin(2 * phase)
    elif instrument == "flute":
        breath = np.random.default_rng(pitch).standard_normal(len(t)).astype(np.float32)
        wave = np.sin(phase) + 0.32 * np.sin(2 * phase) + 0.14 * np.sin(3 * phase) + 0.25 * shaped(breath, band(f, f * 4))
    elif instrument == "brass":
        wave = sum(np.sin(k * phase) / k * np.minimum(1, t * 60 / k) for k in range(1, 9)) * 0.8
    else:                         # pad
        wave = sum(np.sin(TAU * f * d * t) + 0.3 * np.sin(TAU * 2 * f * d * t) for d in (0.997, 1.003)) * 0.4
    slow = instrument == "pad"
    return soft_ends((wave * 0.42).astype(np.float32), 0.35 if slow else 0.025, 0.45 if slow else 0.07)


def render(name: str) -> np.ndarray:
    """Two channels between -1 and 1. The tune is played twice, the second time with a small variation."""
    tune, r = TUNES[name], Random(name)
    beat = 60 / tune.beats
    bars = len(tune.chords) * 2
    long = int(round(bars * 4 * beat * RATE))
    dry, echo = np.zeros((long + 4 * RATE, 2), np.float32), np.zeros(long + 4 * RATE, np.float32)
    kit = {"k": kick(), "s": snare() * 0.7, "t": tom(150, 11) * 0.6, "f": tom(88, 13) * 0.8, "h": hat(False) * 0.5}
    sides = {"k": 0.0, "s": 0.1, "t": 0.35, "f": -0.3, "h": -0.35}

    def put(samples: np.ndarray, at: float, loud: float, pan: float, wet: float) -> None:
        i = int(at * RATE)
        dry[i:i + len(samples)] += stereo(samples * loud, pan)
        echo[i:i + len(samples)] += samples * loud * wet

    def pitch(step: int) -> int:
        return tune.root + 12 * (step // 7) + tune.scale[step % 7]

    for bar in range(bars):
        start, chord, again = bar * 4 * beat, tune.chords[bar % len(tune.chords)], bar >= len(tune.chords)
        for drum, line in tune.drums.items():
            for i, c in enumerate(line):
                if c == "x":
                    put(kit[drum], start + i * beat / 4, (0.55 if i % 4 == 0 else 0.4) * r.uniform(0.85, 1), sides[drum], 0.1)
        if bar % len(tune.chords) == len(tune.chords) - 1:
            for i, drum in enumerate("ttff"):
                put(kit[drum], start + (3 + i / 4) * beat, 0.5, sides[drum], 0.2)
        for i, c in enumerate(tune.bass):
            if c == "x":
                low = pitch(chord) - 12 * (1 if tune.root < 50 else 2)
                low += 12 if low < 31 else 0
                put(string(hertz(low + (7 if i in (6, 14) else 0)), 0.5, dark=0.25), start + i * beat / 4, 0.5, 0.0, 0.03)
        if tune.comp == "pad":
            for step in (0, 2, 4):
                put(_note("pad", pitch(chord + step), 4 * beat + 0.4), start, 0.20, (step - 2) * 0.25, 0.3)
        else:
            for i, step in enumerate((0, 2, 4, 2, 7, 4, 2, 4)):
                put(_note(tune.comp, pitch(chord + step), 0.5), start + i * beat / 2 + (beat / 4 if again and i % 4 == 3 else 0), 0.22, -0.4 if i % 2 else 0.4, 0.2)
        steps, high = _steps(tune.melody[bar % len(tune.melody)]), 12 if tune.root < 56 else 0
        for i, (at, step, length) in enumerate(steps):
            put(_note(tune.lead, pitch(step) + high, min(length, 3) * beat / 2 * 0.95), start + at * beat / 2, 0.5, 0.08, tune.wet * 2)
            if again and tune.lead in ("marimba", "bell", "whistle"):
                put(_note(tune.lead, pitch(step + 2) + high, min(length, 3) * beat / 2 * 0.95), start + at * beat / 2, 0.22, -0.3, tune.wet * 2)
    wet = room(echo, 1.6, 5)
    mix = dry + np.stack((wet, np.roll(wet, 331)), 1)
    mix[:4 * RATE] += mix[long:]              # what still rings at the end belongs to the beginning
    mix = mix[:long]
    return np.tanh(mix / np.abs(mix).max() * 1.3) * 0.8


def _steps(line: str) -> list[tuple[int, int, int]]:
    """"4.2." -> when, which step, how long. Two-digit steps take the place of their rest."""
    cells, i = [], 0
    while i < len(line):
        if line[i] == "1" and line[i + 1:i + 2].isdigit():
            cells += [int(line[i:i + 2]), None]
            i += 3 if line[i + 2:i + 3] == "." else 2
        else:
            cells.append(None if line[i] == "." else int(line[i]))
            i += 1
    starts = [i for i, c in enumerate(cells) if c is not None]
    return [(a, cells[a], b - a) for a, b in zip(starts, starts[1:] + [len(cells)])]
