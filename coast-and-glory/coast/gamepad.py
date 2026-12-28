"""Game controllers: driving with stick and triggers, and buttons that stand for keys in the menus."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame
from pygame._sdl2 import controller as sdl

from .drive.controls import Controls, Driver, KeyboardDriver

if TYPE_CHECKING:
    from .drive.run import Run

A, B, X, Y = (pygame.CONTROLLER_BUTTON_A, pygame.CONTROLLER_BUTTON_B, pygame.CONTROLLER_BUTTON_X,
              pygame.CONTROLLER_BUTTON_Y)
START, BACK = pygame.CONTROLLER_BUTTON_START, pygame.CONTROLLER_BUTTON_BACK
LB, RB = pygame.CONTROLLER_BUTTON_LEFTSHOULDER, pygame.CONTROLLER_BUTTON_RIGHTSHOULDER
UP, DOWN, LEFT, RIGHT = (pygame.CONTROLLER_BUTTON_DPAD_UP, pygame.CONTROLLER_BUTTON_DPAD_DOWN,
                         pygame.CONTROLLER_BUTTON_DPAD_LEFT, pygame.CONTROLLER_BUTTON_DPAD_RIGHT)

XBOX = dict(A="A", B="B", X="X", Y="Y", START="Menu", BACK="View", LB="LB", RB="RB", LT="LT", RT="RT")
PLAYSTATION = dict(A="Cross", B="Circle", X="Square", Y="Triangle", START="Options", BACK="Share",
                   LB="L1", RB="R1", LT="L2", RT="R2")
PLAIN = {**XBOX, "START": "Start", "BACK": "Back"}


class Gamepads:
    """All connected controllers. The one touched last is the one that drives."""

    STICKS = {pygame.CONTROLLER_AXIS_LEFTX: (LEFT, RIGHT), pygame.CONTROLLER_AXIS_LEFTY: (UP, DOWN)}
    REPEATING = (UP, DOWN, LEFT, RIGHT, LB, RB)
    PUSHED, RELEASED = 0.6, 0.4           # two limits, so that a stick held in between does not flicker
    FIRST_REPEAT, NEXT_REPEAT = 0.42, 0.11    # seconds

    def __init__(self) -> None:
        self.stick_drives = False    # and does not move through a menu
        self.in_use = False    # rather than the keyboard; decides which buttons the screens mention
        self._pads: dict[int, sdl.Controller] = {}
        self._active: sdl.Controller | None = None
        self._pushed: dict[tuple[int, int], int] = {}    # (pad, axis) -> direction
        self._held: int | None = None
        self._wait = 0.0
        try:
            sdl.init()
            for index in range(sdl.get_count()):
                self._connect(index)
        except pygame.error:
            pass    # the keyboard still works

    def _connect(self, index: int) -> None:
        try:
            if sdl.is_controller(index):
                pad = sdl.Controller(index)
                self._pads.setdefault(pad.as_joystick().get_instance_id(), pad)
        except pygame.error:
            pass    # unplugged again already

    def handle(self, event: pygame.event.Event) -> int | None:
        """Follow what happens to the controllers. Returns the button that was pressed, if any."""
        if event.type == pygame.KEYDOWN:
            self.in_use = False
        elif event.type == pygame.CONTROLLERDEVICEADDED:
            self._connect(event.device_index)
        elif event.type == pygame.CONTROLLERDEVICEREMOVED:
            self._disconnect(event.instance_id)
        elif event.type == pygame.CONTROLLERBUTTONDOWN:
            self._touch(event.instance_id)
            return self._press(event.button)
        elif event.type == pygame.CONTROLLERBUTTONUP and event.button == self._held:
            self._held = None
        elif event.type == pygame.CONTROLLERAXISMOTION:
            return self._move(event.instance_id, event.axis, event.value / 32767)
        return None

    def _disconnect(self, pad_id: int) -> None:
        pad = self._pads.pop(pad_id, None)
        self._pushed = {key: value for key, value in self._pushed.items() if key[0] != pad_id}
        if pad is self._active:
            self._active, self._held, self.in_use = None, None, False

    def _touch(self, pad_id: int) -> None:
        self._active = self._pads.get(pad_id, self._active)
        self.in_use = self._active is not None

    def _press(self, button: int) -> int:
        self._held = button if button in self.REPEATING else None
        self._wait = self.FIRST_REPEAT
        return button

    def _move(self, pad_id: int, axis: int, value: float) -> int | None:
        if abs(value) > self.PUSHED:
            self._touch(pad_id)
        if axis not in self.STICKS or self.stick_drives:
            return None
        key, before = (pad_id, axis), self._pushed.get((pad_id, axis))
        if abs(value) > self.PUSHED:
            direction = self.STICKS[axis][value > 0]
            if direction != before:
                self._pushed[key] = direction
                return self._press(direction)
        elif abs(value) < self.RELEASED and before is not None:
            del self._pushed[key]
            if self._held == before:
                self._held = None
        return None

    def repeat(self, dt: float) -> int | None:
        """A direction that is held down counts as pressed again and again."""
        if self._held is None:
            return None
        self._wait -= dt
        if self._wait > 0:
            return None
        self._wait = self.NEXT_REPEAT
        return self._held

    def axis(self, axis: int) -> float:
        return max(-1.0, self._active.get_axis(axis) / 32767) if self._active else 0.0

    def is_down(self, button: int) -> bool:
        return bool(self._active and self._active.get_button(button))

    @property
    def names(self) -> dict[str, str]:
        """What is printed on the buttons."""
        name = (self._active.name if self._active else "").lower()
        if any(word in name for word in ("ps3", "ps4", "ps5", "dualshock", "dualsense", "playstation", "sony")):
            return PLAYSTATION
        return XBOX if "xbox" in name or "xinput" in name else PLAIN

    def hint(self, keyboard: str, pad: str) -> str:
        """The text for the device in use. Buttons are written as {A} and get their printed name."""
        return pad.format(**self.names) if self.in_use else keyboard


class GamepadDriver(Driver):
    DEAD_ZONE = 0.14
    CURVE = 1.4    # above 1, small movements of the stick steer more gently

    def __init__(self, pads: Gamepads) -> None:
        self._pads = pads

    def decide(self, run: "Run") -> Controls:
        pads = self._pads
        steer = self._steering(pads.axis(pygame.CONTROLLER_AXIS_LEFTX)) + pads.is_down(RIGHT) - pads.is_down(LEFT)
        return Controls(self._pedal(pygame.CONTROLLER_AXIS_TRIGGERRIGHT), self._pedal(pygame.CONTROLLER_AXIS_TRIGGERLEFT),
                           max(-1.0, min(1.0, steer)), pads.is_down(A) or pads.is_down(RB), pads.is_down(Y) or pads.is_down(LB))

    def _steering(self, value: float) -> float:
        travel = max(0.0, abs(value) - self.DEAD_ZONE) / (1 - self.DEAD_ZONE)
        return math.copysign(min(1.0, travel) ** self.CURVE, value)

    def _pedal(self, axis: int) -> float:
        value = self._pads.axis(axis)
        return min(1.0, value * 1.05) if value > 0.05 else 0.0


class PlayerDriver(Driver):
    """Keyboard and gamepad together: whichever asks for more wins, so nothing has to be chosen."""

    def __init__(self, pads: Gamepads) -> None:
        self._devices = (KeyboardDriver(), GamepadDriver(pads))

    def decide(self, run: "Run") -> Controls:
        inputs = [device.decide(run) for device in self._devices]
        return Controls(max(i.throttle for i in inputs), max(i.brake for i in inputs),
                           max((i.steer for i in inputs), key=abs), any(i.slide for i in inputs), any(i.skill for i in inputs))
