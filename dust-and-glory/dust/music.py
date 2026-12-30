"""Two tunes, written for this game: a ride, and the minutes before a duel."""
from __future__ import annotations

import math

from .synth import Synth

GUITAR, BASS, WHISTLE, BOX = (0.6, 0.42, 0.30, 0.20, 0.12, 0.08), (0.8, 0.35, 0.1), (1.0, 0.04, 0.02), (0.8, 0.0, 0.25, 0.0, 0.12)
A2, C3, D3, E3, F2, G2 = -24, -21, -19, -17, -28, -26      # semitones from A4


def _hz(pitch: float) -> float:
    return 440 * 2 ** (pitch / 12)


def ride(s: Synth) -> list[float]:
    """Sixteen bars at a gallop, in A minor."""
    beat = 60 / 138
    bar, mix = 4 * beat, [0.0] * int(64 * beat * s.rate)

    def put(samples: list[float], at: float, loud: float) -> None:
        s.add(mix, samples, int(at * s.rate) % len(mix), loud)

    chords = ((A2, (0, 3, 7)), (A2, (0, 3, 7)), (F2, (0, 4, 7)), (G2, (0, 4, 7)), (A2, (0, 3, 7)), (C3, (0, 4, 7)), (D3 - 12 + 12, (0, 3, 7)), (E3 - 12, (0, 4, 7))) * 2
    hoof, snare = s.noise(0.05, 0.55, lambda t: 0.6 * math.exp(-t * 90), 3), s.noise(0.14, 0.15, lambda t: 0.35 * math.exp(-t * 30), 4)
    cache: dict[tuple, list[float]] = {}

    def pluck(pitch: float, long: float, colour: tuple, decay: float) -> list[float]:
        key = pitch, long, decay
        if key not in cache:
            cache[key] = s.pluck(_hz(pitch), long, colour, decay)
        return cache[key]

    for b, (root, notes) in enumerate(chords):
        for q in range(4):
            at = (b * 4 + q) * beat
            put(pluck(root if q % 2 == 0 else root + 7, 0.40, BASS, 5.0), at, 0.34)
            for k, share in ((0.0, 1.0), (0.5, 0.7), (0.75, 0.85)):       # dum, da-dum
                put(hoof, at + k * beat, 0.26 * share)
            if q % 2:
                put(snare, at, 0.30)
                for i, n in enumerate(notes):
                    put(pluck(root + 12 + n, 0.22, GUITAR, 9.0), at + i * 0.008, 0.13)
                    put(pluck(root + 12 + n, 0.22, GUITAR, 9.0), at + 0.5 * beat + i * 0.008, 0.09)
    # the whistle: bar, beat, semitones from A4, beats
    tune = ((0, 0, 0, 1.5), (0, 1.5, 3, 0.5), (0, 2, 7, 2), (1, 0, 5, 0.75), (1, 0.75, 3, 0.75), (1, 1.5, 0, 2.5), (2, 0, -4, 1.5), (2, 1.5, 0, 0.5), (2, 2, 3, 2), (3, 0, 2, 3), (3, 3, -2, 1),
            (4, 0, 0, 1.5), (4, 1.5, 3, 0.5), (4, 2, 7, 2), (5, 0, 10, 1.5), (5, 1.5, 7, 0.5), (5, 2, 3, 2), (6, 0, 5, 1), (6, 1, 3, 1), (6, 2, 2, 1), (6, 3, 0, 1), (7, 0, -1, 3.5))
    for start, pitch, b, long in ((bar * a + q * beat, p, a, n * beat) for a, q, p, n in tune):
        put(s.voice(_hz(pitch + 12), long * 0.96, WHISTLE, 0.35, 0.05, 0, 0.55), start, 0.20)
    twang = ((8, 0, 0), (8, 0.5, 0), (8, 1, 3), (8, 1.5, 5), (8, 2, 7), (8, 3, 5), (9, 0, 3), (9, 1, 0), (9, 2, -2), (9, 3, 0), (10, 0, -4), (10, 1, 0), (10, 2, 3), (10, 2.5, 5), (10, 3, 3), (11, 0, 2), (11, 1, -2), (11, 2, -5), (11, 3, -2),
             (12, 0, 0), (12, 0.5, 3), (12, 1, 7), (12, 2, 12), (12, 3, 10), (13, 0, 7), (13, 1, 10), (13, 2, 7), (13, 3, 3), (14, 0, 5), (14, 1, 3), (14, 2, 2), (14, 3, 0), (15, 0, -1), (15, 1, 2), (15, 2, 4), (15, 3, 8))
    for b, q, pitch in twang:
        put(s.voice(_hz(pitch - 12), 0.75, GUITAR, 3.4, 0.003, 1.6, 0.30), b * bar + q * beat, 0.21)
    return [math.tanh(1.25 * v) * 0.62 for v in mix]


