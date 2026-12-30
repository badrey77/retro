"""Short sounds and the tunes. Silent when the machine has no audio device."""
from __future__ import annotations

import threading

import numpy as np
import pygame

from . import synth
from .music import TUNES, render
from .synth import RATE, TAU, band, shaped, soft_ends, times


def _slide(a: float, b: float, seconds: float, fall: float = 6.0, rough: float = 0.0) -> np.ndarray:
    """A tone from one pitch to another."""
    t = times(seconds)
    f = a * (b / a) ** (t / seconds)
    phase = np.cumsum(f) * TAU / RATE
    return soft_ends((np.sin(phase) + rough * np.sign(np.sin(phase))) * np.exp(-t * fall) * 0.6)


def _hiss(seconds: float, low: float, high: float, fall: float, seed: int = 1) -> np.ndarray:
    noise = np.random.default_rng(seed).standard_normal(int(seconds * RATE)).astype(np.float32)
    return soft_ends(shaped(noise, band(low, high)) * np.exp(-times(seconds) * fall))


def _tones(pitches, gap: float, seconds: float = 0.35, fall: float = 9.0) -> np.ndarray:
    out = np.zeros(int((gap * len(pitches) + seconds) * RATE), np.float32)
    for i, p in enumerate(pitches):
        t, at = times(seconds), int(i * gap * RATE)
        out[at:at + len(t)] += soft_ends((np.sin(TAU * synth.hertz(p) * t) + 0.3 * np.sin(TAU * 2 * synth.hertz(p) * t)) * np.exp(-t * fall)) * 0.42
    return out


def _roar(low: float, seconds: float, seed: int) -> np.ndarray:
    """Air, torn by a very low voice."""
    t = times(seconds)
    bend = low * (1 + 0.5 * np.sin(np.pi * np.minimum(1, t / seconds * 1.4)))
    phase = np.cumsum(bend * (1 + 0.05 * np.sin(TAU * 27 * t))) * TAU / RATE
    throat = sum(np.sin(k * phase) / k ** 0.6 for k in range(1, 16))
    breath = np.random.default_rng(seed).standard_normal(len(t)).astype(np.float32) * (0.6 + 0.4 * np.sin(phase))
    mix = shaped((throat * 0.35 + breath * 0.8).astype(np.float32), band(70, 1500, 1)) * np.sin(np.pi * np.minimum(1, t / seconds)) ** 0.6
    return soft_ends(np.tanh(mix * 1.6) * 0.8, 0.02, 0.15)


def _chatter(pitch: float, count: int) -> np.ndarray:
    """What monkeys say."""
    return np.concatenate([_slide(pitch * (1 + 0.12 * (i % 2)), pitch * 1.5, 0.085, 5, 0.25) for i in range(count)])


def _sounds() -> dict[str, np.ndarray]:
    click = _hiss(0.05, 900, 5000, 90)
    found = {f"banana{i}": _tones((76 + p,), 0, 0.22, 16) * 0.8 for i, p in enumerate((0, 2, 4, 7, 9, 12, 14, 16))}
    return found | {
        "gold": _tones((72, 76, 79, 84, 88, 91), 0.07, 0.6, 5), "heart": _tones((72, 79, 84), 0.09), "heal": _tones((72, 79, 84), 0.09),
        "jump": _slide(260, 620, 0.16, 9), "double": _slide(420, 980, 0.18, 9), "land": _hiss(0.12, 80, 700, 34) * 1.1,
        "spin": _hiss(0.34, 500, 3500, 8) * 0.8, "grab": _hiss(0.12, 300, 2400, 30), "spring": _slide(170, 900, 0.38, 5, 0.15),
        "crack": _hiss(0.3, 300, 3000, 14, 3), "shatter": _hiss(0.45, 2500, 11000, 9, 4) * 1.4, "growl": _roar(95, 0.5, 5) * 0.6,
        "beat": np.concatenate([_slide(700, 180, 0.17, 6, 0.3), _slide(300, 90, 0.10, 14)]), "hurt": _chatter(640, 3), "lost": _tones((64, 60, 57, 52), 0.14, 0.5, 6),
        "checkpoint": _tones((67, 72, 76, 79), 0.08, 0.5, 6), "roar": _roar(52, 1.7, 6), "caught": _roar(70, 0.8, 7), "splash": _hiss(0.7, 200, 2600, 6, 8) * 1.3,
        "done": np.concatenate([_tones((72, 72, 72, 76, 79, 84), 0.12, 0.8, 4), _chatter(720, 5)]), "move": click, "confirm": _tones((76, 83), 0.06, 0.2, 14), "back": _tones((71, 64), 0.06, 0.2, 14)}


