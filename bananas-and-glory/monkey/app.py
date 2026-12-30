from __future__ import annotations

import gc
import time
from pathlib import Path

import pygame

from .audio import Audio
from .config import DisplayConfig
from .gamepad import Gamepads
from .icon import paint_icon
from .scenes import PAD_KEYS, Scene, TitleScene
from .scores import ScoreBook
from .ui import GOLD, MUTED, draw_bar, draw_text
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

    MAX_FRAME = 0.05    # after a stall

    def __init__(self, display: DisplayConfig = DisplayConfig(), scores: Path | None = None) -> None:
        """scores: the file of the results; without one, nothing is written."""
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        pygame.mixer.quit()         # the audio opens it the way it needs it
        self.stage = Stage(display)
        pygame.display.set_caption(display.title)
        pygame.display.set_icon(paint_icon(64))
        self.scores = ScoreBook(scores)
        self.pads = Gamepads()
        self.audio = Audio()
        self.show = Show(self.stage)
        self.held: set[int] = set()        # keys, by their place on the keyboard
        self.scene: Scene = TitleScene(self)
        self._clock = FrameClock(display.max_fps)
        self._running = False

    def go(self, scene: Scene) -> None:
        self.scene = scene

    def quit(self) -> None:
        self._running = False

    def run(self) -> None:
        self._running = True
        self._load()
        gc.freeze()                 # what is there now stays; looking through it again would cost time between two frames
        self._clock.tick()
        while self._running:
            self.tick(min(self._clock.tick(), self.MAX_FRAME))
        self.audio.close()
        pygame.quit()

    def _load(self) -> None:
        """Wait for the music. Drawing all the time would leave no time for recording it, so this draws only when something has changed."""
        shown = -1.0
        while self._running and self.audio.progress < 1:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
            if self.audio.progress != shown:
                shown = self.audio.progress
                self.stage.begin()
                x, y = self.stage.canvas.get_rect().center
                draw_text(self.stage.canvas, "BANANAS & GLORY", (x, y - 50), 104, GOLD, "center", is_poster=True)
                draw_text(self.stage.canvas, "Tuning the marimba", (x, y + 50), 22, MUTED, "center")
                draw_bar(self.stage.canvas, pygame.Rect(x - 160, y + 80, 320, 14), shown, GOLD)
                self.stage.end()
            time.sleep(0.02)

    def tick(self, dt: float) -> None:
        for event in pygame.event.get():
            self.pads.in_fight = self.scene.is_playing
            self._follow(event)
            self._button(self.pads.handle(event))
            if event.type == pygame.QUIT:
                self.quit()
            elif event.type == pygame.WINDOWFOCUSLOST:
                self.held.clear()
                self.scene.lose_focus()
            elif event.type == pygame.KEYDOWN:
                self._key(event)
        self._button(self.pads.repeat(dt))
        pygame.mouse.set_visible(not self.scene.is_playing)
        self.scene.update(dt)
        self.audio.music(self.scene.music)
        self.audio.update(dt)
        self.stage.begin()
        self.scene.draw(self.stage.canvas)
        self.stage.end()

    def _follow(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            self.held.add(event.scancode)
        elif event.type == pygame.KEYUP:
            self.held.discard(event.scancode)

    def _button(self, button: int | None) -> None:
        if button is None:
            return
        if self.scene.is_playing:
            self.scene.push(button)
        elif button in PAD_KEYS:
            self.scene.press(PAD_KEYS[button])

    def _key(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif event.key == pygame.K_m:
            self.audio.toggle_mute()
        else:
            if self.scene.is_playing:
                self.scene.touch(event.scancode)
            self.scene.press(pygame.K_RETURN if event.key == pygame.K_KP_ENTER else event.key)
