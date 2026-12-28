from __future__ import annotations

from dataclasses import replace

import pygame
from pygame import Rect, Surface

from ..garage import Loadout, PermanentPowerUp, Stat
from ..race import RaceConfig
from ..render.icons import draw_icon
from ..render.sprites import CarSprite
from ..render.ui import ACCENT, DARK, GAIN, INK, LOSS, MUTED, draw_road, draw_stat, draw_text
from ..track import Track
from ..gamepad import A
from .base import MENU_BUTTONS, Scene


class PowerUpScene(Scene):
    """Arcade mode: pick a loadout just before the start."""

    COLUMNS = 4
    CARDS = tuple(PermanentPowerUp)
    SHORT = {Stat.SPEED: "speed", Stat.ACCELERATION: "accel.", Stat.STEADINESS: "steady"}

    def __init__(self, app, config: RaceConfig, track: Track) -> None:
        super().__init__(app)
        self._config = config
        self._track = track
        self._loadout = config.player.loadout
        self._cursor = 0
        self._refused = False
        self._car = CarSprite(config.player.paint.rgb, config.car, config.player.car.model).portrait

    @property
    def _chosen_config(self) -> RaceConfig:
        return replace(self._config, player=replace(self._config.player, loadout=self._loadout))

    pad_keys = {**MENU_BUTTONS, A: pygame.K_SPACE}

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
        elif 0 <= number < 9:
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
        draw_text(target, "Permanent power-ups", (40, 36), 48, bold=True)
        message = (f"You already have {Loadout.LIMIT}. Take one off first." if self._refused
                   else f"{len(self._loadout)} of {Loadout.LIMIT} chosen. They last the whole race; instant ones wait on the track.")
        draw_text(target, message, (40, 100), 22, LOSS if self._refused else MUTED)
        for i, power_up in enumerate(self.CARDS):
            row, column = divmod(i, self.COLUMNS)
            self._draw_card(target, i, power_up, Rect(40 + column * 198, 150 + row * 168, 186, 156))
        self._draw_result(target, Rect(840, 150, 400, 490))
        draw_text(target, self.app.pads.hint("Arrows to move, Space or 1-9 to take or drop, Enter to race, Esc to go back",
                                             "{A} to take or drop, {START} to race, {B} to go back"),
                  (40, 672), 20, MUTED)

    def _draw_card(self, target: Surface, index: int, power_up: PermanentPowerUp, rect: Rect) -> None:
        taken = power_up in self._loadout
        pygame.draw.rect(target, (74, 82, 98) if taken else (38, 43, 52), rect, border_radius=16)
        if index == self._cursor:
            pygame.draw.rect(target, INK, rect.inflate(8, 8), 3, border_radius=19)
        if index < 9:
            draw_text(target, str(index + 1), (rect.x + 12, rect.y + 8), 18, MUTED)
        draw_icon(target, power_up.icon, Rect(rect.centerx - 28, rect.y + 10, 56, 56))
        draw_text(target, power_up.label, (rect.centerx, rect.y + 82), 23, INK, "center", True)
        lines = [(line, INK) for line in power_up.talent]
        for wanted, color in ((lambda v: v > 0, GAIN), (lambda v: v < 0, LOSS)):
            changes = [f"{power_up.effect_on(stat):+d} {self.SHORT[stat]}" for stat in Stat if wanted(power_up.effect_on(stat))]
            if changes:
                lines.append(("  ".join(changes), color))
        for i, (line, color) in enumerate(lines):
            draw_text(target, line, (rect.centerx, rect.y + 110 + i * 24), 17, color, "center")
        if taken:
            badge = Rect(rect.right - 40, rect.y + 8, 32, 32)
            pygame.draw.circle(target, ACCENT, badge.center, 16)
            pygame.draw.lines(target, INK, False, [(badge.x + 9, badge.y + 17), (badge.x + 14, badge.y + 22),
                                                   (badge.x + 23, badge.y + 11)], 4)

    def _draw_result(self, target: Surface, rect: Rect) -> None:
        pygame.draw.rect(target, (38, 43, 52), rect, border_radius=16)
        road = Rect(rect.x, rect.y + 28, rect.w, 150)
        draw_road(target, road, self._track.theme.asphalt)
        target.blit(self._car, self._car.get_rect(center=road.center))
        usual = self._config.player.car.stats
        boosted = self._loadout.applied_to(usual)
        for i, stat in enumerate(Stat):
            draw_stat(target, stat, boosted[stat], usual[stat], Rect(rect.x + 28, rect.y + 212 + i * 90, 344, 60))
