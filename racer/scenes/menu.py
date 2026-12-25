from __future__ import annotations

from abc import ABC, abstractmethod
from random import SystemRandom
from typing import Generic, Sequence, TypeVar

import pygame
from pygame import Rect, Surface

from ..config import Difficulty, RaceConfig
from ..render.ui import ACCENT, INK, MUTED, TrackMap, draw_text
from ..track import TrackFactory
from .base import Scene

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
        if event.key == pygame.K_BACKSPACE:
            self.value = self.value[:-1]
        elif event.unicode.isalnum() and len(self.value) < self.MAX_LENGTH:
            self.value += event.unicode


class MenuScene(Scene):
    PREVIEW_DELAY = 0.15   # wait for typing to settle before generating

    def __init__(self, app, config: RaceConfig | None = None, seed: str | None = None) -> None:
        super().__init__(app)
        defaults = config or RaceConfig(seed="")
        self._seed = SeedItem("Track seed", defaults.seed or seed)
        self._laps = ChoiceItem("Laps", (1, 2, 3, 5, 10), defaults.laps)
        self._opponents = ChoiceItem("Opponents", tuple(range(8)), defaults.opponents)
        self._difficulty = ChoiceItem("Difficulty", tuple(Difficulty), defaults.difficulty)
        self._items: list[MenuItem] = [self._seed, self._laps, self._opponents, self._difficulty]
        self._selected = 0
        self._defaults = defaults
        self._factory = TrackFactory(defaults.track, defaults.car)
        self._wait = 0.0
        self._build_preview()

    def _build_preview(self) -> None:
        self._track = self._factory.create(self._seed.value)
        self._map = TrackMap(self._track, Rect(580, 90, 650, 520), 14)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        item, seed_before = self._items[self._selected], self._seed.value
        if event.key == pygame.K_ESCAPE:
            self.app.quit()
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            step = 1 if event.key == pygame.K_DOWN else -1
            self._selected = (self._selected + step) % len(self._items)
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            item.change(1 if event.key == pygame.K_RIGHT else -1)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self._start()
        else:
            item.type(event)
        if self._seed.value != seed_before:
            self._wait = self.PREVIEW_DELAY

    def _start(self) -> None:
        from .race import RaceScene   # the two scenes lead to each other
        if not self._seed.value:
            return
        if self._track.seed != self._seed.value:
            self._build_preview()
        config = RaceConfig(self._seed.value, self._laps.value, self._opponents.value,
                            self._difficulty.value, self._defaults.track, self._defaults.car)
        self.app.scenes.reset(RaceScene(self.app, config, self._track))

    def update(self, dt: float) -> None:
        if self._wait > 0:
            self._wait -= dt
            if self._wait <= 0 and self._seed.value:
                self._build_preview()

    def draw(self, target: Surface) -> None:
        theme = self._track.theme
        target.fill((22, 26, 32))
        pygame.draw.rect(target, theme.ground, (530, 0, 750, 720))
        for x in range(530, 1280, 150):
            pygame.draw.rect(target, theme.ground_alt, (x, 0, 75, 720))
        self._map.draw(target)
        plate = Rect(580, 640, 650, 44)
        pygame.draw.rect(target, (22, 26, 32), plate, border_radius=10)
        draw_text(target, f"{theme.name}, {self._track.length / 10:.0f} m lap", plate.center, 22, INK, "center")
        draw_text(target, self.app.display.title, (56, 84), 54, bold=True)
        for i, item in enumerate(self._items):
            self._draw_item(target, item, Rect(40, 200 + i * 66, 450, 56), i == self._selected)
        for i, line in enumerate(("Up/Down select, Left/Right change", "On the seed: Left/Right for a random one, or type",
                                  "Enter to race, Esc to quit")):
            draw_text(target, line, (56, 520 + i * 30), 18, MUTED)

    @staticmethod
    def _draw_item(target: Surface, item: MenuItem, rect: Rect, selected: bool) -> None:
        if selected:
            pygame.draw.rect(target, ACCENT, rect, border_radius=10)
        ink = (22, 26, 32) if selected else INK
        draw_text(target, item.label, (rect.x + 16, rect.centery), 24, ink, "midleft")
        draw_text(target, item.text, (rect.right - 16, rect.centery), 24, ink, "midright", True)
