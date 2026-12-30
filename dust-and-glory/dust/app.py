from __future__ import annotations

import time
from pathlib import Path

import pygame

from .audio import Audio
from .config import DisplayConfig
from .gamepad import Gamepads
from .icon import paint_icon
from .scenes import SceneStack, TitleScene
from .scores import ScoreBook
from .view.stage import Stage

MOUSE = pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP


class FrameClock:
    """Paces the frames. Waits with time.sleep, which is precise; the clock of pygame can be 16 ms off on Windows."""

    def __init__(self, fps: int) -> None:
        self._frame, self._last = 1 / fps, time.perf_counter()

    def tick(self) -> float:
        """Wait for the next frame. Returns the seconds since the one before."""
        spare = self._last + self._frame - time.perf_counter()
        if spare > 0:
            time.sleep(spare)
        now = time.perf_counter()
        elapsed, self._last = now - self._last, now
        return elapsed


class Application:
    """Owns the window, the main loop and the services shared by all scenes."""

    MAX_FRAME = 0.05    # after a stall, slow down instead of simulating a huge jump

    def __init__(self, display: DisplayConfig = DisplayConfig(), scores: Path | None = None) -> None:
        """scores: the file of the best list; without one, nothing is written."""
        pygame.init()
        self.display = display
        self.stage = Stage(display)
        pygame.display.set_caption(display.title)
        pygame.display.set_icon(paint_icon(64))
        self.audio = Audio()
        self.pads = Gamepads()
        self.scores = ScoreBook(scores)
        self.mouse = 640.0, 360.0           # on the canvas
        self.scenes = SceneStack()
        self.scenes.push(TitleScene(self))
        self._clock = FrameClock(display.max_fps)
        self._running = False

    def quit(self) -> None:
        self._running = False

    def run(self) -> None:
        self._running = True
        self._clock.tick()
        while self._running:
            self.tick(min(self._clock.tick(), self.MAX_FRAME))
        self.audio.close()
        pygame.quit()

    def tick(self, dt: float) -> None:
        self.pads.in_fight = self.scenes.current.is_fight
        pygame.mouse.set_visible(not self.scenes.current.is_fight)
        for event in pygame.event.get():
            self._press(self.pads.handle(event))
            if event.type in MOUSE:
                self.pads.in_use = False
                event = pygame.event.Event(event.type, {**event.dict, "pos": self.stage.to_canvas(event.pos)})
            self.act(event)
        self._press(self.pads.repeat(dt))
        self.scenes.update(dt)
        self.audio.update(dt)
        self.stage.begin()
        self.scenes.draw(self.stage.canvas)
        self.stage.end()

    def _press(self, button: int | None) -> None:
        """A button of a gamepad acts as the key that the current screen assigns to it."""
        key = self.scenes.current.pad_keys.get(button)
        if key is not None:
            self.act(pygame.event.Event(pygame.KEYDOWN, key=key, unicode="", mod=0))

    def act(self, event: pygame.event.Event) -> None:
        if event.type in MOUSE:
            self.mouse = event.pos
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_m and not self.scenes.current.takes_text:
            self.audio.toggle_mute()
        else:
            cue = self.scenes.current.cues.get(event.key) if event.type == pygame.KEYDOWN else None
            if cue:
                self.audio.play(cue)
            self.scenes.handle(event)
