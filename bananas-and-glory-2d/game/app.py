from __future__ import annotations

import gc
import time
from pathlib import Path

import pygame
from pygame._sdl2.video import Window

from engine.level import THEMES, keys, load
from engine.screen import Screen
from engine.view import View

from ide.link import WIDTH, Link

from .audio import Audio
from .gamepad import Gamepads
from .icon import paint_icon
from .scenes import PAD_KEYS, PlayScene, Scene, TitleScene
from .scores import ScoreBook
from .ui import GOLD, MUTED, draw_bar, draw_text

TITLE = "Bananas & Glory 2D"


class Application:
    """Owns the window, the main loop and the services shared by all scenes."""

    FRAMES = 120        # a second
    MAX_FRAME = 0.05    # after a stall

    def __init__(self, scores: Path | None = None, level: str = "", has_ide: bool = False) -> None:
        """scores: the file of the results; without one, nothing is written. level: begin with it, without the title.
        has_ide: open the window with the scene and the numbers beside the game."""
        self.link = Link() if has_ide else None
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        pygame.mixer.quit()         # the audio opens it the way it needs it
        pygame.display.set_icon(paint_icon(64))
        self.screen = Screen(title=TITLE)
        if has_ide:
            self._make_room()
        self.scores = ScoreBook(scores)
        self.pads = Gamepads()
        self.audio = Audio(self.scores.is_muted)
        self.levels = {key: load(key) for key in keys()}
        self.held: set[int] = set()              # keys, by their place on the keyboard
        self.views: dict[str, View] = {}
        self._running = True
        self._load()
        self.scene: Scene = PlayScene(self, level) if level in self.levels else TitleScene(self)

    @staticmethod
    def _make_room() -> None:
        """Move the window to the left, and make it smaller if the other one needs the place."""
        window, (wide, high) = Window.from_display_module(), pygame.display.get_desktop_sizes()[0]
        w = min(1280, wide - WIDTH)
        if w >= 640:
            window.size = w, w * 9 // 16
            window.position = max(0, (wide - WIDTH - w) // 2), max(32, (high - 48 - w * 9 // 16) // 2)

    def view(self, key: str) -> View:
        return self.views[self.levels[key].theme]

    def go(self, scene: Scene) -> None:
        self.scene = scene

    def quit(self) -> None:
        self._running = False

    def _load(self) -> None:
        """Draw all pictures, and wait for the music."""
        from gallery import make_cast, make_theme
        cast, themes = None, {}
        total = 1 + len(THEMES)
        for i, name in enumerate(("", *THEMES)):
            self._progress(i / total * 0.7, "Combing the monkey" if not name else f"Painting the {name}")
            if not self._running:
                return
            if name:
                themes[name] = make_theme(name)
            else:
                cast = make_cast()
        self.views = {name: View(self.screen, theme, cast) for name, theme in themes.items()}
        shown = -1.0
        while self._running and self.audio.progress < 1:     # drawing all the time would leave no time for recording it
            if self.audio.progress != shown:
                shown = self.audio.progress
                self._progress(0.7 + 0.3 * shown, "Tuning the marimba")
            self._watch_the_door()
            time.sleep(0.02)

    def _watch_the_door(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()

    def _progress(self, share: float, text: str) -> None:
        self._watch_the_door()
        canvas = self.screen.canvas
        self.screen.begin(has_pictures=False)
        x, y = canvas.get_rect().center
        draw_text(canvas, "BANANAS & GLORY", (x, y - 50), 104, GOLD, "center", is_poster=True)
        draw_text(canvas, text, (x, y + 50), 22, MUTED, "center")
        draw_bar(canvas, pygame.Rect(x - 160, y + 80, 320, 14), share, GOLD)
        self.screen.end()

    def run(self) -> None:
        gc.collect()
        gc.freeze()                 # what is there now stays; looking through it again would cost time between two frames
        last = time.perf_counter()
        while self._running:
            time.sleep(max(0.0, last + 1 / self.FRAMES - time.perf_counter()))
            now = time.perf_counter()
            dt, last = min(now - last, self.MAX_FRAME), now
            self.tick(dt)
        self.audio.close()
        if self.link:
            self.link.close()
        pygame.quit()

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
        if self.link:
            self.link.update(dt, self)
        self.screen.begin()
        self.scene.draw(self.screen.canvas)
        self.screen.end()

    def toggle_sound(self) -> None:
        self.audio.toggle_mute()
        self.scores.is_muted = self.audio.is_muted
        self.scores.save()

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
            self.toggle_sound()
        else:
            if self.scene.is_playing:
                self.scene.touch(event.scancode)
            self.scene.press(pygame.K_RETURN if event.key == pygame.K_KP_ENTER else event.key)
