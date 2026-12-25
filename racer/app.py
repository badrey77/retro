from __future__ import annotations

import pygame

from .audio import AudioSystem
from .config import DisplayConfig
from .race import RaceConfig
from .scenes import SceneRouter, SceneStack


class Application:
    """Owns the window, the main loop and the services shared by all scenes."""

    MAX_FRAME = 0.1   # after a stall, slow down instead of simulating a huge jump

    def __init__(self, seed: str | None = None, display: DisplayConfig = DisplayConfig()) -> None:
        pygame.init()
        self.display = display
        self._screen = pygame.display.set_mode(display.size, pygame.SCALED | pygame.RESIZABLE)
        pygame.display.set_caption(display.title)
        self._clock = pygame.time.Clock()
        self._running = False
        self.audio = AudioSystem.create()
        self.scenes = SceneStack()
        self.router = SceneRouter(self)
        self.router.show_modes(RaceConfig(seed or ""))

    def quit(self) -> None:
        self._running = False

    def run(self) -> None:
        self._running = True
        self._clock.tick()
        while self._running:
            self.tick(min(self._clock.tick(self.display.max_fps) / 1000, self.MAX_FRAME))
        pygame.quit()

    def tick(self, dt: float) -> None:
        for event in pygame.event.get():
            self._dispatch(event)
        self.scenes.update(dt)
        self.scenes.draw(self._screen)
        pygame.display.flip()

    def _dispatch(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        else:
            self.scenes.handle(event)
