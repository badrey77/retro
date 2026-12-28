"""Behind the wheel, and the pause."""
from __future__ import annotations

import math

import pygame
from pygame import Rect, Surface

from ..drive import STELLA, Arcade, Mode, Model, Phase, Run
from ..events import EventBus, RunEndedEvent
from ..gamepad import A, B, BACK, DOWN, START, UP, X, PlayerDriver
from ..scores import Entry
from ..ui import INK, draw_panel, draw_text
from ..view.hud import HOT, SUN, Hud
from ..view.world import WorldView
from .album import AlbumScene
from .base import Scene
from .ending import GameOverScene, NameScene, ResultsScene
from .finale import FinaleScene


def step_run(run: Run, dt: float) -> None:
    steps = max(1, math.ceil(dt * 120))
    for _ in range(steps):
        run.step(dt / steps)


class DriveScene(Scene):
    pad_keys = {START: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE, UP: pygame.K_PAGEUP, DOWN: pygame.K_PAGEDOWN}
    stick_drives = True
    radio_at = 691, 648
    cues: dict = {}
    RESULTS_AFTER, FINALE_AFTER = 4.0, 6.5

    def __init__(self, app, mode: type[Mode] = Arcade, model: Model = STELLA) -> None:
        super().__init__(app)
        self.mode, self.model = mode, model
        self.run = Run(app.journey, EventBus(), PlayerDriver(app.pads), mode=mode(), model=model)
        self._world, self._hud = WorldView(self.run, app.scenery, app.stage), Hud(self.run, app.scenery.postcards, app.scenery.comics, app.scores.best(mode=mode.name))
        self._over_for = 0.0
        self._entry: Entry | None = None    # in the table of the best
        self.run.events.subscribe(RunEndedEvent, self._on_end)
        app.audio.attach(self.run)
        app.radio.show()

    def on_exit(self) -> None:
        self.app.audio.silence()

    def _on_end(self, event: RunEndedEvent) -> None:
        if event.arrived or self.mode.has_points:
            self._entry = self.app.scores.submit(self.run.route[-1] if event.arrived else "Unfinished", self.run.mode.result(self.run), self.mode.name)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p):
            self._pause()
        elif event.type == pygame.WINDOWFOCUSLOST and not self.run.is_over:
            self._pause()

    def _pause(self) -> None:
        self.app.audio.silence()
        self.app.scenes.push(PauseScene(self.app, self.mode, self.model))

    def update(self, dt: float) -> None:
        step_run(self.run, dt)
        self._world.looks_back = bool(pygame.key.get_pressed()[pygame.K_c]) or self.app.pads.is_down(X)
        self._world.update(dt)
        self._hud.news_wait = self.app.radio.shown_for > 0
        self._hud.station = self.app.radio.station.name if self.app.radio.is_on else ""
        self._hud.update(dt)
        self.app.audio.update(self.run, dt)
        if self.run.is_over:
            self._over_for += dt
            if self._over_for > (self.FINALE_AFTER if self.run.phase is Phase.ARRIVED else self.RESULTS_AFTER):
                self._over_for = -math.inf    # only once

                self.app.scenes.push(self._what_follows())

    def _what_follows(self) -> Scene:
        """One screen after the other; each knows how to make the next."""
        app, run = self.app, self.run

        def title() -> Scene:
            from .title import TitleScene
            return TitleScene(app)

        def results() -> Scene:
            return ResultsScene(app, run, self._entry, lambda: DriveScene(app, self.mode, self.model), title)

        def name() -> Scene:
            return NameScene(app, run, self._entry, results) if self._entry else results()

        def album() -> Scene:
            return AlbumScene(app, run, name) if run.passenger.photos else name()

        if run.phase is Phase.ARRIVED:
            return FinaleScene(app, run.car.spot.road.stage, album)
        return GameOverScene(app, run, album)

    def draw(self, target: Surface) -> None:
        self._world.draw()
        self._world.draw_rush(target)
        if self.run.is_over and self.app.scenes.current is not self:
            return
        self._hud.skill_key = self.app.pads.hint("E", "{Y}")
        self._hud.draw(target)
        if self.run.is_over:
            is_there = self.run.phase is Phase.ARRIVED
            draw_text(target, "You made it!" if is_there else "Time up" if self.run.phase is Phase.TIME_UP else "Wrecked!", (target.get_width() // 2, 612 if is_there else 360), 96 if is_there else 110, SUN if is_there else HOT, "center", True, True, True)
            if is_there:
                draw_text(target, self.run.car.spot.road.stage.name, (target.get_width() // 2, 676), 32, INK, "center", True, shadow=True)


class PauseScene(Scene):
    is_overlay = True

    def __init__(self, app, mode: type[Mode] = Arcade, model: Model = STELLA) -> None:
        super().__init__(app)
        self._mode, self._model = mode, model

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_RETURN, pygame.K_p):
            self.app.scenes.pop()
        elif event.key == pygame.K_r:
            self.app.scenes.reset(DriveScene(self.app, self._mode, self._model))
        elif event.key == pygame.K_ESCAPE:
            from .title import TitleScene
            self.app.scenes.reset(TitleScene(self.app))

    pad_keys = {A: pygame.K_RETURN, START: pygame.K_RETURN, UP: pygame.K_PAGEUP, DOWN: pygame.K_PAGEDOWN, X: pygame.K_r, B: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}

    def draw(self, target: Surface) -> None:
        box = Rect(0, 0, 520, 490 if self._model.skill else 446)
        box.center = target.get_rect().center
        draw_panel(target, box, 235)
        draw_text(target, f"Pause  \u00b7  {self._mode.name}  \u00b7  {self._model.name}", (box.centerx, box.y + 52), 34, INK, "center", True, True)
        hint = self.app.pads.hint
        rows = ((hint("Enter", "{A}"), "Drive on"), (hint("R", "{X}"), "Start again"), (hint("Esc", "{B}"), "Back to the title"),
                (hint("C", "{X}"), "Look back while driving"), (hint("T", "D-pad"), f"Radio: {self.app.radio.station.name}" if self.app.radio.is_on else "Radio"), ("F9 / M", "Radio off / all sound off"), ("F11", "Full screen"))
        if self._model.skill:
            rows = (*rows[:4], (hint("E / Ctrl", "{Y} / {LB}"), self._model.skill.name), *rows[4:])
        for i, (key, text) in enumerate(rows):
            draw_text(target, key, (box.x + 150, box.y + 110 + i * 44), 24, SUN, "topright", True)
            draw_text(target, text, (box.x + 180, box.y + 110 + i * 44), 24)
