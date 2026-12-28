"""Composing takes a while. Helper processes do it, so that the picture never has to wait."""
from __future__ import annotations

import atexit
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from ..synth import Synth
from .stations import STATIONS, Song, Station

ALL = {song.key: song for station in STATIONS for song in station.songs}
HEAD = struct.Struct("<3I")


def _layers(song: Song, rate: int, channels: int) -> list[bytes]:
    return [Synth.pack(layer, channels) for layer in song.score(Synth(rate)).layers()]


def compose(folder: Path, rate: int, channels: int, keys: list[str]) -> None:
    """The work of the helper. A song gets its final name when it is complete."""
    for key in keys:
        layers = _layers(ALL[key], rate, channels)
        draft = folder / f"{key}.new"
        draft.write_bytes(HEAD.pack(*map(len, layers)) + b"".join(layers))
        draft.replace(folder / key)


class Broadcast:
    """The songs that are ready so far, beginning with the station that is on."""

    HELPERS = max(1, min(3, (os.cpu_count() or 2) // 3))
    PAUSE = 0.05             # seconds between two looks for a new song
    ARGUMENT = "--radio"     # main.py becomes the helper when it is started with this

    def __init__(self, rate: int, channels: int, first: Station) -> None:
        self.songs: dict[str, list[bytes]] = {}
        self._rate, self._channels = rate, channels
        self._helpers: list[subprocess.Popen] = []
        self._folder: Path | None = None    # through which the songs come, each as one piece; a pipe would need hundreds
        self._is_closed = False
        order = sorted(STATIONS, key=lambda station: station is not first)
        self._keys = [song.key for songs in zip(*(station.songs for station in order)) for song in songs]    # first one from everybody
        atexit.register(self.close)
        threading.Thread(target=self._receive, name="radio", daemon=True).start()

    def close(self) -> None:
        self._is_closed = True
        for helper in self._helpers:
            helper.kill()
            helper.wait()
        if self._folder:
            shutil.rmtree(self._folder, ignore_errors=True)

    def _receive(self) -> None:
        try:
            self._listen()
        except (OSError, struct.error):
            pass
        for key in self._keys:    # whatever the helper did not deliver
            if self._is_closed:
                return
            if key not in self.songs:
                self.songs[key] = _layers(ALL[key], self._rate, self._channels)

    def _listen(self) -> None:
        program = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, str(Path(__file__).resolve().parents[2] / "main.py")]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
        self._folder = Path(tempfile.mkdtemp(prefix="coast-radio-"))
        for i in range(self.HELPERS):
            self._helpers.append(subprocess.Popen([*program, self.ARGUMENT, str(self._folder), str(self._rate), str(self._channels), *self._keys[i::self.HELPERS]],
                                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags))
        is_working = True
        while is_working and not self._is_closed:
            is_working = any(helper.poll() is None for helper in self._helpers)    # before looking, so that nothing is missed
            for key in self._keys:
                if key not in self.songs and (self._folder / key).exists():
                    self.songs[key] = self._fetch(self._folder / key)
            time.sleep(self.PAUSE)
        shutil.rmtree(self._folder, ignore_errors=True)

    @staticmethod
    def _fetch(song: Path) -> list[bytes]:
        data = song.read_bytes()
        song.unlink()
        layers, at = [], HEAD.size
        for length in HEAD.unpack_from(data):
            layers.append(data[at:at + length])
            at += length
        return layers
