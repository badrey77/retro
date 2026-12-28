from __future__ import annotations

import sys
import time

import pygame

from .audio import AudioSystem
from .config import DisplayConfig
from .gamepad import Gamepads
from .icon import paint_icon
from .radio import Receiver
from .road import Journey
from .scenes import LoadingScene, SceneStack
from .scores import ScoreBook, game_folder
from .view.dial import draw_dial
from .view.stage import Stage
from .view.world import Scenery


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

    TUNING = pygame.K_PAGEUP, pygame.K_PAGEDOWN
    MAX_FRAME = 0.1    # after a stall, slow down instead of simulating a huge jump

    def __init__(self, scores: ScoreBook | None = None, display: DisplayConfig = DisplayConfig()) -> None:
        sys.setswitchinterval(0.0004)    # the thread that composes the music must not hold up the picture
        pygame.init()
        self.display = display
        self.stage = Stage(display)
        pygame.display.set_caption(display.title)
        pygame.display.set_icon(paint_icon(64))
        self.scores = scores or ScoreBook(game_folder() / "coast-and-glory-scores.json")
        self.radio = Receiver(self.scores.station)
        self.audio = AudioSystem.create(self.radio)
        self.pads = Gamepads()
        self.journey = Journey()
        self.scenery = Scenery(self.journey, self.stage)
        self.scenes = SceneStack()
        self.scenes.push(LoadingScene(self))
        self._clock = FrameClock(display.max_fps)
        self._running = False

    def quit(self) -> None:
        self._running = False

    def run(self) -> None:
        self._running = True
        self._clock.tick()
        while self._running:
            self.tick(min(self._clock.tick(), self.MAX_FRAME))
        self.scores.remember()
        self.audio.close()
        pygame.quit()

    def tick(self, dt: float) -> None:
        self.pads.stick_drives = self.scenes.current.stick_drives
        for event in pygame.event.get():
            self._dispatch(event)
        self._press(self.pads.repeat(dt))
        self.scenes.update(dt)
        self.audio.tick(dt)
        self.stage.begin()
        self.scenes.draw(self.stage.canvas)
        draw_dial(self.stage.canvas, self.radio, self.scenes.current.radio_at, time.perf_counter())
        self.stage.end()

    def _press(self, button: int | None) -> None:
        """A button of a gamepad acts as the key that the current screen assigns to it."""
        key = self.scenes.current.pad_keys.get(button)
        if key is not None:
            self.act(pygame.event.Event(pygame.KEYDOWN, key=key, unicode="", mod=0))

    def _dispatch(self, event: pygame.event.Event) -> None:
        self._press(self.pads.handle(event))
        self.act(event)

    def act(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F9:
            self.radio.switch()
        elif event.type == pygame.KEYDOWN and (event.key in self.TUNING or event.key == pygame.K_t and not self.scenes.current.takes_letters):
            is_back = event.key == pygame.K_PAGEDOWN or event.key == pygame.K_t and event.mod & pygame.KMOD_SHIFT
            self.radio.tune(-1 if is_back else 1)
            self.scores.station = self.radio.station.name
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_m and not self.scenes.current.takes_letters:
            self.audio.toggle_mute()
        else:
            cue = self.scenes.current.cues.get(event.key) if event.type == pygame.KEYDOWN else None
            if cue:
                self.audio.play(cue)
            self.scenes.handle(event)
