from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from ..app import Application


class Scene(ABC):
    is_overlay = False      # draw the scene underneath first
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

    def handle(self, event: pygame.event.Event) -> None:
        self._scenes[-1].handle(event)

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
