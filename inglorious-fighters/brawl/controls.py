"""From keys and sticks to what a fighter wants. Keys count by their place, so they also fit on other keyboards."""
from __future__ import annotations

import ctypes
import sys
from dataclasses import dataclass

import pygame
from pygame import KSCAN_DOWN, KSCAN_LEFT, KSCAN_RIGHT, KSCAN_UP

from .fight import Command, Fighter
from .gamepad import A, B, DOWN, LB, LEFT, RB, RIGHT, UP, X, Y, Gamepads
from .view.stage import Eye

WORLD_UP = pygame.Vector3(0, 1, 0)


@dataclass(frozen=True)
class Layout:
    """Several keys may do the same."""
    left: tuple[int, ...]
    right: tuple[int, ...]
    up: tuple[int, ...]
    down: tuple[int, ...]
    punch: tuple[int, ...]
    kick: tuple[int, ...]
    guard: tuple[int, ...]


ALONE = Layout((KSCAN_LEFT,), (KSCAN_RIGHT,), (KSCAN_UP,), (KSCAN_DOWN,), (pygame.KSCAN_S,), (pygame.KSCAN_D,), (pygame.KSCAN_A,))
FIRST = Layout((pygame.KSCAN_A,), (pygame.KSCAN_D,), (pygame.KSCAN_W,), (pygame.KSCAN_S,), (pygame.KSCAN_G,), (pygame.KSCAN_H,), (pygame.KSCAN_F,))
SECOND = Layout((KSCAN_LEFT,), (KSCAN_RIGHT,), (KSCAN_UP,), (KSCAN_DOWN,), (pygame.KSCAN_O, pygame.KSCAN_KP2), (pygame.KSCAN_P, pygame.KSCAN_KP3), (pygame.KSCAN_I, pygame.KSCAN_KP1))

# where the letters are on the hardware, as Windows counts keys
_PLACES = {pygame.KSCAN_W: 0x11, pygame.KSCAN_I: 0x17, pygame.KSCAN_O: 0x18, pygame.KSCAN_P: 0x19, pygame.KSCAN_A: 0x1E, pygame.KSCAN_S: 0x1F,
           pygame.KSCAN_D: 0x20, pygame.KSCAN_F: 0x21, pygame.KSCAN_G: 0x22, pygame.KSCAN_H: 0x23}


def key_name(scancode: int) -> str:
    """What is printed on the key at this place."""
    usual = {getattr(pygame, f"KSCAN_{c}"): c for c in "WASDFGHIOP"}.get(scancode, "?")
    if sys.platform != "win32" or scancode not in _PLACES:
        return usual
    code = ctypes.windll.user32.MapVirtualKeyW(_PLACES[scancode], 3)
    return chr(code) if 65 <= code <= 90 else usual


class Keys:
    """Which places of the keyboard are held down."""

    def __init__(self) -> None:
        self._held: set[int] = set()
        self._fresh: set[int] = set()

    def handle(self, event: pygame.event.Event) -> None:
        code = getattr(event, "scancode", None)
        if event.type == pygame.KEYDOWN and code is not None:
            self._held.add(code)
            self._fresh.add(code)
        elif event.type == pygame.KEYUP:
            self._held.discard(code)
        elif event.type == pygame.WINDOWFOCUSLOST:
            self._held.clear()

    def is_down(self, codes: tuple[int, ...]) -> bool:
        """Also true for a key that was let go again before anybody looked."""
        return any(code in self._held or code in self._fresh for code in codes)

    def looked(self) -> None:
        self._fresh.clear()


class Player:
    """Somebody with a part of the keyboard, a gamepad, or both."""

    def __init__(self, keys: Keys, layout: Layout, pads: Gamepads, pad: int | None) -> None:
        """pad: the number of the gamepad, or None for any of them."""
        self._keys, self._layout, self._pads, self._number = keys, layout, pads, pad

    def _pad(self, test) -> bool:
        pads = self._pads.all
        if self._number is not None:
            pads = pads[self._number:self._number + 1]
        try:
            return any(test(pad) for pad in pads)
        except pygame.error:
            return False      # unplugged at this moment

    def _holds(self, name: str, *buttons: int) -> bool:
        return self._keys.is_down(getattr(self._layout, name)) or self._pad(lambda pad: any(pad.get_button(b) for b in buttons))

    def _stick(self, axis: int, sign: int) -> bool:
        return self._pad(lambda pad: pad.get_axis(axis) * sign > 32767 * 0.5)

    def command(self, fighter: Fighter, eye: Eye) -> Command:
        x_axis, y_axis = pygame.CONTROLLER_AXIS_LEFTX, pygame.CONTROLLER_AXIS_LEFTY
        across = (self._holds("right", RIGHT) or self._stick(x_axis, 1)) - (self._holds("left", LEFT) or self._stick(x_axis, -1))
        up = (self._holds("up", UP) or self._stick(y_axis, -1)) - (self._holds("down", DOWN) or self._stick(y_axis, 1))
        forward = 1 if fighter.way.dot(eye.right) >= 0 else -1
        near = 1 if fighter.way.cross(WORLD_UP).dot(eye.forward) < 0 else -1
        return Command(across * forward, up, self._holds("punch", X), self._holds("kick", Y, B), self._holds("guard", A, LB, RB), near)
