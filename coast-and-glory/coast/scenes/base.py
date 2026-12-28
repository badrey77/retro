from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import pygame

from ..audio import Cue
from ..gamepad import A, B, BACK, DOWN, LEFT, RIGHT, START, UP

if TYPE_CHECKING:
    from ..app import Application


MENU_CUES = {
    **dict.fromkeys((pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE), Cue.MOVE),
    pygame.K_RETURN: Cue.CONFIRM, pygame.K_KP_ENTER: Cue.CONFIRM, pygame.K_ESCAPE: Cue.BACK,
}


MENU_BUTTONS = {
    UP: pygame.K_UP, DOWN: pygame.K_DOWN, LEFT: pygame.K_LEFT, RIGHT: pygame.K_RIGHT,
    A: pygame.K_RETURN, START: pygame.K_RETURN, B: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE,
}


class Scene(ABC):
    is_overlay = False      # draw the scene underneath first
    cues: dict[int, Cue] = MENU_CUES    # sounds of the keys
    pad_keys: dict[int, int] = MENU_BUTTONS    # the key that each gamepad button stands for
    takes_letters = False   # so letters are not used as shortcuts
    stick_drives = False    # and only the cross of a gamepad counts as arrows
    radio_at = 1018, 58     # middle of the display of the radio
    freezes_below = True    # stop updating the scene underneath

    def __init__(self, app: "Application") -> None:
        self.app = app

    def on_exit(self) -> None:
        """Called when the scene is removed or replaced."""

    def handle(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    @abstractmethod
    def draw(self, target: pygame.Surface) -> None: ...


class SceneStack:
    def __init__(self) -> None:
        self._scenes: list[Scene] = []

    def push(self, scene: Scene) -> None:
        self._scenes.append(scene)

    def pop(self) -> None:
        self._scenes.pop().on_exit()

    def reset(self, scene: Scene) -> None:
        while self._scenes:
            self.pop()
        self.push(scene)

    @property
    def current(self) -> Scene:
        return self._scenes[-1]

    def handle(self, event: pygame.event.Event) -> None:
        self.current.handle(event)

    def update(self, dt: float) -> None:
        for scene in reversed(self._scenes[:]):
            scene.update(dt)
            if scene.freezes_below:
                break

    def draw(self, target: pygame.Surface) -> None:
        first = len(self._scenes) - 1
        while first > 0 and self._scenes[first].is_overlay:
            first -= 1
        for scene in self._scenes[first:]:
            scene.draw(target)