def showdown(s: Synth) -> list[float]:
    """A music box that runs down over a low, held note."""
    beat, long = 0.52, 16.64
    mix = [0.0] * int(long * s.rate)
    drone = s.render(long, lambda t: 0.10 * math.sin(math.tau * 55 * t) * (0.7 + 0.3 * math.sin(math.tau * t / long * 4)) + 0.05 * math.sin(math.tau * 82.41 * t))
    s.add(mix, drone, 0, 1.0)
    for i, pitch in enumerate((12, 7, 3, 7, 12, 7, 3, 7, 11, 8, 4, 8, 11, 8, 4, 8, 10, 5, 2, 5, 10, 5, 2, 5, 8, 3, 0, 3, 7, 4, -1, 4)):
        s.add(mix, s.pluck(_hz(pitch + 12), 1.2, BOX, 3.6), int(i * beat * s.rate), 0.16)
    for i, (pitch, beats) in enumerate(((0, 4), (3, 4), (2, 4), (-1, 4))):
        s.add(mix, s.voice(_hz(pitch + 12), beats * 2 * beat * 0.9, WHISTLE, 0.3, 0.25, 0, 0.8), int(i * 8 * beat * s.rate), 0.10)
    return [math.tanh(1.3 * v) * 0.7 for v in mix]


def night(s: Synth) -> list[float]:
    """On tiptoe: plucked bass, a brush, and now and then a guitar."""
    beat = 60 / 104
    mix = [0.0] * int(32 * beat * s.rate)

    def put(samples: list[float], at: float, loud: float) -> None:
        s.add(mix, samples, int(at * s.rate) % len(mix), loud)

    brush = s.noise(0.09, 0.25, lambda t: 0.35 * math.exp(-t * 45) * min(1, t * 200), 9)
    walk = (0, 7, 3, 7, 0, 7, 6, 5, -4, 3, 0, 3, -5, 2, -1, 2) * 2
    for i, pitch in enumerate(walk):
        put(s.pluck(_hz(A2 + pitch), 0.42, BASS, 6.0), i * beat, 0.40)
        put(brush, (i + 0.5) * beat, 0.35)
        if i % 4 == 3:
            put(brush, (i + 0.75) * beat, 0.25)
    for at, pitch, long in ((2.5, 0, 0.5), (3, 3, 0.5), (3.5, 2, 1.0), (6.5, -1, 0.5), (7, 0, 1.0), (10.5, 3, 0.5), (11, 7, 1.0), (14.5, 5, 0.5), (15, 2, 1.0),
                            (18.5, 12, 0.5), (19, 10, 0.5), (19.5, 7, 1.0), (22.5, 6, 0.5), (23, 5, 1.0), (26.5, 3, 0.5), (27, 0, 1.0), (29, -4, 1), (30, -1, 1), (31, 2, 1)):
        put(s.voice(_hz(pitch), 0.9, GUITAR, 3.0, 0.004, 1.2, 0.25), at * beat, 0.20)
    return [math.tanh(1.4 * v) * 0.72 for v in mix]


def _loop(samples: list[float], seam: int) -> list[float]:
    """The end is faded into the beginning, so that nobody hears where it starts again."""
    body = samples[:-seam]
    for i in range(seam):
        body[i] = body[i] * i / seam + samples[len(body) + i] * (1 - i / seam)
    return body


def train(s: Synth) -> list[float]:
    """Steam in four, and wheels over the joints of the rails."""
    step, long = 0.17, 0.17 * 16
    hiss = s.noise(long + 0.1, 0.72, lambda t: 0.9 * (0.16 + math.exp(-((t / step) % 1.0) * 5) * (1.0 if int(t / step) % 4 == 0 else 0.6)), 71)
    low = s.noise(long + 0.1, 0.97, lambda t: 2.2, 72)
    mix = [a + b for a, b in zip(hiss, low)]
    clack = s.noise(0.05, 0.4, lambda t: 0.8 * math.exp(-t * 100), 73)
    for k in range(3):
        for shift in (0.0, 0.11, 0.42, 0.53):
            s.add(mix, clack, int((k * long / 3 + shift) * s.rate), 0.5)
    return [math.tanh(v) * 0.6 for v in _loop(mix, int(0.1 * s.rate))]


