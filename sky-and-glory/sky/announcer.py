"""A voice over the radio. The speech comes from Windows itself; where there is none, the game stays with its texts."""
from __future__ import annotations

import ctypes
import re
import sys
import tempfile
import threading
import uuid
import wave
from array import array
from pathlib import Path
from queue import Queue

import pygame

from .history import PLANES, Mission
from .synth import Synth

ACCOMPLISHED, FAILED = "Mission accomplished!", "Mission failed."
DONE, MISSED = "Objective complete.", "Objective failed."
AMMUNITION = {"low": "Ammunition low!", "out": "Out of ammunition!", "bomb": "All bombs gone.", "rocket": "All rockets gone."}
WELCOME = "Welcome back. Guns are loaded."
ALWAYS = ACCOMPLISHED, FAILED, DONE, MISSED, WELCOME, *AMMUNITION.values()
DIGITS = "zero one two three four five six seven eight nine".split()


def spoken_name(key: str) -> str:
    """The name of an aircraft the way it is said."""
    name = PLANES[key].name.split(" ", 1)[1] if not PLANES[key].name.startswith("Focke") else "Focke Wulf " + PLANES[key].name.split(" ", 2)[2]
    for roman, number in (("XIV", "14"), ("VB", "5 B"), ("IIC", "2 C"), ("IX", "9"), ("IB", "1 B"), ("II", "2"), ("V", "5"), ("I", "1")):
        name = re.sub(rf"\bMk {roman}\b", f"mark {number}", name)
    if not name.startswith("Focke"):
        name = name.replace("Bf 109", "B F one-oh-nine").replace("Bf 110", "B F one-ten").replace("Me 262", "M E two-six-two")
    return name.replace("190", "one-ninety")


def opening(mission: Mission) -> str:
    return f"Mission {DIGITS[mission.number]}. {mission.title}. Start!"


def reward_line(mission: Mission) -> str:
    return f"New aircraft: {spoken_name(mission.reward)}."


class _Guid(ctypes.Structure):
    _fields_ = [("bytes", ctypes.c_ubyte * 16)]

    def __init__(self, text: str) -> None:
        super().__init__((ctypes.c_ubyte * 16)(*uuid.UUID(text).bytes_le))


class _WaveFormat(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("tag", ctypes.c_ushort), ("channels", ctypes.c_ushort), ("rate", ctypes.c_uint), ("bytes_per_second", ctypes.c_uint),
                ("block", ctypes.c_ushort), ("bits", ctypes.c_ushort), ("extra", ctypes.c_ushort)]


class _WindowsVoice:
    """The speech interface of Windows (SAPI 5), writing into sound files."""

    VOICE = "96749377-3391-11D2-9EE3-00C04F797396", "6C44DF74-72B9-4992-A1EC-EF996E0422D4"
    STREAM = "715D9C59-4442-11D2-9605-00C04F8EE628", "12E3CCA9-7518-44C5-A5E7-BA5A79CB929E"
    WAVE = "C31ADBAE-527F-4FF5-A230-F62BB61FF70C"
    RELEASE, SET_OUTPUT, SPEAK, BIND_TO_FILE, CLOSE = 2, 13, 20, 17, 18    # places in the tables of functions
    IS_XML, CREATE = 8, 3
    MANNERS = ('<voice required="Language=409;Gender=Male">', '<voice required="Language=9">')

    def __init__(self, rate: int) -> None:
        self._ole = ctypes.windll.ole32
        self._ole.CoInitializeEx(None, 0)
        self._rate = rate
        self._voice = self._create(self.VOICE)

    def _create(self, ids: tuple[str, str]) -> ctypes.c_void_p:
        thing = ctypes.c_void_p()
        kind, interface = _Guid(ids[0]), _Guid(ids[1])
        if self._ole.CoCreateInstance(ctypes.byref(kind), None, 1, ctypes.byref(interface), ctypes.byref(thing)) < 0 or not thing:
            raise OSError("no speech on this machine")
        return thing

    @staticmethod
    def _call(thing: ctypes.c_void_p, place: int, *arguments) -> int:
        table = ctypes.cast(thing, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        kinds = [type(a) if isinstance(a, ctypes._SimpleCData) else ctypes.c_void_p for a in arguments]
        return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *kinds)(table[place])(thing, *arguments)

    def write(self, text: str, path: Path) -> None:
        text = text.replace("&", "and").replace("<", "")
        for manner in self.MANNERS:
            stream = self._create(self.STREAM)
            try:
                form = _WaveFormat(1, 1, self._rate, self._rate * 2, 2, 16, 0)
                kind = _Guid(self.WAVE)
                if self._call(stream, self.BIND_TO_FILE, ctypes.c_wchar_p(str(path)), ctypes.c_int(self.CREATE), ctypes.addressof(kind), ctypes.addressof(form), ctypes.c_ulonglong(0)) < 0:
                    raise OSError("cannot write the speech")
                self._call(self._voice, self.SET_OUTPUT, stream, ctypes.c_int(1))
                result = self._call(self._voice, self.SPEAK, ctypes.c_wchar_p(f'{manner}<rate absspeed="1"/>{text}</voice>'), ctypes.c_ulong(self.IS_XML), ctypes.c_void_p())
                self._call(self._voice, self.SET_OUTPUT, ctypes.c_void_p(), ctypes.c_int(1))
                self._call(stream, self.CLOSE)
            finally:
                self._call(stream, self.RELEASE)
            if result >= 0:
                return
        raise OSError("no English voice")


def over_the_radio(samples: list[float], rate: int) -> list[float]:
    """Thin and a little hoarse, with a click and hiss at both ends."""
    low = high = before = 0.0
    voice = []
    for v in samples:
        low += (v - low) * 0.55                  # nothing above the voice
        high = 0.90 * (high + low - before)      # and nothing below it
        before = low
        voice.append(max(-0.85, min(0.85, high * 3.4)) * 0.8)
    hiss = Synth(rate).noise(0.11, 0.35, lambda t: 0.14, 21)
    return hiss + voice + hiss


class Announcer:
    """Texts are turned into sounds by a thread, so that the game never waits."""

    RATE = 22050
    LATEST = 6.0      # seconds after which a line comes too late

    def __init__(self, is_on: bool) -> None:
        self._sounds: dict[str, bytes] = {}
        self._asked: set[str] = set()
        self._jobs: Queue = Queue()
        self._waiting: list[list] = []       # text, seconds until it is too late
        self._playing: dict[str, pygame.mixer.Sound] = {}
        self._channel = pygame.mixer.Channel(9) if is_on else None
        self.is_muted = False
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
            voice = _WindowsVoice(self.RATE)
            while (text := self._jobs.get()) is not None:
                with tempfile.TemporaryDirectory(prefix="sky-and-glory-", ignore_cleanup_errors=True) as folder:    # gone at once
                    path = Path(folder) / "line.wav"
                    voice.write(text, path)
                    with wave.open(str(path)) as file:
                        data = array("h", file.readframes(file.getnframes()))
                self._sounds[text] = Synth.pack(over_the_radio([v / 32768 for v in data], self.RATE), pygame.mixer.get_init()[2])
        except (OSError, ValueError, wave.Error, AttributeError, TypeError, pygame.error):
            self.works = False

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
        if self.works:
            self._jobs.put(None)
            self._thread.join(2.0)
