from __future__ import annotations

import pygame

from .audio import AudioSystem
from .config import DisplayConfig
from .gamepad import Gamepads
from .race import RaceConfig
from .profiles import Profile, ProfileStore
from .render.art import AppIcon
from .scenes import SceneRouter, SceneStack
from .storage import PROJECT, save_folder
from .view3d.cars import CarStudio
from .view3d.stage import Stage


class Application:
    """Owns the window, the main loop and the services shared by all scenes."""

    MAX_FRAME = 0.1   # after a stall, slow down instead of simulating a huge jump

    def __init__(self, seed: str | None = None, display: DisplayConfig = DisplayConfig(),
                 profiles: ProfileStore | None = None) -> None:
        pygame.init()
        self.display = display
        self.stage = Stage(display)
        self.studio = CarStudio(self.stage)
        pygame.display.set_caption(display.title)
        pygame.display.set_icon(pygame.transform.smoothscale(AppIcon().paint(), (64, 64)))
        self._clock = pygame.time.Clock()
        self._running = False
        self.audio = AudioSystem.create()
        self.pads = Gamepads()
        self.profiles = profiles or ProfileStore(save_folder(), PROJECT / "records.json")
        self.profile: Profile | None = None
        self.scenes = SceneStack()
        self.router = SceneRouter(self)
        self.router.show_title(RaceConfig(seed or ""))

    def sign_in(self, profile: Profile) -> None:
        self.profile = profile
        self.audio.settings = profile.sound
        self.save()

    def save(self) -> None:
        if self.profile:
            self.profiles.save(self.profile)

    def quit(self) -> None:
        self._running = False

    def run(self) -> None:
        self._running = True
        self._clock.tick()
        while self._running:
            self.tick(min(self._clock.tick(self.display.max_fps) / 1000, self.MAX_FRAME))
        self.save()
        pygame.quit()

    def tick(self, dt: float) -> None:
        for event in pygame.event.get():
            self._dispatch(event)
        self._press(self.pads.repeat(dt))
        self.scenes.update(dt)
        self.audio.tick(self.scenes.music)
        self.stage.begin()
        self.scenes.draw(self.stage.canvas)
        self.stage.end()

    def _press(self, button: int | None) -> None:
        """A button of a gamepad acts as the key that the current screen assigns to it."""
        key = self.scenes.current.pad_keys.get(button)
        if key is not None:
            self._act(pygame.event.Event(pygame.KEYDOWN, key=key, unicode="", mod=0))

    def _dispatch(self, event: pygame.event.Event) -> None:
        was_in_use = self.pads.in_use
        self._press(self.pads.handle(event))
        if event.type != pygame.CONTROLLERDEVICEREMOVED or was_in_use and not self.pads.in_use:
            self._act(event)

    def _act(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_F9, pygame.K_F10):
            self._toggle_sound(event.key)
        else:
            cue = self.scenes.current.cues.get(event.key) if event.type == pygame.KEYDOWN else None
            if cue:
                self.audio.play(cue)
            self.scenes.handle(event)

    def _toggle_sound(self, key: int) -> None:
        settings = self.audio.settings
        if key == pygame.K_F9:
            settings.music = not settings.music
        else:
            settings.effects = not settings.effects
