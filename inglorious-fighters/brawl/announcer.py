"""The voice of the referee. The speech comes from Windows itself; where there is none, the game stays with its texts."""
from __future__ import annotations

import math
import sys
import tempfile
import threading
import time
import wave
from array import array
from pathlib import Path
from queue import Empty, Queue

import pygame

from .speech import STOP, start_helper, stop_helper
from .synth import Synth

NUMBERS = "One", "Two", "Three", "Four", "Five"
ROUNDS = tuple(f"Round {number}!" for number in NUMBERS)
FIGHT, KNOCKOUT, OUT, TIME, DRAW = "Fight!", "K. O.!", "Ring out!", "Time over!", "Draw!"
ALWAYS = *ROUNDS, "Final round!", FIGHT, KNOCKOUT, OUT, TIME, DRAW


def through_the_hall(samples: list[float], rate: int) -> list[float]:
    """Loud, with two echoes."""
    loud = [math.tanh(v * 2.6) * 0.75 for v in samples] + [0.0] * int(rate * 0.35)
    for delay, share in ((0.09, 0.30), (0.17, 0.16)):
        shift = int(delay * rate)
        loud = [v + (loud[i - shift] * share if i >= shift else 0.0) for i, v in enumerate(loud)]
    return loud


class Announcer:
    """Texts are turned into sounds by a thread, so that the game never waits."""

    RATE = 22050
    TRIES, PATIENCE = 4, 20      # starts of the helper, seconds for each
    LATEST = 1.2      # seconds after which a line comes too late

    def __init__(self, is_on: bool) -> None:
        self._sounds: dict[str, bytes] = {}
        self._asked: set[str] = set()
        self._jobs: Queue = Queue()
        self._waiting: list[list] = []       # text, seconds until it is too late
        self._playing: dict[str, pygame.mixer.Sound] = {}
        self._channel = pygame.mixer.Channel(0) if is_on else None
        self._is_closing = threading.Event()
        self.is_muted = False
        self._thread: threading.Thread | None = None
        self.works = is_on and sys.platform == "win32"
        if self.works:
            self._thread = threading.Thread(target=self._work, daemon=True)
            self._thread.start()
            self.prepare(*ALWAYS)

    def prepare(self, *texts: str) -> None:
        for text in texts:
            if self.works and text not in self._asked:
                self._asked.add(text)
                self._jobs.put(text)

    def _work(self) -> None:
        try:
            while (text := self._jobs.get()) is not None:
                texts = [text]
                time.sleep(0.05)
                try:
                    while (text := self._jobs.get_nowait()) is not None:
                        texts.append(text)
                    return
                except Empty:
                    self._make(texts)
        except (OSError, ValueError, wave.Error, TypeError, pygame.error):
            self.works = False

    def _make(self, texts: list[str]) -> None:
        """Whatever is missing after a crash of the speech engine is tried again."""
        missing = dict(enumerate(texts))
        with tempfile.TemporaryDirectory(prefix="inglorious-", ignore_cleanup_errors=True) as name:      # gone at once
            for _ in range(self.TRIES):
                helper, end = start_helper(Path(name), self.RATE, missing), time.monotonic() + self.PATIENCE
                try:
                    is_running = True
                    while is_running and missing:
                        is_running = helper.poll() is None and time.monotonic() < end and not self._is_closing.is_set()
                        for number in [n for n in missing if (Path(name) / f"{n}.wav").exists()]:
                            self._load(missing.pop(number), Path(name) / f"{number}.wav")
                        self._is_closing.wait(0.02)
                finally:
                    stop_helper(helper, Path(name))
                    (Path(name) / STOP).unlink(missing_ok=True)
                if not missing or self._is_closing.is_set():
                    return
        raise OSError("no speech")

    def _load(self, text: str, path: Path) -> None:
        with wave.open(str(path)) as file:
            data = array("h", file.readframes(file.getnframes()))
        self._sounds[text] = Synth.pack(through_the_hall([v / 32768 for v in data], self.RATE), pygame.mixer.get_init()[2])

    def is_ready(self, text: str) -> bool:
        return text in self._sounds

    def say(self, *texts: str) -> None:
        """Speak one after the other, after what is being said."""
        if self.works:
            self.prepare(*texts)
            self._waiting += [[text, self.LATEST + 3 * i] for i, text in enumerate(texts)]

    def hush(self) -> None:
        self._waiting.clear()
        if self._channel:
            self._channel.stop()

    def update(self, dt: float) -> None:
        if not self._channel or not self._waiting or self._channel.get_busy():
            return
        text = self._waiting[0][0]
        if text in self._sounds:
            self._waiting.pop(0)
            if not self.is_muted:
                if text not in self._playing:
                    self._playing[text] = pygame.mixer.Sound(buffer=self._sounds[text])
                self._channel.set_volume(1.0)
                self._channel.play(self._playing[text])
            return
        for line in self._waiting:
            line[1] -= dt
        self._waiting = [line for line in self._waiting if line[1] > 0]

    def close(self) -> None:
        self._is_closing.set()
        if self._thread:
            self._jobs.put(None)
            self._thread.join(2.0)
