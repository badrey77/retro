from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import replace
from random import SystemRandom
from typing import Generic, Sequence, TypeVar

import pygame
from pygame import Rect, Surface

from ..config import Difficulty
from ..garage import Paint
from ..race import RaceConfig
from ..render.sprites import CarSprite
from ..render.ui import ACCENT, DARK, INK, MUTED, TrackMap, draw_road, draw_text
from ..track import Track, TrackFactory
from ..track.theme import THEMES
from ..gamepad import LB, RB, X, Y
from .base import MENU_BUTTONS, Scene
from .spelling import KEYS, spell

T = TypeVar("T")


class MenuItem(ABC):
    def __init__(self, label: str) -> None:
        self.label = label

    @property
    @abstractmethod
    def text(self) -> str: ...

    def change(self, direction: int) -> None:
        """React to the left and right keys."""

    def type(self, event: pygame.event.Event) -> None:
        """React to any other key."""

    def draw_value(self, target: Surface, rect: Rect, ink) -> None:
        draw_text(target, self.text, (rect.right - 16, rect.centery), 24, ink, "midright", True)


class ChoiceItem(MenuItem, Generic[T]):
    def __init__(self, label: str, options: Sequence[T], selected: T) -> None:
        super().__init__(label)
        self._options = options
        self._index = options.index(selected)

    @property
    def value(self) -> T:
        return self._options[self._index]

    @property
    def text(self) -> str:
        return getattr(self.value, "label", str(self.value))

    def change(self, direction: int) -> None:
        self._index = (self._index + direction) % len(self._options)


class PaintItem(ChoiceItem[Paint]):
    def draw_value(self, target: Surface, rect: Rect, ink) -> None:
        super().draw_value(target, rect, ink)
        swatch = Rect(rect.right - 160, rect.centery - 11, 34, 22)
        pygame.draw.rect(target, self.value.rgb, swatch, border_radius=5)
        pygame.draw.rect(target, ink, swatch, 2, border_radius=5)


class LandscapeItem(ChoiceItem):
    @property
    def text(self) -> str:
        return self.value.name if self.value else "By seed"


class SeedItem(MenuItem):
    MAX_LENGTH = 12

    def __init__(self, label: str, seed: str | None) -> None:
        super().__init__(label)
        self.value = (seed or "")[:self.MAX_LENGTH] or self._random_seed()

    @property
    def text(self) -> str:
        return self.value or "type a seed"

    @staticmethod
    def _random_seed() -> str:
        return str(SystemRandom().randrange(10000, 100000))

    def change(self, direction: int) -> None:
        self.value = self._random_seed()

    def type(self, event: pygame.event.Event) -> None:
        if event.key in KEYS:
            self.value = spell(self.value, event.key, self.MAX_LENGTH)
        elif event.key == pygame.K_BACKSPACE:
            self.value = self.value[:-1]
        elif event.unicode.isalnum() and len(self.value) < self.MAX_LENGTH:
            self.value += event.unicode


