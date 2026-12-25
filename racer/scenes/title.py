from __future__ import annotations

import math

import pygame
from pygame import Surface

from ..gamepad import A, BACK, START
from ..race import RaceConfig
from ..render.art import HomeArt
from ..render.ui import INK, draw_text
from .base import Scene


class TitleScene(Scene):
    """The home screen."""

    pad_keys = {A: pygame.K_RETURN, START: pygame.K_RETURN, BACK: pygame.K_ESCAPE}    # B would quit too easily

    def __init__(self, app, config: RaceConfig) -> None:
        super().__init__(app)
        self._config = config
        self._art = HomeArt().paint()
        self._age = 0.0

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self.app.quit()
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.app.router.show_profiles(self._config)

    def update(self, dt: float) -> None:
        self._age += dt

    def draw(self, target: Surface) -> None:
        target.blit(self._art, (0, 0))
        draw_text(target, self.app.display.tagline, (74, 392), 27, INK, bold=True)
        glow = 0.72 + 0.28 * math.cos(self._age * 3)    # a gentle pulse
        draw_text(target, self.app.pads.hint("Press Enter", "Press {A}"), (74, 640), 30, tuple(int(c * glow) for c in INK), bold=True)
