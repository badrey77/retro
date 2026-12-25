from __future__ import annotations

import pygame
from pygame import Rect, Surface

from ..race import RaceConfig
from ..race.modes import GAME_MODES
from ..render.icons import draw_icon
from ..render.portraits import draw_badge
from ..render.sprites import CarSprite
from ..render.ui import ACCENT, CARD, DARK, INK, MUTED, draw_road, draw_text
from ..gamepad import Y
from .base import MENU_BUTTONS, Scene


class ModeSelectScene(Scene):
    """The hub: a list of modes with the garage below, and a closer look at the selected one."""

    GARAGE = len(GAME_MODES)
    LABELS = (*(mode.label for mode in GAME_MODES), "Garage")

    def __init__(self, app, config: RaceConfig) -> None:
        super().__init__(app)
        self._config = config
        self._index = GAME_MODES.index(config.mode)
        self._car = CarSprite(config.player.paint.rgb, config.car, config.player.car.model).portrait

    pad_keys = {**MENU_BUTTONS, Y: pygame.K_g}

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self.app.router.show_profiles(self._config)
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
            step = 1 if event.key in (pygame.K_RIGHT, pygame.K_DOWN) else -1
            self._index = (self._index + step) % len(self.LABELS)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._open()
        elif event.key == pygame.K_g:
            self.app.router.show_garage(self._config)

    def _open(self) -> None:
        if self._index == self.GARAGE:
            self.app.router.show_garage(self._config)
        else:
            self.app.router.show_setup(self._config, GAME_MODES[self._index])

    def draw(self, target: Surface) -> None:
        target.fill(DARK)
        draw_text(target, self.app.display.title, (56, 44), 54, bold=True)
        draw_text(target, "Choose a game mode", (56, 112), 24, MUTED)
        for i, label in enumerate(self.LABELS):
            rect = Rect(40, 166 + i * 66 + 14 * (i == self.GARAGE), 400, 56)
            selected = i == self._index
            pygame.draw.rect(target, ACCENT if selected else CARD, rect, border_radius=14)
            draw_text(target, label, (rect.x + 24, rect.centery), 28, DARK if selected else INK, "midleft", True)
        panel = Rect(480, 166, 760, 398)
        if self._index == self.GARAGE:
            self._draw_details(target, "Garage", ("garage", "piston", "turbo"),
                               ("Buy cars and parts with the gold and silver", "you win in races and find on the road."), panel)
        else:
            mode = GAME_MODES[self._index]
            self._draw_details(target, mode.label, mode.icons, mode.summary, panel)
        draw_badge(target, self.app.profile)
        draw_text(target, self.app.pads.hint(
            "Up/Down to choose, Enter to continue, G for the garage, Esc to change driver, F9 music, F10 effects",
            "{A} to continue, {Y} for the garage, {B} to change driver"), (56, 672), 20, MUTED)

    def _draw_details(self, target: Surface, title: str, icons: tuple[str, ...], summary: tuple[str, ...], rect: Rect) -> None:
        pygame.draw.rect(target, CARD, rect, border_radius=18)
        road = Rect(rect.x, rect.y + 36, rect.w, 170)
        draw_road(target, road)
        target.blit(self._car, self._car.get_rect(center=(road.x + 170, road.centery)))
        for i, icon in enumerate(icons):
            draw_icon(target, icon, Rect(road.x + 330 + i * 130, road.centery - 46, 92, 92))
        draw_text(target, title, (rect.x + 36, rect.y + 224), 44, INK, bold=True)
        for i, line in enumerate(summary):
            draw_text(target, line, (rect.x + 36, rect.y + 284 + i * 32), 24, MUTED)
