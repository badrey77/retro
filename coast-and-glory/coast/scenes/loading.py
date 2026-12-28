from __future__ import annotations

import gc

import pygame
from pygame import Rect, Surface

from ..ui import INK, draw_text
from ..view.hud import SUN
from .base import Scene
from .title import TitleScene


class LoadingScene(Scene):
    """Builds the first stage a little on every frame."""

    BUDGET, USUAL = 0.03, 2.4    # seconds per frame, and about how many are needed

    def __init__(self, app) -> None:
        super().__init__(app)
        self._spent = 0.0

    def update(self, dt: float) -> None:
        self._spent += self.BUDGET
        if self.app.scenery.load(self.BUDGET):
            gc.collect()
            gc.freeze()    # what is there now stays; looking through it again and again would cost frames
            self.app.scenes.reset(TitleScene(self.app))

    def draw(self, target: Surface) -> None:
        target.fill((22, 110, 190))
        middle = target.get_rect().center
        draw_text(target, self.app.display.title, (middle[0], middle[1] - 40), 84, SUN, "center", True, True, True)
        bar = Rect(0, 0, 420, 12)
        bar.midtop = (middle[0], middle[1] + 50)
        pygame.draw.rect(target, (16, 70, 130), bar, border_radius=6)
        pygame.draw.rect(target, INK, (*bar.topleft, bar.w * min(1.0, self._spent / self.USUAL), bar.h), border_radius=6)
