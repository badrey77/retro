"""Which car today? It turns on the road by the sea while its strengths are listed."""
from __future__ import annotations

import math

import pygame
from pygame import Rect, Surface, Vector3

from ..audio import Cue
from ..drive import MODELS, Car, Controls, Driver, Mode, Model, Run
from ..drive.garage import model_of
from ..events import EventBus
from ..road import Spot
from ..ui import INK, MUTED, draw_panel, draw_text, fitting_size
from ..view.cars import CarStudio
from ..view.hud import SEA, SUN
from ..view.stage import Eye
from ..view.world import WorldView
from .base import Scene
from .drive import DriveScene


class _Nobody(Driver):
    def decide(self, run: Run) -> Controls:
        return Controls()


class GarageScene(Scene):
    PLACE = 2600.0           # on the first road
    TILE = 146, 92
    cues = {**Scene.cues, **dict.fromkeys((pygame.K_a, pygame.K_d), Cue.MOVE)}

    def __init__(self, app, mode: type[Mode]) -> None:
        super().__init__(app)
        self._mode, self._time, self._since = mode, 0.0, 0.0
        self._chosen = MODELS.index(model_of(app.scores.car))
        self._run = Run(app.journey, EventBus(), _Nobody())
        self._studio, self._pictures = CarStudio(app.stage), {}
        self._show()

    @property
    def model(self) -> Model:
        return MODELS[self._chosen]

    def _show(self) -> None:
        self._since = 0.0
        self._run.car = Car(self.app.journey.first, self.model)
        self._run.car.spot = Spot(self.app.journey.first, self.PLACE, 30)
        self._world = WorldView(self._run, self.app.scenery, self.app.stage)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.app.scores.car = self.model.name
            self.app.scenery.postcards.repaint(self.model.paint)
            self.app.scenes.reset(DriveScene(self.app, self._mode, self.model))
        elif event.key == pygame.K_ESCAPE:
            from .title import TitleScene
            self.app.scenes.reset(TitleScene(self.app))
        elif event.key in (pygame.K_LEFT, pygame.K_UP, pygame.K_a, pygame.K_RIGHT, pygame.K_DOWN, pygame.K_d):
            step = 1 if event.key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_d) else -1
            self._chosen = (self._chosen + step) % len(MODELS)
            self._show()

    def update(self, dt: float) -> None:
        self._time += dt
        self._since += dt
        self._world.update(dt)

    def _eye(self) -> Eye:
        """Round the car, which stays in the left half of the picture."""
        spot, a = self._run.car.spot, 2.5 + self._time * 0.42
        middle = spot.place + Vector3(0, 6, 0)
        place = middle + Vector3(math.cos(a) * 88, 21, math.sin(a) * 88)
        ahead = (middle - place).normalize()
        right = ahead.cross(Vector3(0, 1, 0)).normalize()
        return Eye(place, (middle + right * 17 - Vector3(0, 9, 0) - place).normalize(), 46)

    def _picture(self, model: Model) -> Surface:
        if model.name not in self._pictures:
            self._pictures[model.name] = self._studio.portrait(model.paint, model.vehicle, (self.TILE[0] * 2, 128), 34)
            self._pictures[model.name] = pygame.transform.smoothscale(self._pictures[model.name], (self.TILE[0], 64))
        return self._pictures[model.name]

    def draw(self, target: Surface) -> None:
        pictures = [self._picture(model) for model in MODELS]
        self._world.draw(self._eye())
        draw_text(target, "Choose your car", (40, 24), 50, INK, bold=True, italic=True, shadow=True)
        draw_text(target, self._mode.name, (44, 82), 28, SUN, bold=True, italic=True, shadow=True)
        self._draw_details(target, Rect(770, 96, 470, 424))
        wide, gap = self.TILE[0], 8
        left = (target.get_width() - len(MODELS) * (wide + gap) + gap) // 2
        for i, (model, picture) in enumerate(zip(MODELS, pictures)):
            tile = Rect(left + i * (wide + gap), 548 - 8 * (i == self._chosen), *self.TILE)
            draw_panel(target, tile, 235 if i == self._chosen else 165)
            target.blit(picture, (tile.x, tile.y + 2))
            draw_text(target, model.name, (tile.centerx, tile.bottom - 14), 19, SUN if i == self._chosen else INK, "center", True)
            if i == self._chosen:
                pygame.draw.rect(target, SUN, tile, 4, border_radius=10)
        draw_panel(target, Rect(target.get_width() // 2 - 330, 660, 660, 42), 185)
        draw_text(target, self.app.pads.hint("Left / Right: choose     Enter: drive     Esc: back", "Stick: choose     {A}: drive     {B}: back"), (target.get_width() // 2, 681), 21, INK, "center", True)

    def _draw_details(self, target: Surface, box: Rect) -> None:
        model, grown = self.model, min(1.0, self._since / 0.35)
        draw_panel(target, box, 215)
        draw_text(target, model.name, (box.x + 30, box.y + 18), 54, SUN, bold=True, italic=True)
        draw_text(target, model.line, (box.x + 32, box.y + 82), 22, MUTED)
        for i, (name, value) in enumerate(model.stats):
            y, bar = box.y + 138 + i * 38, Rect(box.x + 184, box.y + 130 + i * 38, 256, 16)
            draw_text(target, name, (box.x + 32, y), 22, INK, "midleft", True)
            pygame.draw.rect(target, (16, 26, 44), bar, border_radius=8)
            share = max(0.06, min(1.0, value)) * (1 - (1 - grown) ** 3)
            pygame.draw.rect(target, SEA, (*bar.topleft, max(16, bar.w * share), bar.h), border_radius=8)
        pygame.draw.line(target, (92, 100, 116), (box.x + 30, box.y + 288), (box.right - 30, box.y + 288), 1)
        draw_text(target, model.ability, (box.x + 32, box.y + 302), 30, SUN, bold=True, italic=True)
        if model.skill:
            draw_text(target, self.app.pads.hint("E or Ctrl", "{Y} or {LB}"), (box.right - 32, box.y + 310), 20, INK, "topright", True)
        rows = [""]
        for word in model.about.split():
            if len(rows[-1]) + len(word) > 38:
                rows.append("")
            rows[-1] = f"{rows[-1]} {word}".strip()
        for i, row in enumerate(rows):
            draw_text(target, row, (box.x + 32, box.y + 344 + i * 28), fitting_size(row, 22, box.w - 60), INK)