class MenuScene(Scene):
    """Race setup: track, rivals and paint."""

    PREVIEW_DELAY = 0.15   # wait for typing to settle before generating

    def __init__(self, app, defaults: RaceConfig, track: Track | None = None) -> None:
        super().__init__(app)
        self._seed = SeedItem("Track seed", defaults.seed)
        mode = defaults.mode
        self._landscape = LandscapeItem("Landscape", (None, *THEMES), defaults.landscape)
        self._laps = ChoiceItem("Laps", mode.lap_choices, defaults.laps)
        self._opponents = ChoiceItem("Opponents", tuple(mode.opponents), mode.opponent_count(defaults.opponents))
        self._difficulty = ChoiceItem("Difficulty", tuple(Difficulty), defaults.difficulty)
        self._paint = PaintItem("Car color", tuple(Paint), defaults.player.paint)
        offered = ((self._seed, True), (self._landscape, True), (self._laps, mode.uses_laps), (self._opponents, not mode.is_solo),
                   (self._difficulty, mode.uses_difficulty), (self._paint, True))
        self._items: list[MenuItem] = [item for item, is_used in offered if is_used]
        self._portraits: dict[Paint, Surface] = {}
        self._selected = 0
        self._defaults = defaults
        self._model = mode.player_car(defaults.player.car).model
        self._factory = TrackFactory(defaults.track, defaults.car)
        self._wait = 0.0
        self._build_preview(track)

    pad_keys = {**MENU_BUTTONS, LB: pygame.K_PAGEUP, RB: pygame.K_PAGEDOWN, X: pygame.K_INSERT, Y: pygame.K_BACKSPACE}

    def _build_preview(self, track: Track | None = None) -> None:
        self._track = track or self._factory.create(self._seed.value, self._defaults.mode.has_pit_lane, self._landscape.value)
        self._shown = self._wanted
        self._map = TrackMap(self._track, Rect(580, 20, 650, 450), 12)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        item, before = self._items[self._selected], self._wanted
        if event.key == pygame.K_ESCAPE:
            self.app.router.show_modes(self._config)
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            step = 1 if event.key == pygame.K_DOWN else -1
            self._selected = (self._selected + step) % len(self._items)
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            item.change(1 if event.key == pygame.K_RIGHT else -1)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self._continue()
        else:
            item.type(event)
        if self._wanted != before:
            self._wait = self.PREVIEW_DELAY

    @property
    def _wanted(self) -> tuple:
        """What decides which circuit to build."""
        return self._seed.value, self._landscape.value

    @property
    def _config(self) -> RaceConfig:
        return replace(self._defaults, seed=self._seed.value, landscape=self._landscape.value, laps=self._laps.value,
                       opponents=self._defaults.opponents if self._defaults.mode.is_solo else self._opponents.value,
                       difficulty=self._difficulty.value,
                       player=replace(self._defaults.player, paint=self._paint.value))

    def _continue(self) -> None:
        if not self._seed.value:
            return
        if self._shown != self._wanted:
            self._build_preview()
        self.app.router.leave_setup(self._config, self._track)

    def update(self, dt: float) -> None:
        if self._wait > 0:
            self._wait -= dt
            if self._wait <= 0 and self._seed.value:
                self._build_preview()

    def draw(self, target: Surface) -> None:
        theme = self._track.theme
        target.fill(DARK)
        pygame.draw.rect(target, theme.ground, (530, 0, 750, 720))
        for x in range(530, 1280, 150):
            pygame.draw.rect(target, theme.ground_alt, (x, 0, 75, 720))
        self._map.draw(target)
        plate = Rect(780, 474, 250, 40)
        pygame.draw.rect(target, DARK, plate, border_radius=10)
        draw_text(target, f"{theme.name}, {self._track.length / 10:.0f} m lap", plate.center, 20, INK, "center")
        self._draw_car(target, Rect(530, 536, 750, 160))
        draw_text(target, self.app.display.title, (56, 44), 54, bold=True)
        draw_text(target, f"{self._defaults.mode.label} mode", (56, 112), 24, MUTED)
        for i, item in enumerate(self._items):
            self._draw_item(target, item, Rect(40, 172 + i * 62, 450, 54), i == self._selected)
        onward = "to choose power-ups" if self._defaults.mode.has_permanent_power_ups else "to race"
        hint = self.app.pads.hint
        for i, line in enumerate(("Up/Down select, Left/Right change",
                                  hint("On the seed: Left/Right for a random one, or type",
                                       "On the seed: {LB}/{RB} letter, {X} add, {Y} erase"),
                                  hint(f"Enter {onward}, Esc to go back", f"{{A}} {onward}, {{B}} to go back"))):
            draw_text(target, line, (56, 560 + i * 30), 18, MUTED)

    def _draw_car(self, target: Surface, road: Rect) -> None:
        """The player's car, on a strip of the selected track's asphalt."""
        theme, paint = self._track.theme, self._paint.value
        pygame.draw.rect(target, theme.shoulder, road.inflate(0, 20))
        draw_road(target, road, theme.asphalt)
        if paint not in self._portraits:
            self._portraits[paint] = CarSprite(paint.rgb, self._defaults.car, self._model).portrait
        portrait = self._portraits[paint]
        target.blit(portrait, portrait.get_rect(center=road.center))

    @staticmethod
    def _draw_item(target: Surface, item: MenuItem, rect: Rect, selected: bool) -> None:
        if selected:
            pygame.draw.rect(target, ACCENT, rect, border_radius=10)
        ink = DARK if selected else INK
        draw_text(target, item.label, (rect.x + 16, rect.centery), 24, ink, "midleft")
        item.draw_value(target, rect, ink)
