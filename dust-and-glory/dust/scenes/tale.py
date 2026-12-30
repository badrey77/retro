"""Plays a scene of the story, line by line."""
from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame
from pygame import Surface, Vector3

from ..game.places import PLACES
from ..game.ride import Key, Ride
from ..game.tale import TALES, Actor, Shot
from ..ui import GOLD, INK, draw_hint, draw_poster, draw_text, wrapped
from ..view.hud import draw_bars
from ..view.world import World
from .base import MENU_BUTTONS, Scene

if TYPE_CHECKING:
    from ..app import Application


class TaleScene(Scene):
    pad_keys = MENU_BUTTONS
    cues: dict = {}
    FADE = 0.45

    def __init__(self, app: "Application", key: str, then: Callable[[], None]) -> None:
        super().__init__(app)
        self.key, self.shots, self._then = key, TALES[key], then
        self.world, self.at, self._is_over = World(app.stage), -1, False
        self._next()

    @property
    def shot(self) -> Shot:
        return self.shots[self.at]

    def _next(self) -> None:
        self.at += 1
        if self.at >= len(self.shots):
            self.at, self._is_over = len(self.shots) - 1, True
            return
        shot = self.shot
        self.line, self.line_time, self.time, self._leaving = 0, 0.0, 0.0, 0.0
        self.world.enter(shot.place, shot.light, shot.look)
        self.actors = [Actor(c) for c in shot.cast]
        spots = [Vector3(at) for c in shot.cast for at in (c.place, c.to) if at] + [Vector3(k.place) for k in shot.ride]
        self.props = [q for q in PLACES[shot.place].furnish() if (shot.place, q.key) != ("siege", "tnt") and (q.key in ("gatling", "mirror", "cannon", "gate") or all(Vector3(q.place.x - s.x, 0, q.place.z - s.z).length() > 1.3 for s in spots))]
        self._ride = Ride(tuple(Key(k.time * shot.seconds, k.place, k.at, k.fov) for k in shot.ride))
        self.app.audio.tune(shot.tune)
        self.app.audio.around(PLACES[shot.place].sound)

    def _go_on(self) -> None:
        """The next line, or the next shot."""
        if self.line + 1 < len(self.shot.lines):
            self.line += 1
            self.line_time = 0.0
        elif not self._leaving:
            self._leaving = 0.01

    def handle(self, event: pygame.event.Event) -> None:
        if self._is_over:
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._is_over = True
        elif self.time > 0.35 and (event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) or event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
            self._go_on()

    def update(self, dt: float) -> None:
        if self._is_over:
            self._then()
            return
        self.time += dt
        self.line_time += dt
        line = self.shot.lines[self.line]
        if self.line_time > line.seconds:
            self._go_on()
        view = self._ride.view(self.time)
        for actor in self.actors:
            actor.act(dt, view.place, bool(line.name) and actor.cast.name == line.name and self.line_time < line.seconds - 0.7)
        self.world.look(view, sway=0.5)
        self.world.update(dt)
        if self._leaving:
            self._leaving += dt
            if self._leaving > self.FADE:
                self._next()

    def draw(self, target: Surface) -> None:
        self.world.draw(self.actors, self.props, None, True)
        draw_bars(target, 1.0)
        line = self.shot.lines[self.line]
        rows = wrapped(line.text, 28, 900)
        y = 640 - 36 * len(rows)
        fade = max(0.0, min(1.0, self.line_time / 0.2))
        if line.name:
            draw_poster(target, line.name, (640, y - 24), 27, GOLD, opacity=fade)
        for i, row in enumerate(rows):
            draw_text(target, row, (641, y + 2 + i * 36), 28, (14, 9, 7), "midtop", True)
            draw_text(target, row, (640, y + i * 36), 28, INK, "midtop", True)
        if self.key == "end" and self.at == len(self.shots) - 1 and self.line == len(self.shot.lines) - 1:
            draw_poster(target, "The End", (640, 200), 110, GOLD, opacity=(self.line_time - 0.8) / 1.2)
        draw_hint(target, self.app.pads.hint("Click or Enter: next line   Esc: skip the scene", "{A}: next line   {B}: skip the scene"))
        shade = max(1 - self.time / self.FADE, self._leaving / self.FADE if self._leaving else 0.0)
        if shade > 0:
            black = Surface(target.get_size(), pygame.SRCALPHA)
            black.fill((8, 6, 6, round(255 * min(1.0, shade))))
            target.blit(black, (0, 0))
