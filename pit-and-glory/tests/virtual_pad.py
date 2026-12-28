"""A gamepad without hardware: SDL lets a program plug one in, and it sends the same events as a real one."""
import ctypes
import os

# A test window never has the focus, and without it SDL ignores controllers.
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")

import pygame


class VirtualPad:
    AXES, BUTTONS = 6, 15    # left stick, right stick, triggers

    def __init__(self) -> None:
        self._sdl = ctypes.CDLL(os.path.join(os.path.dirname(pygame.__file__), "SDL2.dll"))
        self._sdl.SDL_JoystickOpen.restype = ctypes.c_void_p
        self._sdl.SDL_JoystickSetVirtualAxis.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_int16)
        self._sdl.SDL_JoystickSetVirtualButton.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_uint8)
        self._index = self._sdl.SDL_JoystickAttachVirtual(1, self.AXES, self.BUTTONS, 0)
        self._stick = self._sdl.SDL_JoystickOpen(self._index)
        for trigger in (4, 5):
            self.axis(trigger, -1)    # not pulled

    def axis(self, axis: int, value: float) -> None:
        self._sdl.SDL_JoystickSetVirtualAxis(self._stick, axis, int(value * 32767))

    def button(self, button: int, is_down: bool) -> None:
        self._sdl.SDL_JoystickSetVirtualButton(self._stick, button, is_down)

    def unplug(self) -> None:
        self._sdl.SDL_JoystickDetachVirtual(self._index)
