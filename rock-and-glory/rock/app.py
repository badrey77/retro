from __future__ import annotations

import gc
import time
from pathlib import Path

import pygame

from .audio import Audio
from .config import DisplayConfig
from .gamepad import Gamepads
from .icon import paint_icon
from .scenes import Scene, TitleScene
from .scores import ScoreBook
from .view.show import Show
from .view.stage import Stage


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

    MAX_FRAME = 0.05    # after a stall; the song itself follows the sound card

    def __init__(self, display: DisplayConfig = DisplayConfig(), scores: Path | None = None) -> None:
        """scores: the file of the results; without one, nothing is written."""
        pygame.mixer.pre_init(44100, -16, 2, 256)
        pygame.init()
        pygame.mixer.quit()         # the audio opens it the way it needs it
        self.stage = Stage(display)
        pygame.display.set_caption(display.title)
        pygame.display.set_icon(paint_icon(64))
        self.scores = ScoreBook(scores)
        self.pads = Gamepads()
        self.audio = Audio()
        self.show = Show(self.stage)
        self.scene: Scene = TitleScene(self)
        self._clock = FrameClock(display.max_fps)
        self._running = False

    def go(self, scene: Scene) -> None:
        self.scene = scene

    def quit(self) -> None:
        self._running = False

    def run(self) -> None:
        self._running = True
        gc.freeze()                 # what is there now stays; looking through it again would cost time between two beats
        self._clock.tick()
        while self._running:
            self.tick(min(self._clock.tick(), self.MAX_FRAME))
        self.audio.close()
        pygame.quit()

    def tick(self, dt: float) -> None:
        for event in pygame.event.get():
            self.pads.in_fight = self.scene.is_playing
            self._button(self.pads.handle(event))
            if event.type == pygame.QUIT:
                self.quit()
            elif event.type == pygame.WINDOWFOCUSLOST:
                self.scene.lose_focus()
            elif event.type == pygame.KEYDOWN:
                self._key(event.key)
        self._button(self.pads.repeat(dt))
        pygame.mouse.set_visible(not self.scene.is_playing)
        self.scene.update(dt)
        self.stage.begin()
        self.scene.draw(self.stage.canvas)
        self.stage.end()

    def _button(self, button: int | None) -> None:
        if button is None:
            return
        if self.scene.is_playing and button in self.scene.buttons:
            self.scene.strike(self.scene.buttons[button])
        elif button in self.scene.pad_keys:
            self._press(self.scene.pad_keys[button])

    def _key(self, key: int) -> None:
        if key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif self.scene.is_playing and key in self.scene.keys:
            self.scene.strike(self.scene.keys[key])
        elif key == pygame.K_m and not self.scene.is_playing:       # next to a drum on some keyboards
            self.audio.toggle_mute()
        else:
            self._press(key)

    def _press(self, key: int) -> None:
        cue = self.scene.cues.get(key)
        if cue:
            self.audio.play(cue)
        self.scene.press(key)