class Audio:
    MUSIC, FADE = 0.42, 600
    LOUD = {"land": 0.35, "jump": 0.35, "double": 0.4, "spin": 0.5, "roar": 1.0, "caught": 1.0, "gold": 0.8, "done": 0.8, "move": 0.4}

    def __init__(self) -> None:
        self.is_on = self.is_muted = False
        self._tunes: dict[str, pygame.mixer.Sound] = {}
        self._wanted = self._playing = ""
        self._run = 0                             # bananas in quick succession climb the scale
        self._since_banana = 9.0
        self._is_closed = False
        try:
            pygame.mixer.init(RATE, -16, 2, 512)
            self.is_on = pygame.mixer.get_init() == (RATE, -16, 2)
        except pygame.error:
            pass
        if not self.is_on:
            return
        pygame.mixer.set_num_channels(24)
        pygame.mixer.set_reserved(2)
        self._sounds = {name: pygame.mixer.Sound(buffer=synth.pack(synth.stereo(s / max(1.0, np.abs(s).max() / 0.9), 0)).tobytes()) for name, s in _sounds().items()}
        self._channel = 0
        threading.Thread(target=self._record, daemon=True).start()

    def _record(self) -> None:
        """All tunes in the background, the one that is wanted first."""
        left = list(TUNES)
        while left and not self._is_closed:
            name = self._wanted if self._wanted in left else left[0]
            left.remove(name)
            data = synth.pack(render(name)).tobytes()
            if not self._is_closed:
                self._tunes[name] = pygame.mixer.Sound(buffer=data)

    @property
    def progress(self) -> float:
        """How much of the music is recorded, from 0 to 1."""
        return len(self._tunes) / len(TUNES) if self.is_on else 1.0

    def music(self, name: str) -> None:
        self._wanted = name

    def update(self, dt: float) -> None:
        self._since_banana += dt
        if self.is_on and self._wanted != self._playing and (not self._wanted or self._wanted in self._tunes):
            pygame.mixer.Channel(self._channel).fadeout(self.FADE)
            self._channel = 1 - self._channel
            channel = pygame.mixer.Channel(self._channel)
            channel.stop()
            if self._wanted:
                channel.play(self._tunes[self._wanted], loops=-1, fade_ms=self.FADE // 2)
                channel.set_volume(0.0 if self.is_muted else self.MUSIC)
            self._playing = self._wanted

    def play(self, name: str) -> None:
        if name == "banana":
            self._run = min(7, self._run + 1) if self._since_banana < 0.8 else 0
            self._since_banana = 0.0
            name = f"banana{self._run}"
        if not self.is_on or self.is_muted or name not in self._sounds:
            return
        channel = pygame.mixer.find_channel(True)
        channel.play(self._sounds[name])
        channel.set_volume(self.LOUD.get(name, 0.6))

    def toggle_mute(self) -> None:
        self.is_muted = not self.is_muted
        if self.is_on:
            pygame.mixer.Channel(self._channel).set_volume(0.0 if self.is_muted else self.MUSIC)

    def close(self) -> None:
        self._is_closed = True
        if self.is_on:
            pygame.mixer.quit()
