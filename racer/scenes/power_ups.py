from __future__ import annotations

from dataclasses import replace

import pygame
from pygame import Rect, Surface

from ..garage import CarStats, Loadout, PowerUp, Stat
from ..race import RaceConfig
from ..render.icons import draw_icon
from ..render.sprites import CarSprite
from ..render.ui import ACCENT, DARK, INK, MUTED, draw_text
from ..track import Track
from .base import Scene


class PowerUpScene(Scene):
    """Arcade mode: pick a loadout just before the start."""

    COLUMNS = 3
    CARDS = tuple(PowerUp)
    GAIN, LOSS = (112, 214, 128), (255, 128, 112)

    def __init__(self, app, config: RaceConfig, track: Track) -> None:
        super().__init__(app)
        self._config = config
        self._track = track
        self._loadout = config.player.loadout
        self._cursor = 0
        self._refused = False
        self._car = CarSprite(config.player.paint.rgb, config.car).portrait

    @property
    def _chosen_config(self) -> RaceConfig:
        return replace(self._config, player=replace(self._config.player, loadout=self._loadout))

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        moves = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1, pygame.K_UP: -self.COLUMNS, pygame.K_DOWN: self.COLUMNS}
        number = event.key - pygame.K_1
        if event.key in moves:
            self._cursor = (self._cursor + moves[event.key]) % len(self.CARDS)
            self._refused = False
        elif event.key == pygame.K_SPACE:
            self._toggle(self._cursor)
        elif 0 <= number < len(self.CARDS):
            self._cursor = number
            self._toggle(number)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.app.router.start_race(self._chosen_config, self._track)
        elif event.key == pygame.K_ESCAPE:
            self.app.router.show_setup(self._chosen_config, track=self._track)

    def _toggle(self, index: int) -> None:
        power_up = self.CARDS[index]
        self._refused = self._loadout.is_full and power_up not in self._loadout
        if not self._refused:
            self._loadout = self._loadout.toggled(power_up)

    def draw(self, target: Surface) -> None:
        target.fill(DARK)
        draw_text(target, "Choose your power-ups", (40, 36), 48, bold=True)
        message = (f"You already have {Loadout.LIMIT}. Take one off first." if self._refused
                   else f"{len(self._loadout)} of {Loadout.LIMIT} chosen. They last the whole race.")
        draw_text(target, message, (40, 100), 22, self.LOSS if self._refused else MUTED)
        for i, power_up in enumerate(self.CARDS):
            row, column = divmod(i, self.COLUMNS)
            self._draw_card(target, i, power_up, Rect(40 + column * 262, 150 + row * 254, 244, 236))
        self._draw_result(target, Rect(840, 150, 400, 490))
        draw_text(target, "Arrows to move, Space or 1-6 to take or drop, Enter to race, Esc to go back",
                  (40, 672), 20, MUTED)

    def _draw_card(self, target: Surface, index: int, power_up: PowerUp, rect: Rect) -> None:
        taken = power_up in self._loadout
        pygame.draw.rect(target, (74, 82, 98) if taken else (38, 43, 52), rect, border_radius=16)
        if index == self._cursor:
            pygame.draw.rect(target, INK, rect.inflate(8, 8), 3, border_radius=19)
        draw_text(target, str(index + 1), (rect.x + 16, rect.y + 12), 20, MUTED)
        draw_icon(target, power_up, Rect(rect.centerx - 42, rect.y + 18, 84, 84))
        draw_text(target, power_up.label, (rect.centerx, rect.y + 126), 28, INK, "center", True)
        draw_text(target, f"+{power_up.bonus} {power_up.raises.label}", (rect.centerx, rect.y + 166), 20,
                  self.GAIN, "center")
        draw_text(target, f"-{power_up.penalty} {power_up.lowers.label}", (rect.centerx, rect.y + 196), 20,
                  self.LOSS, "center")
        if taken:
            badge = Rect(rect.right - 44, rect.y + 12, 32, 32)
            pygame.draw.circle(target, ACCENT, badge.center, 16)
            pygame.draw.lines(target, INK, False, [(badge.x + 9, badge.y + 17), (badge.x + 14, badge.y + 22),
                                                   (badge.x + 23, badge.y + 11)], 4)

    def _draw_result(self, target: Surface, rect: Rect) -> None:
        pygame.draw.rect(target, (38, 43, 52), rect, border_radius=16)
        theme = self._track.theme
        road = Rect(rect.x, rect.y + 28, rect.w, 150)
        pygame.draw.rect(target, theme.asphalt, road)
        for y in (road.y + 6, road.bottom - 10):
            pygame.draw.rect(target, (228, 228, 222), (road.x, y, road.w, 4))
        target.blit(self._car, self._car.get_rect(center=road.center))
        for i, stat in enumerate(Stat):
            self._draw_stat(target, stat, self._loadout.stats[stat], Rect(rect.x + 28, rect.y + 212 + i * 90, 344, 60))

    def _draw_stat(self, target: Surface, stat: Stat, value: int, rect: Rect) -> None:
        change = value - CarStats.AVERAGE
        color = self.GAIN if change > 0 else self.LOSS if change < 0 else INK
        draw_text(target, stat.label, rect.topleft, 22)
        draw_text(target, f"{value} ({change:+d})" if change else str(value), rect.topright, 22, color, "topright", True)
        width = (rect.w + 6) / CarStats.MAX
        for i in range(CarStats.MAX):
            block = Rect(int(rect.x + i * width), rect.y + 34, int(width) - 6, 18)
            pygame.draw.rect(target, color if i < value else (74, 80, 92), block, 0 if i < value else 2, border_radius=4)
