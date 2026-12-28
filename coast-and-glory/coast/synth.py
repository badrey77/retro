"""Turns formulas into sound, so the game ships without asset files. Knows nothing about pygame."""
from __future__ import annotations

import math
from array import array
from random import Random
from typing import Callable

Wave = Callable[[float], float]


class Synth:
    """Everything it returns is a list of samples between -1 and 1."""

    def __init__(self, rate: int) -> None:
        self.rate = rate

    def render(self, seconds: float, wave: Wave) -> list[float]:
        return [wave(i / self.rate) for i in range(int(seconds * self.rate))]

    def tone(self, frequency: float, seconds: float, loudness: float = 0.35) -> list[float]:
        return self.render(seconds, lambda t: loudness * math.sin(math.tau * frequency * t)
                           * min(1, t * 200) * (1 - t / seconds))

    def sweep(self, start: float, end: float, seconds: float, loudness: float = 0.35) -> list[float]:
        def wave(t: float) -> float:
            phase = math.tau * (start * t + (end - start) * t * t / (2 * seconds))
            return loudness * math.sin(phase) * min(1, t * 200) * (1 - t / seconds)

        return self.render(seconds, wave)

    def noise(self, seconds: float, smoothing: float, envelope: Wave, seed: int = 1) -> list[float]:
        """Hiss for a smoothing near 0, rumble near 1."""
        rng, level, samples = Random(seed), 0.0, []
        for i in range(int(seconds * self.rate)):
            level += (rng.uniform(-1, 1) - level) * (1 - smoothing)
            samples.append(level * envelope(i / self.rate))
        return samples

    def pluck(self, frequency: float, seconds: float, harmonics: tuple[float, ...], decay: float,
              attack: float = 0.004) -> list[float]:
        """A note of an instrument: the harmonics give its colour, decay how quickly it fades."""
        size = 1024
        table = [sum(h * math.sin(math.tau * (n + 1) * i / size) for n, h in enumerate(harmonics))
                 for i in range(size)]
        step, count = frequency * size / self.rate, int(seconds * self.rate)
        rise, fall = max(1, int(attack * self.rate)), max(1, int(0.02 * self.rate))
        fade = math.exp(-decay / self.rate)
        samples, level = [], 1.0
        for i in range(count):
            samples.append(table[int(i * step) % size] * level * min(1.0, i / rise, (count - i) / fall))
            level *= fade
        return samples

    def voice(self, frequency: float, seconds: float, harmonics: tuple[float, ...], decay: float, attack: float, drive: float, vibrato: float) -> list[float]:
        """Like pluck, but it can also be overdriven and tremble."""
        size = 1024
        table = [sum(h * math.sin(math.tau * (n + 1) * i / size) for n, h in enumerate(harmonics)) for i in range(size)]
        if drive:
            table = [math.tanh(drive * value) for value in table]
        step, count = frequency * size / self.rate, int(seconds * self.rate)
        rise, fall = max(1, int(attack * self.rate)), max(1, min(count // 3, int(0.03 * self.rate)))
        fade, turn = math.exp(-decay / self.rate), math.tau * 5.4 / self.rate
        samples, level, at = [], 1.0, 0.0
        for i in range(count):
            samples.append(table[int(at) % size] * level * min(1.0, i / rise, (count - i) / fall))
            level *= fade
            at += step * (1 + vibrato * 0.0595 * min(1.0, i / 5000) * math.sin(turn * i)) if vibrato else step
        return samples

    def melody(self, notes: tuple[tuple[float, float, float], ...], harmonics: tuple[float, ...],
               loudness: float, decay: float = 4.0) -> list[float]:
        """Notes given as (start, semitones above A4, length)."""
        mix = [0.0] * int(max(start + length for start, _, length in notes) * self.rate + 1)
        for start, pitch, length in notes:
            self.add(mix, self.pluck(440 * 2 ** (pitch / 12), length, harmonics, decay), int(start * self.rate), loudness)
        return mix

    @staticmethod
    def add(mix: list[float], samples: list[float], at: int, loudness: float) -> None:
        """Mix in some samples; what sticks out at the end wraps to the start, which makes loops seamless."""
        room = len(mix) - at
        for start, part in ((at, samples[:room]), (0, samples[room:])):
            mix[start:start + len(part)] = [a + b * loudness for a, b in zip(mix[start:start + len(part)], part)]

    @staticmethod
    def pack(samples: list[float], channels: int = 1) -> bytes:
        """16-bit data for the sound card. In slices, so that other threads get their turn."""
        data = bytearray()
        for start in range(0, len(samples), 4000):
            values = [int(max(-1.0, min(1.0, s)) * 32000) for s in samples[start:start + 4000]]
            if channels > 1:
                values = [v for v in values for _ in range(channels)]
            data += array("h", values).tobytes()
        return bytes(data)
