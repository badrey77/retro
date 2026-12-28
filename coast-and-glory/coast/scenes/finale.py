"""The great moment at an ending, as a moving picture on the whole screen."""
from __future__ import annotations

import pygame
from pygame import Surface

from ..audio import Cue
from ..gamepad import A, B, BACK, START
from ..road.stages import Stage
from ..ui import INK, MUTED, draw_text, fitting_size
from ..view.canvas import Canvas
from ..view.finales import FINALES
from ..view.hud import SUN
from ..view.shower import Shower
from .base import Scene


class FinaleScene(Scene):
    pad_keys = {A: pygame.K_RETURN, START: pygame.K_RETURN, B: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}
    cues: dict = {}

    LENGTH, FADE = 10.0, 0.7
    PICTURES = 1 / 30        # seconds between two of them

    def __init__(self, app, stage: Stage, then) -> None:
        """Afterwards, the scene that then() makes takes over."""
        super().__init__(app)
        self._stage, self._then, self._time = stage, then, 0.0
        size = app.stage.canvas.get_size()
        self._canvas, self._painted_at = Canvas(), -1.0
        self._tall = round(size[0] * Canvas.SIZE[1] / Canvas.SIZE[0])
        self._picture = Surface((size[0], self._tall), 0, self._canvas.art)
        self._shower = Shower(stage.ending.shower, stage.ending.colors, size)
        self._shade = Surface((size[0], 210), pygame.SRCALPHA)    # so that the title can be read
        for y in range(210):
            self._shade.fill((14, 16, 40, int(150 * (1 - y / 210))), (0, y, size[0], 1))
        self._veil = Surface(size)
        self._veil.fill((255, 252, 244))
        app.audio.play(Cue.FINALE)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
            self._close()

    def _close(self) -> None:
        self.app.scenes.pop()
        self.app.scenes.push(self._then())

    def update(self, dt: float) -> None:
        self._time += dt
        if self._time > self.LENGTH:
            self._close()

    def _paint(self) -> None:
        self._painted_at = self._canvas.time = self._time
        FINALES[self._stage.name](self._canvas, True)
        pygame.transform.smoothscale(self._canvas.art, self._picture.get_size(), self._picture)

    def draw(self, target: Surface) -> None:
        if self._painted_at < 0 or self._time - self._painted_at >= self.PICTURES:
            self._paint()
        wide, high = target.get_size()
        t = min(1.0, self._time / (self.LENGTH * 0.7))
        target.blit(self._picture, (0, -(self._tall - high) * t * t * (3 - 2 * t)))
        self._shower.draw(target, self._time)
        target.blit(self._shade, (0, 0))
        ending = self._stage.ending
        if self._time > self.FADE:
            draw_text(target, ending.title, (wide // 2, 74), fitting_size(ending.title, 84, 1100, True), SUN, "center", True, True, True)
        if self._time > self.FADE + 0.8:
            draw_text(target, ending.line, (wide // 2, 134), fitting_size(ending.line, 32, 1100, True), INK, "center", True, shadow=True)
        draw_text(target, self.app.pads.hint("Enter: next", "{A}: next"), (wide - 24, high - 14), 20, MUTED, "bottomright", shadow=True)
        light = max(1 - self._time / self.FADE, (self._time - self.LENGTH) / self.FADE + 1, 0.0)
        if light > 0:
            self._veil.set_alpha(int(255 * min(1.0, light)))
            target.blit(self._veil, (0, 0))
