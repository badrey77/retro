"""Instruments and noises, made from formulas. Knows nothing about pygame."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

RATE = 44100
TAU = math.tau
LOUDEST = 32000      # of 16 bits


def hertz(pitch: float) -> float:
    return 440 * 2 ** ((pitch - 69) / 12)


def times(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * RATE), dtype=np.float32) / RATE


def shaped(samples: np.ndarray, gain) -> np.ndarray:
    """Send it through a filter; gain says how much of each frequency is left."""
    size = 1 << math.ceil(math.log2(len(samples) + 4096))
    spectrum = np.fft.rfft(samples, size)
    spectrum *= gain(np.fft.rfftfreq(size, 1 / RATE).astype(np.float32))
    return np.fft.irfft(spectrum, size)[:len(samples)].astype(np.float32)


def band(low: float, high: float, steep: int = 2):
    def gain(f):
        f = np.maximum(f, 1.0)
        return 1 / np.sqrt(1 + (low / f) ** (2 * steep)) / np.sqrt(1 + (f / high) ** (2 * steep))
    return gain


def room(dry: np.ndarray, seconds: float, seed: int) -> np.ndarray:
    """What the hall throws back: noise that dies away."""
    rng = np.random.default_rng(seed)
    t = times(seconds)
    tail = rng.standard_normal(len(t)).astype(np.float32) * np.exp(-t * 6.5 / seconds)
    tail[:int(0.012 * RATE)] = 0
    size = 1 << math.ceil(math.log2(len(dry) + len(tail)))
    answer = np.fft.rfft(tail, size) * band(180, 4200, 1)(np.fft.rfftfreq(size, 1 / RATE))
    wet = np.fft.irfft(np.fft.rfft(dry, size) * answer, size)[:len(dry)]
    return (wet / math.sqrt(float(np.sum(tail ** 2)))).astype(np.float32)


def soft_ends(samples: np.ndarray, rise: float = 0.002, fall: float = 0.012) -> np.ndarray:
    a, b = min(len(samples), int(rise * RATE)), min(len(samples), int(fall * RATE))
    samples[:a] *= np.linspace(0, 1, a, dtype=np.float32)
    samples[len(samples) - b:] *= np.linspace(1, 0, b, dtype=np.float32)
    return samples


@lru_cache(maxsize=512)
def string(frequency: float, seconds: float, is_muted: bool = False, dark: float = 0.03) -> np.ndarray:
    """A plucked string: the high harmonics die first."""
    t = times(seconds)
    mix = np.zeros_like(t)
    decay, dark = (13.0, dark + 0.10) if is_muted else (0.75, dark)
    for k in range(1, min(30, int(7000 / frequency)) + 1):
        loud = math.sin(math.pi * k * 0.17) / k * math.exp(-k * dark)
        mix += loud * np.exp(-t * decay * (1 + 0.16 * k)) * np.sin(TAU * frequency * k * (1 + 0.00006 * k * k) * t + k)
    return soft_ends(mix)


# --- the drums ---

def _noise(seconds: float, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).standard_normal(int(seconds * RATE)).astype(np.float32)


def _drop(t: np.ndarray, low: float, bend: float, speed: float) -> np.ndarray:
    """A tone that falls to its pitch, like a skin that was struck."""
    return np.sin(TAU * (low * t + bend / speed * (1 - np.exp(-t * speed))))


def kick() -> np.ndarray:
    t = times(0.42)
    click = shaped(_noise(0.42, 1), band(1800, 6500)) * np.exp(-t * 170) * 0.9
    return np.tanh(1.9 * (_drop(t, 47, 150, 38) * np.exp(-t * 9.5) + click)) * 0.95


def snare(seed: int = 2) -> np.ndarray:
    t = times(0.42)
    wires = shaped(_noise(0.42, seed), band(1100, 9500, 1)) * (np.exp(-t * 17) * 0.62 + np.exp(-t * 90) * 0.5)
    skin = _drop(t, 186, 90, 60) * np.exp(-t * 21) * 0.85 + np.sin(TAU * 331 * t) * np.exp(-t * 30) * 0.3
    return np.tanh(1.7 * (wires + skin)) * 0.80


def tom(low: float, seed: int) -> np.ndarray:
    t = times(0.75)
    skin = _drop(t, low, low * 0.75, 20) * np.exp(-t * 6.5) + 0.35 * np.sin(TAU * low * 1.59 * t) * np.exp(-t * 12)
    stick = shaped(_noise(0.75, seed), band(700, 5000)) * np.exp(-t * 75) * 0.7
    return np.tanh(1.6 * (skin + stick)) * 0.82


def metal(seconds: float, seed: int, low: float, decay: float, shimmer: float) -> np.ndarray:
    """Many tones that do not fit together, and hiss."""
    rng, t = np.random.default_rng(seed), times(seconds)
    ring = np.zeros_like(t)
    for f in rng.uniform(low, 11500, 46):
        ring += np.sin(TAU * f * t + rng.uniform(0, 6)) * np.exp(-t * decay * (0.5 + f / 7000)) * 0.09
    hiss = shaped(_noise(seconds, seed + 1), band(low * 1.5, 13000)) * np.exp(-t * decay * 1.25)
    return soft_ends(ring * shimmer + hiss * 0.42, 0.0006, 0.05)


def hat(is_open: bool) -> np.ndarray:
    return metal(0.75, 21, 5200, 6.0, 1.0) * 0.62 if is_open else metal(0.14, 23, 5600, 42.0, 0.9) * 0.72


def stereo(samples: np.ndarray, pan: float) -> np.ndarray:
    angle = (pan + 1) * math.pi / 4
    return np.stack((samples * math.cos(angle), samples * math.sin(angle)), 1) * math.sqrt(2)


def pack(mix: np.ndarray) -> np.ndarray:
    """16 bits for the sound card."""
    return np.ascontiguousarray((np.clip(mix, -1, 1) * LOUDEST).astype(np.int16))
