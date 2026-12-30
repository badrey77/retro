"""Speech from Windows, in a process of its own: its engine sometimes crashes, and must not take the game with it."""
from __future__ import annotations

import ctypes
import subprocess
import sys
import uuid
from pathlib import Path

FLAG = "--speak"
STOP = "stop"      # a file of this name in the folder ends the helper after the current line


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
                result = self._call(self._voice, self.SPEAK, ctypes.c_wchar_p(f'{manner}<rate absspeed="0"/>{text}</voice>'), ctypes.c_ulong(self.IS_XML), ctypes.c_void_p())
                self._call(self._voice, self.SET_OUTPUT, ctypes.c_void_p(), ctypes.c_int(1))
                self._call(stream, self.CLOSE)
            finally:
                self._call(stream, self.RELEASE)
            if result >= 0:
                return
        raise OSError("no English voice")


def start_helper(folder: Path, rate: int, texts: dict[int, str]) -> subprocess.Popen:
    """The game itself, started again with other arguments. It writes 0.wav, 1.wav, ... into the folder."""
    program = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, str(Path(__file__).resolve().parents[1] / "main.py")]
    lines = [part for number, text in texts.items() for part in (str(number), text)]
    return subprocess.Popen([*program, FLAG, str(folder), str(rate), *lines], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def stop_helper(helper: subprocess.Popen, folder: Path) -> None:
    """Politely first: what was started may itself have started the process that does the work."""
    try:
        (folder / STOP).touch()
        helper.wait(1.5)
    except (OSError, subprocess.TimeoutExpired):
        helper.kill()
        helper.wait()


def run_helper(arguments: list[str]) -> int:
    """What the helper does. A file gets its name only when it is complete."""
    ctypes.windll.kernel32.SetErrorMode(3)       # no message box if the engine crashes
    folder, rate, *lines = arguments
    try:
        voice = _WindowsVoice(int(rate))
        for number, text in zip(lines[::2], lines[1::2]):
            if (Path(folder) / STOP).exists():
                break
            part = Path(folder) / f"{number}.part"
            voice.write(text, part)
            part.rename(part.with_suffix(".wav"))
    except (OSError, ValueError):
        return 1
    return 0
