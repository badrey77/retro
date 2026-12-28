"""The first screen: the modes to choose from. When nobody touches it, it shows the best scores."""
from __future__ import annotations

import math
import random

import pygame
from pygame import Rect, Surface

from ..audio import Cue
from ..drive import MODELS, MODES, Arcade, Autopilot, Mode, Run, Survival
from ..events import EventBus
from ..road.stages import ENDINGS, MAP
from ..ui import CARD, INK, MUTED, draw_panel, draw_text
from ..view.camera import TitleCamera
from ..view.hud import HOT, SEA, SUN, heart
from ..view.logo import paint_logo
from ..view.table import draw_table
from ..view.world import WorldView
from .base import Scene
from .drive import step_run
from .garage import GarageScene


class TitleScene(Scene):
    """The car drives by itself while the game waits."""

    IDLE, PAGE = 9.0, 7.0        # seconds until the first table, and for each of them
    CARD_SIZE = 340, 150
    _logo: Surface | None = None
    _chosen = 0                  # stays when the scene comes back

    def __init__(self, app) -> None:
        super().__init__(app)
        self._camera, self._time, self._idle_for = TitleCamera(), 0.0, 0.0
        TitleScene._logo = TitleScene._logo or paint_logo()
        self._small_logo = pygame.transform.smoothscale(self._logo, (500, 200))
        self._start_run()
        app.audio.silence()

    @property
    def mode(self) -> type[Mode]:
        return MODES[self._chosen]

    @property
    def page(self) -> type[Mode] | None:
        """The mode whose table is shown, or None for the menu."""
        if self._idle_for < self.IDLE:
            return None
        number = int((self._idle_for - self.IDLE) / self.PAGE) % (len(MODES) + 1)
        return MODES[number] if number < len(MODES) else None

    def _start_run(self) -> None:
        sides = tuple(random.choice((-1, 1)) for _ in range(len(MAP) - 1))
        self._run = Run(self.app.journey, EventBus(), Autopilot(0.86, sides), model=random.choice(MODELS))
        self._run.clock, self._run.time_left = 0.01, 999.0
        self._world = WorldView(self._run, self.app.scenery, self.app.stage)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        was_table, self._idle_for = self.page is not None, 0.0
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if not was_table:    # otherwise it only leads back to the menu
                self.app.scenes.reset(GarageScene(self.app, self.mode))
        elif event.key == pygame.K_ESCAPE:
            if not was_table:
                self.app.quit()
        elif event.key in (pygame.K_LEFT, pygame.K_UP, pygame.K_a, pygame.K_w):
            TitleScene._chosen = (self._chosen - 1) % len(MODES)
        elif event.key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_d, pygame.K_s):
            TitleScene._chosen = (self._chosen + 1) % len(MODES)

    radio_at = 640, 660
    cues = {**Scene.cues, **dict.fromkeys((pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s), Cue.MOVE)}

    def update(self, dt: float) -> None:
        self._time += dt
        self._idle_for += dt
        self._camera.update(dt)
        if self._run.is_over:
            self._start_run()
        step_run(self._run, dt)
        self._world.update(dt)

    def draw(self, target: Surface) -> None:
        self._world.draw(None if self._run.is_wrecked else self._camera.eye(self._run.car))
        middle, page = target.get_width() // 2, self.page
        if page:
            target.blit(self._small_logo, (middle - 250, 2))
            since = (self._idle_for - self.IDLE) % self.PAGE
            draw_table(target, Rect(middle - 330, 196, 660, 440), page, self.app.scores, shown=since)
            if self._time * 1.4 % 1 < 0.72:
                draw_text(target, self.app.pads.hint("Press Enter", "Press {A}"), (middle, 676), 34, INK, "center", True, True, True)
            return
        target.blit(self._logo, (middle - 500, 14 + 4 * math.sin(self._time * 1.2)))
        for i, mode in enumerate(MODES):
            self._draw_card(target, mode, middle + (i - 1) * 372, 520, i == self._chosen)
        found = len(self.app.scores.found(ENDINGS))
        hint = self.app.pads.hint
        draw_panel(target, Rect(middle - 540, 634, 1080, 70), 185)
        draw_text(target, hint("Left / Right: choose     Enter: next     T: radio     Esc: quit", "Stick: choose     {A}: next     {B}: quit"), (middle - 516, 653), 20, INK, "midleft", True)
        draw_text(target, f"Endings found: {found} of {len(ENDINGS)}", (middle + 516, 653), 20, SUN, "midright", True)
        draw_text(target, hint("Arrows or WASD to drive. Tap the brake or Space in a bend to drift. The pink arrow shows your friend's wish.",
                               "{RT} gas, {LT} brake, stick to steer. Tap {A} in a bend to drift. The pink arrow shows your friend's wish."), (middle - 516, 683), 19, MUTED, "midleft")

    def _draw_card(self, target: Surface, mode: type[Mode], x: int, y: int, is_chosen: bool) -> None:
        wide, tall = self.CARD_SIZE
        box = Rect(0, 0, wide + 14 * is_chosen, tall + 14 * is_chosen)
        box.center = x, y - (5 + 3 * math.sin(self._time * 4)) * is_chosen
        draw_panel(target, box, 235 if is_chosen else 165)
        if is_chosen:
            pygame.draw.rect(target, SUN, box, 4, border_radius=10)
        icon = (box.x + 50, box.y + 50)
        pygame.draw.circle(target, CARD, icon, 32)
        self._draw_icon(target, mode, icon)
        draw_text(target, mode.name, (box.x + 96, box.y + 36), 31, SUN if is_chosen else INK, "midleft", True, True)
        draw_text(target, mode.line, (box.x + 96, box.y + 66), 15, INK if is_chosen else MUTED, "midleft")
        pygame.draw.line(target, (92, 100, 116), (box.x + 20, box.y + 96), (box.right - 20, box.y + 96), 1)
        first = next(iter(self.app.scores.table(mode.name)), None)
        draw_text(target, "Best", (box.x + 24, box.y + 122), 20, MUTED, "midleft")
        draw_text(target, f"{first.name}   {mode.text(first.value)}" if first else "Be the first!", (box.right - 24, box.y + 122), 25, INK if first else MUTED, "midright", bool(first), bool(first))

    def _draw_icon(self, target: Surface, mode: type[Mode], at: tuple[int, int]) -> None:
        x, y = at
        if mode is Survival:
            heart(target, (x, y), 18 + 1.5 * math.sin(self._time * 6), HOT)
        elif mode is Arcade:    # a flag
            pygame.draw.line(target, INK, (x - 14, y - 19), (x - 14, y + 20), 4)
            for i in range(4):
                for j in range(3):
                    pygame.draw.rect(target, INK if (i + j) % 2 else HOT, (x - 12 + i * 8, y - 18 + j * 8 + 2 * math.sin(self._time * 5 + i), 8, 8))
        else:                   # a stopwatch
            pygame.draw.rect(target, INK, (x - 4, y - 24, 8, 8)), pygame.draw.circle(target, INK, (x, y + 2), 19), pygame.draw.circle(target, CARD, (x, y + 2), 15)
            a = self._time * 1.6 - math.pi / 2
            pygame.draw.line(target, SEA, (x, y + 2), (x + 12 * math.cos(a), y + 2 + 12 * math.sin(a)), 4)
