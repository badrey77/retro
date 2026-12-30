"""The sound card: the record, the drums of the player, and the clock everything follows."""
from __future__ import annotations

import io
import threading
import time
import wave
from enum import Enum, auto

import numpy as np
import pygame

from . import synth
from .game import SONGS, Lane, Song, Stroke, drum_part
from .record import Recording, with_drums


class Cue(Enum):
    MOVE = auto()
    CONFIRM = auto()
    BACK = auto()


class Studio:
    """Records the songs in the background, the one that is wanted first."""

    def __init__(self) -> None:
        self._mixes: dict[str, np.ndarray] = {}
        self._wanted: list[Song] = []
        self._change = threading.Condition()
        self._is_working = self._is_open = False
        self._slow = ""                 # of the slower versions, only the last one is kept: they are big

    def start(self) -> None:
        with self._change:
            self._wanted, self._is_open = [*reversed(SONGS), *self._wanted], True
            self._go_on()

    def _go_on(self) -> None:
        if self._is_open and not self._is_working:
            self._is_working = True
            threading.Thread(target=self._work, daemon=True).start()

    def _work(self) -> None:
        while True:
            with self._change:
                song = next((s for s in reversed(self._wanted) if s.key not in self._mixes), None)
                self._wanted = [s for s in self._wanted if s.key not in self._mixes]
                if not song:
                    self._is_working = False
                    return
            mix = Recording(song).mix()
            with self._change:
                self._mixes[song.key] = synth.pack(mix)       # half as big
                self._forget()
                self._change.notify_all()

    def want(self, song: Song) -> None:
        with self._change:
            if "@" in song.key:
                self._slow = song.key
                self._wanted = [s for s in self._wanted if "@" not in s.key]
                self._forget()
            if song.key not in self._mixes:
                self._wanted.append(song)
                self._go_on()

    def _forget(self) -> None:
        self._mixes = {key: mix for key, mix in self._mixes.items() if "@" not in key or key == self._slow}

    def end_training(self) -> None:
        """Single parts are recorded quickly, and need not be kept."""
        with self._change:
            self._wanted = [s for s in self._wanted if "#" not in s.key]
            self._mixes = {key: mix for key, mix in self._mixes.items() if "#" not in key}

    def get(self, song: Song) -> np.ndarray | None:
        with self._change:
            mix = self._mixes.get(song.key)
        return None if mix is None else mix.astype(np.float32) / synth.LOUDEST

    def has(self, song: Song) -> bool:
        with self._change:
            return song.key in self._mixes


class Audio:
    """Silent when the machine has no audio device; the clock runs all the same."""

    BAND, DRUMS = 0.85, 0.62

    def __init__(self) -> None:
        self.is_on = self._is_muted = False
        self.studio = Studio()
        self._time, self._last, self._is_running, self._has_record = 0.0, time.perf_counter(), False, False
        try:
            pygame.mixer.init(synth.RATE, -16, 2, 256)       # a small buffer: the drums must answer at once
            self.is_on = pygame.mixer.get_init() == (synth.RATE, -16, 2)
        except pygame.error:
            pass
        if not self.is_on:
            return
        pygame.mixer.set_num_channels(32)
        self._drums = {key: self._sound(synth.stereo(samples, synth.PAN[key])) for key, samples in synth.drum_kit().items()}
        t = synth.times(0.14)
        self._cues = {Cue.MOVE: self._drums["+"], Cue.CONFIRM: self._drums["s"], Cue.BACK: self._drums["h"]}
        self._error = self._sound(synth.stereo(np.sin(synth.TAU * 130 * t) * np.exp(-t * 30) * 0.5, 0))
        self._hat_channel = pygame.mixer.Channel(31)          # closing the hi-hat silences the open one
        pygame.mixer.set_reserved(0)
        self.studio.start()

    @staticmethod
    def _sound(samples: np.ndarray) -> pygame.mixer.Sound:
        return pygame.mixer.Sound(buffer=synth.pack(samples).tobytes())

    # --- short sounds ---

    def _play(self, sound: pygame.mixer.Sound, loud: float) -> None:
        channel = pygame.mixer.find_channel(True)
        channel.set_volume(loud)
        channel.play(sound)
        channel.set_volume(loud)

    def drum(self, lane: Lane, is_open: bool = False, loud: float = 1.0) -> None:
        if not self.is_on or self._is_muted:
            return
        if lane.letter == "h":
            self._hat_channel.play(self._drums["H" if is_open else "h"])
            self._hat_channel.set_volume(self.DRUMS * loud)
        else:
            self._play(self._drums[lane.letter], self.DRUMS * loud)

    def play(self, cue: Cue) -> None:
        if self.is_on and not self._is_muted:
            self._play(self._cues[cue], 0.35)

    def sticks(self) -> None:
        if self.is_on and not self._is_muted:
            self._play(self._drums["+"], 0.8)

    # --- the record ---

    def is_recorded(self, song: Song) -> bool:
        return not self.is_on or self.studio.has(song)

    def start(self, song: Song | None, for_player: list[Stroke] = ()) -> None:
        """Play a song from the beginning. The strokes of the player are left out of it."""
        self.stop()
        self._time, self._last, self._is_running = 0.0, time.perf_counter(), True
        mix = self.studio.get(song) if self.is_on and song else None
        if mix is None:
            return
        theirs = {(s.step, s.drum) for s in for_player}
        rest = [s for s in drum_part(song) if (s.step, s.drum) not in theirs]
        data = io.BytesIO()
        with wave.open(data, "wb") as file:
            file.setnchannels(2)
            file.setsampwidth(2)
            file.setframerate(synth.RATE)
            file.writeframes(synth.pack(with_drums(mix, rest, 0.45 if theirs else 0.6)).tobytes())
        data.seek(0)
        pygame.mixer.music.load(data, "wav")
        pygame.mixer.music.set_volume(0.0 if self._is_muted else self.BAND)
        pygame.mixer.music.play()
        self._has_record, self._last = True, time.perf_counter()

    def stop(self) -> None:
        if self._has_record:
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()
        self._is_running = self._has_record = False

    def pause(self, is_paused: bool) -> None:
        self._advance()
        self._is_running = not is_paused
        if self._has_record:
            (pygame.mixer.music.pause if is_paused else pygame.mixer.music.unpause)()

    def fade(self) -> None:
        if self._has_record:
            pygame.mixer.music.fadeout(900)

    @property
    def time(self) -> float:
        """Seconds since the song began. Runs evenly, and never away from what the sound card has played."""
        self._advance()
        return self._time

    def _advance(self) -> None:
        now = time.perf_counter()
        passed, self._last = now - self._last, now
        if not self._is_running:
            return
        self._time += passed
        if self._has_record and pygame.mixer.music.get_busy():
            error = pygame.mixer.music.get_pos() / 1000 - self._time
            self._time += error if abs(error) > 0.15 else error * min(1.0, passed * 3)

    def toggle_mute(self) -> None:
        self._is_muted = not self._is_muted
        if self.is_on:
            pygame.mixer.music.set_volume(0.0 if self._is_muted else self.BAND)

    def close(self) -> None:
        if self.is_on:
            self.stop()
            pygame.mixer.quit()