def hooves(s: Synth) -> list[float]:
    """Several horses and an old wagon."""
    long = 0.476 * 4
    mix = [v for v in s.noise(long + 0.1, 0.96, lambda t: 1.4, 81)]
    beat = s.noise(0.08, 0.75, lambda t: 1.3 * math.exp(-t * 55), 82)
    for k in range(4):
        for shift, loud in ((0.0, 1.0), (0.10, 0.7), (0.21, 0.9), (0.06, 0.4), (0.17, 0.5), (0.27, 0.4)):
            s.add(mix, beat, int((k * 0.476 + shift) * s.rate), loud * 0.6)
    return [math.tanh(v) * 0.6 for v in _loop(mix, int(0.1 * s.rate))]


def crickets(s: Synth) -> list[float]:
    def chirp(t: float) -> float:
        a = max(0.0, math.sin(math.tau * 14 * t)) * (1.0 if t % 1.0 < 0.42 else 0.0)
        b = max(0.0, math.sin(math.tau * 11 * t)) * (1.0 if (t + 0.6) % 1.5 < 0.5 else 0.0)
        return 0.10 * a * math.sin(math.tau * 4200 * t) + 0.06 * b * math.sin(math.tau * 3700 * t)
    return s.render(3.0, chirp)


def ragtime(s: Synth) -> list[float]:
    """A piano on a river boat: the left hand jumps, the right hand comes too early."""
    beat = 60 / 168
    mix = [0.0] * int(32 * beat * s.rate)

    def put(pitch: float, at: float, long: float, loud: float) -> None:
        for shift in (0.0, 0.07):           # two strings that do not quite agree
            s.add(mix, s.pluck(_hz(pitch + shift), long, (0.6, 0.35, 0.22, 0.12, 0.07), 4.5), int(at * beat * s.rate) % len(mix), loud * 0.6)

    chords = ((3, 7, 10), (3, 7, 10), (8, 12, 15), (3, 7, 10), (3, 7, 10), (5, 9, 12), (-2, 2, 8), (-2, 2, 8))
    for bar, chord in enumerate(chords):
        for k in range(4):
            if k % 2 == 0:
                put(chord[0] - 24 + (7 if k else 0), bar * 4 + k, 0.5, 0.34)
                put(chord[0] - 12 + (7 if k else 0), bar * 4 + k, 0.4, 0.18)
            else:
                for pitch in chord:
                    put(pitch - 12, bar * 4 + k, 0.24, 0.15)
    line = ((0, 15), (0.5, 17), (1, 18), (1.5, 19), (2.5, 27), (3, 19), (4.5, 27), (5, 19), (6.5, 27), (8, 24), (8.5, 27), (9.5, 24), (10, 20), (11, 22), (12, 19), (13.5, 15), (14, 19),
            (16, 15), (16.5, 17), (17, 18), (17.5, 19), (18.5, 27), (19, 19), (20.5, 24), (21, 21), (22, 17), (22.5, 21), (24, 22), (24.5, 26), (25.5, 22), (26, 20), (27, 17), (28, 14), (28.5, 17), (29.5, 20), (30, 22), (31, 14))
    for at, pitch in line:
        put(pitch, at, 0.42, 0.30)
        if at % 1 == 0:
            put(pitch - 12, at, 0.36, 0.14)
    return [math.tanh(1.3 * v) * 0.72 for v in mix]


