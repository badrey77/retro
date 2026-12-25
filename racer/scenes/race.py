from __future__ import annotations

import pygame
from pygame import Rect, Surface

from ..config import RaceConfig
from ..entities import KeyboardController
from ..events import CarFinishedEvent, EventBus
from ..race import RaceSession
from ..render.hud import Hud
from ..render.ui import INK, MUTED, draw_panel, draw_text, format_time
from ..render.world import WorldView
from ..track import Track
from .base import Scene
from .menu import MenuScene


class RaceScene(Scene):
    """Connects simulation, view, HUD and sound, and runs physics at a fixed rate."""

    STEP = 1 / 120

    def __init__(self, app, config: RaceConfig, track: Track) -> None:
        super().__init__(app)
        self.config = config
        self.track = track
        self.session = RaceSession(config, track, KeyboardController(), EventBus())
        self._world = WorldView(self.session, app.display.size)
        self._hud = Hud(self.session, app.display.size)
        self._accumulator = 0.0
        self.session.events.subscribe(CarFinishedEvent, self._on_finish)
        app.audio.attach(self.session.events, self.session.player)

    @property
    def _alpha(self) -> float:
        return self._accumulator / self.STEP

    def _on_finish(self, event: CarFinishedEvent) -> None:
        if event.car is self.session.player:
            self.app.scenes.push(ResultsScene(self.app, self))

    def restart(self) -> None:
        self.app.scenes.reset(RaceScene(self.app, self.config, self.track))

    def leave(self) -> None:
        self.app.scenes.reset(MenuScene(self.app, self.config))

    def on_exit(self) -> None:
        self.app.audio.silence()

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.WINDOWFOCUSLOST:
            self._pause()
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                self._pause()
            elif event.key == pygame.K_r:
                self.session.recover(self.session.player)
            elif event.key == pygame.K_m:
                self.app.audio.toggle_mute()

    def _pause(self) -> None:
        self.app.audio.silence()
        self.app.scenes.push(PauseScene(self.app, self))

    def update(self, dt: float) -> None:
        self._accumulator += dt
        while self._accumulator >= self.STEP:
            self.session.step(self.STEP)
            self._accumulator -= self.STEP
        self._world.update(dt, self._alpha)
        self._hud.update(dt)
        self.app.audio.update(self.session.player)

    def draw(self, target: Surface) -> None:
        self._world.draw(target, self._alpha)
        self._hud.draw(target)


class RaceOverlay(Scene):
    """Shared behaviour of the panels shown on top of a race."""

    is_overlay = True

    def __init__(self, app, race: RaceScene) -> None:
        super().__init__(app)
        self.race = race

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_m:
                self.app.audio.toggle_mute()
            elif event.key == pygame.K_n:
                self.race.restart()
            elif event.key == pygame.K_q:
                self.race.leave()


class PauseScene(RaceOverlay):
    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_RETURN):
            self.app.scenes.pop()
        else:
            super().handle(event)

    def draw(self, target: Surface) -> None:
        rect = Rect(0, 0, 480, 330)
        rect.center = target.get_rect().center
        draw_panel(target, rect, 235)
        draw_text(target, "Paused", (rect.centerx, rect.y + 48), 44, anchor="center", bold=True)
        rows = (("Esc", "Continue"), ("N", "Restart race"), ("Q", "Back to menu"),
                ("Arrows / WASD", "Drive"), ("Space", "Handbrake"), ("R", "Back to last checkpoint"), ("M", "Mute"))
        for i, (key, action) in enumerate(rows):
            y = rect.y + 98 + i * 30
            draw_text(target, key, (rect.x + 40, y), 20, MUTED)
            draw_text(target, action, (rect.x + 210, y), 20)


class ResultsScene(RaceOverlay):
    freezes_below = False

    def draw(self, target: Surface) -> None:
        standings = self.race.session.standings()
        place = next(s.position for s in standings if s.car is self.race.session.player)
        rect = Rect(0, 0, 600, 168 + 32 * len(standings))
        rect.center = target.get_rect().center
        draw_panel(target, rect, 238)
        title = "You won!" if place == 1 else f"You finished P{place}"
        draw_text(target, title, (rect.centerx, rect.y + 46), 42, anchor="center", bold=True)
        columns = (rect.x + 36, rect.x + 84, rect.x + 400, rect.right - 36)
        draw_text(target, "Time", (columns[2], rect.y + 82), 18, MUTED, "topright")
        draw_text(target, "Best lap", (columns[3], rect.y + 82), 18, MUTED, "topright")
        for i, standing in enumerate(standings):
            y = rect.y + 108 + i * 32
            color = INK if standing.car is self.race.session.player else MUTED
            tracker = standing.tracker
            draw_text(target, str(standing.position), (columns[0], y), 21, color)
            pygame.draw.rect(target, standing.car.color, (columns[1] - 24, y + 6, 14, 14), border_radius=3)
            draw_text(target, standing.car.name, (columns[1], y), 21, color)
            time = format_time(tracker.finish_time) if tracker.finished else "still racing"
            draw_text(target, time, (columns[2], y), 21, color, "topright")
            draw_text(target, format_time(tracker.best_lap), (columns[3], y), 21, color, "topright")
        draw_text(target, "N to race again, Q for the menu", (rect.centerx, rect.bottom - 26), 19, MUTED, "center")
