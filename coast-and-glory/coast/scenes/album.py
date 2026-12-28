"""The photos of the day, one after the other, and all together at the end."""
from __future__ import annotations

import math
from random import Random

import pygame
from pygame import Surface

from ..audio import Cue
from ..drive import Phase, Run
from ..gamepad import A, B, BACK, START
from ..ui import INK, MUTED, draw_text
from ..view.hud import SUN, polaroid
from .base import Scene


class AlbumScene(Scene):
    is_overlay = True
    freezes_below = False
    pad_keys = {A: pygame.K_RETURN, START: pygame.K_RETURN, B: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}
    cues: dict = {}

    FLIGHT, SHOWN = 0.45, 3.0     # seconds in which a photo lands, and until the next one
    ALL = 6.0

    def __init__(self, app, run: Run, then) -> None:
        """Afterwards, the scene that then() makes takes over."""
        super().__init__(app)
        self._run, self._then = run, then
        self._rng, self._time = Random(len(run.route[-1])), 0.0
        self._number = -1             # of the photo on top; one more than there are: all of them
        self._pile = Surface(app.stage.canvas.get_size(), pygame.SRCALPHA)
        self._top: tuple[Surface, tuple[int, int]] | None = None
        self._all: list[tuple[Surface, tuple[int, int]]] = []
        self._next()

    @property
    def is_complete(self) -> bool:
        return self._number >= len(self._run.passenger.photos)

    def _next(self) -> None:
        photos = self._run.passenger.photos
        if self._top:
            image, middle = self._top
            self._pile.blit(image, image.get_rect(center=middle))
        self._number, self._time, self._top = self._number + 1, 0.0, None
        size = self.app.stage.canvas.get_size()
        if not self.is_complete:
            self._top = self._print(self._number, 700), (size[0] // 2 + self._rng.randrange(-50, 51), size[1] // 2 + 26 + self._rng.randrange(-16, 17))
            self.app.audio.play(Cue.PHOTO)
        elif self._number == len(photos):
            columns = min(3, len(photos))
            rows = math.ceil(len(photos) / columns)
            for i in range(len(photos)):
                in_row = columns if i < columns * (rows - 1) else len(photos) - columns * (rows - 1)
                x = size[0] / 2 + (i % columns - (in_row - 1) / 2) * 384
                self._all.append((self._print(i, 370), (int(x), int(size[1] / 2 + 34 + (i // columns - (rows - 1) / 2) * 292))))

    def _print(self, number: int, width: int) -> Surface:
        photo = self._run.passenger.photos[number]
        paper = polaroid(self.app.scenery.postcards.photo(photo.stage.name), width, photo.stage.outing.caption, photo.is_golden, photo.is_grand)
        return pygame.transform.rotozoom(paper, self._rng.uniform(1.0, 4.5) * (-1 if number % 2 else 1), 1.0)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE or event.key in (pygame.K_RETURN, pygame.K_SPACE) and self.is_complete:
            self._close()
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self._next()

    def _close(self) -> None:
        self.app.scenes.pop()
        self.app.scenes.push(self._then())

    def update(self, dt: float) -> None:
        self._time += dt
        if self._time > (self.ALL if self.is_complete else self.SHOWN):
            if self.is_complete:
                self._close()
            else:
                self._next()

    def draw(self, target: Surface) -> None:
        target.fill((18, 24, 40, 205))
        middle = target.get_width() // 2
        if self.is_complete:
            for image, at in self._all:
                target.blit(image, image.get_rect(center=at))
            title = "What a day!" if self._run.phase is Phase.ARRIVED else "The day so far"
        else:
            target.blit(self._pile, (0, 0))
            image, at = self._top
            t = min(1.0, self._time / self.FLIGHT)
            drop = (1 - t) ** 2
            target.blit(image, image.get_rect(center=(at[0], at[1] - drop * 620)))
            title = "Remember this?" if self._number == 0 else ""
        if title:
            draw_text(target, title, (middle, 46), 60, SUN, "center", True, True, True)
        hint = self.app.pads.hint("Enter: next    Esc: skip", "{A}: next    {B}: skip")
        draw_text(target, hint, (target.get_width() - 24, target.get_height() - 14), 20, INK if self.is_complete else MUTED, "bottomright", shadow=True)