def charge(s: Synth) -> list[float]:
    """Drums, a gallop in the bass, and a trumpet far away."""
    beat = 60 / 152
    mix = [0.0] * int(32 * beat * s.rate)

    def put(samples: list[float], at: float, loud: float) -> None:
        s.add(mix, samples, int(at * beat * s.rate) % len(mix), loud)

    drum = s.render(0.30, lambda t: math.sin(math.tau * (62 * t + 3 * (1 - math.exp(-t * 26)))) * math.exp(-t * 12))
    snare = s.noise(0.10, 0.35, lambda t: 0.6 * math.exp(-t * 38), 101)
    roots = (0, 0, -4, -2, 0, 0, 5, -5)
    for bar, root in enumerate(roots):
        for k in range(4):
            put(drum, bar * 4 + k, 0.55 if k % 2 == 0 else 0.32)
            for shift, loud in ((0.0, 0.34), (0.5, 0.20), (0.75, 0.26)):
                put(s.pluck(_hz(A2 + root), 0.26, BASS, 9.0), bar * 4 + k + shift, loud)
                put(snare, bar * 4 + k + shift, loud * (1.1 if k % 2 else 0.6))
    for at, pitch, long in ((0, 0, 0.75), (0.75, 0, 0.25), (1, 7, 2), (4, 7, 0.75), (4.75, 5, 0.25), (5, 3, 2), (8, 8, 0.75), (8.75, 7, 0.25), (9, 5, 1), (10, 3, 1), (11, 5, 1), (12, 7, 3), (16, 0, 0.75), (16.75, 0, 0.25), (17, 12, 2), (20, 10, 0.75), (20.75, 8, 0.25), (21, 7, 2), (24, 5, 1), (25, 8, 1), (26, 12, 1.5), (28, 11, 1.5), (30, 7, 1.5)):
        put(s.voice(_hz(pitch), long * beat, (0.5, 0.45, 0.32, 0.2, 0.12), 1.2, 0.03, 1.3, 0.12), at, 0.17)
    return [math.tanh(1.4 * v) * 0.72 for v in mix]


def cave(s: Synth) -> list[float]:
    """Air in the dark, and drops of water."""
    long = 5.0
    mix = s.noise(long + 0.4, 0.985, lambda t: 2.0 + 0.8 * math.sin(math.tau * t / long), 111)
    for at, pitch in ((0.7, 1500), (1.9, 1150), (2.3, 1720), (3.8, 1320)):
        drop = s.render(0.5, lambda t, f=pitch: 0.22 * math.sin(math.tau * (f * t + 260 * t * t)) * math.exp(-t * 26))
        for delay, share in ((0.0, 1.0), (0.16, 0.35), (0.31, 0.14)):
            s.add(mix, drop, int((at + delay) * s.rate), share)
    return [math.tanh(v) * 0.6 for v in _loop(mix, int(0.4 * s.rate))]


def cart(s: Synth) -> list[float]:
    """Iron wheels that go too fast."""
    long = 1.6
    mix = s.noise(long + 0.1, 0.93, lambda t: 2.2 + 0.7 * math.sin(math.tau * t * 10), 121)
    clack = [a + b for a, b in zip(s.noise(0.07, 0.35, lambda t: 1.0 * math.exp(-t * 75), 122), s.render(0.07, lambda t: 0.4 * math.sin(math.tau * 820 * t) * math.exp(-t * 60)))]
    for k in range(4):
        for shift in (0.0, 0.09):
            s.add(mix, clack, int((k * 0.4 + shift) * s.rate), 0.6)
    return [math.tanh(v) * 0.6 for v in _loop(mix, int(0.1 * s.rate))]


def water(s: Synth) -> list[float]:
    """A paddle wheel in a river."""
    long = 4.2
    mix = s.noise(long + 0.2, 0.80, lambda t: 0.45 * (0.35 + 0.65 * max(0.0, math.sin(math.tau * t / 0.7)) ** 2), 131)
    low = s.noise(long + 0.2, 0.97, lambda t: 1.4, 132)
    return [math.tanh(a + b) * 0.6 for a, b in zip(*(_loop(v, int(0.2 * s.rate)) for v in (mix, low)))]


def wind(s: Synth) -> list[float]:
    long = 6.0
    blow = s.noise(long + 0.4, 0.95, lambda t: 2.2 * (0.55 + 0.45 * math.sin(math.tau * t / 3) * math.sin(math.tau * t / 6 + 1)), 141)
    howl = s.render(long + 0.4, lambda t: 0.05 * (0.5 + 0.5 * math.sin(math.tau * t / 3)) * math.sin(math.tau * 330 * t + 9 * math.sin(math.tau * t / 6)))
    return [math.tanh(v) * 0.6 for v in _loop([a + b for a, b in zip(blow, howl)], int(0.4 * s.rate))]
