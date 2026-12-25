from __future__ import annotations

import pygame
from pygame import Rect, Surface

from ..garage import PowerUp
from ..modes import GAME_MODES, GameMode
from ..race import RaceConfig
from ..render.icons import draw_icon
from ..render.sprites import CarSprite
from ..render.ui import ACCENT, DARK, INK, MUTED, draw_text
from .base import Scene


class ModeSelectScene(Scene):
    """The first screen."""

    CARD = (520, 380)

    def __init__(self, app, config: RaceConfig) -> None:
        super().__init__(app)
        self._config = config
        self._index = GAME_MODES.index(config.mode)
        self._car = CarSprite(config.player.paint.rgb, config.car).portrait

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self.app.quit()
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
            step = 1 if event.key in (pygame.K_RIGHT, pygame.K_DOWN) else -1
            self._index = (self._index + step) % len(GAME_MODES)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.app.router.show_setup(self._config, GAME_MODES[self._index])

    def draw(self, target: Surface) -> None:
        target.fill(DARK)
        middle = target.get_width() // 2
        draw_text(target, self.app.display.title, (middle, 84), 60, anchor="center", bold=True)
        draw_text(target, "Choose a game mode", (middle, 144), 24, MUTED, "center")
        gap = 40
        left = middle - (len(GAME_MODES) * (self.CARD[0] + gap) - gap) // 2
        for i, mode in enumerate(GAME_MODES):
            self._draw_card(target, mode, Rect((left + i * (self.CARD[0] + gap), 200), self.CARD), i == self._index)
        draw_text(target, "Left/Right to choose, Enter to continue, Esc to quit", (middle, 640), 20, MUTED, "center")

    def _draw_card(self, target: Surface, mode: GameMode, rect: Rect, selected: bool) -> None:
        pygame.draw.rect(target, ACCENT if selected else (44, 50, 60), rect, border_radius=18)
        ink = DARK if selected else INK
        road = Rect(rect.x, rect.y + 34, rect.w, 156)
        pygame.draw.rect(target, (70, 72, 78), road)
        for y in (road.y + 6, road.bottom - 10):
            pygame.draw.rect(target, (228, 228, 222), (road.x, y, road.w, 4))
        if mode.has_power_ups:
            target.blit(self._car, self._car.get_rect(center=(rect.x + 130, road.centery)))
            for i, power_up in enumerate((PowerUp.LIGHTNING, PowerUp.ROCK, PowerUp.FLAME)):
                draw_icon(target, power_up, Rect(rect.x + 254 + i * 82, road.centery - 34, 68, 68))
        else:
            for x in (0.27, 0.73):
                target.blit(self._car, self._car.get_rect(center=(rect.x + rect.w * x, road.centery)))
        draw_text(target, mode.label, (rect.x + 32, rect.y + 214), 44, ink, bold=True)
        for i, line in enumerate(mode.summary):
            draw_text(target, line, (rect.x + 32, rect.y + 280 + i * 32), 22, ink)
