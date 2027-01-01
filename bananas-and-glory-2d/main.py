"""Plays the levels, one after the other: python main.py [level]"""
from __future__ import annotations

import sys
import time

import pygame

from engine.level import keys, load
from engine.runner import Controls
from engine.screen import Screen
from engine.view import View
from engine.world import World

JUMP = {pygame.KSCAN_SPACE}
SPIN = {pygame.KSCAN_X, pygame.KSCAN_LCTRL, pygame.KSCAN_RCTRL, pygame.KSCAN_LSHIFT, pygame.KSCAN_RSHIFT}
LEFT, RIGHT = {pygame.KSCAN_LEFT, pygame.KSCAN_A}, {pygame.KSCAN_RIGHT, pygame.KSCAN_D}      # by their place, so that it is QD on a French keyboard
UP, DOWN = {pygame.KSCAN_UP, pygame.KSCAN_W}, {pygame.KSCAN_DOWN, pygame.KSCAN_S}


class Game:
    """A small shell around the engine, to try levels. The real menus come with the game."""

    FRAMES = 120                  # a second

    def __init__(self, level: str = "") -> None:
        from gallery import make_cast, make_theme
        pygame.init()
        self.screen = Screen(title="Bananas & Glory 2D")
        self._make_cast, self._make_theme = make_cast, make_theme
        self._views: dict[str, View] = {}
        self.names = keys()
        self.at = self.names.index(level) if level in self.names else 0
        self.held: set[int] = set()
        self.controls = Controls()
        self.is_paused, self.is_running = False, True
        self.font, self.big = pygame.font.SysFont("bahnschrift,segoeui,dejavusans", 24), pygame.font.SysFont("impact,dejavusanscondensed", 72)
        self.start()

    def start(self) -> None:
        level = load(self.names[self.at])
        if level.theme not in self._views:
            self._views[level.theme] = View(self.screen, self._make_theme(level.theme), self._make_cast())
        self.view, self.world = self._views[level.theme], World(level)
        self.view.begin(self.world)
        self._since_done = 0.0

    def handle(self, event) -> None:
        if event.type == pygame.QUIT:
            self.is_running = False
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.held.clear()
            self.is_paused = True
        elif event.type == pygame.KEYUP:
            self.held.discard(event.scancode)
        elif event.type == pygame.KEYDOWN:
            self.held.add(event.scancode)
            if event.key == pygame.K_ESCAPE:
                if self.is_paused:
                    self.is_running = False
                self.is_paused = True
            elif self.is_paused:
                self.is_paused = False
            elif event.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            elif event.key == pygame.K_r:
                self.start()
            elif event.key in (pygame.K_n, pygame.K_b):
                self.at = (self.at + (1 if event.key == pygame.K_n else -1)) % len(self.names)
                self.start()
            self.controls.jump |= event.scancode in JUMP
            self.controls.spin |= event.scancode in SPIN

    def tick(self, dt: float) -> None:
        for event in pygame.event.get():
            self.handle(event)
        c, held = self.controls, self.held
        c.x, c.up, c.holds = bool(held & RIGHT) - bool(held & LEFT), bool(held & UP) - bool(held & DOWN), bool(held & JUMP)
        if not self.is_paused:
            share = self.world.update(dt, c)
            for event in self.world.events:
                self.view.tell(event)
            self.world.events.clear()
            self.view.update(dt, share)
            if self.world.is_done:
                self._since_done += dt
                if self._since_done > 3:
                    self.at = (self.at + 1) % len(self.names)
                    self.start()
        self.draw()

    def draw(self) -> None:
        s, world = self.screen, self.world
        s.begin()
        self.view.draw()
        s.flush()
        things = self.view.cast.things
        w, h = s.span
        s.look(0, 0)
        for i in range(world.most_hearts):
            s.sprite(things["h"], -w / 2 + 44 + i * 44, h / 2 - 40, 1.0, tint=(1, 1, 1, 1) if i < world.hearts else (0.15, 0.12, 0.2, 0.6))
        s.sprite(things["b"], -w / 2 + 46, h / 2 - 92, 1.0)
        for i, is_taken in enumerate(world.golds):
            s.sprite(things["G"], w / 2 - 50 - i * 66, h / 2 - 44, 0.9, tint=(1, 1, 1, 1) if is_taken else (0.30, 0.30, 0.42, 0.65))
        self._write(f"{world.bananas} / {len(world.level.of('b'))}", (66, 76), anchor="midleft")
        near = next((t for t in world.level.things if t.kind.isdigit() and abs(t.x - world.runner.x) < 2.5 and abs(t.y - world.runner.y) < 3), None)
        if near:
            self._write(world.level.signs[near.kind], (640, 560), box=True)
        if self.view.time < 2.5:
            self._write(world.level.name, (640, 170), big=True)
        if world.is_done:
            self._write("MADE IT!", (640, 250), big=True)
        if self.is_paused:
            s.dim = 0.45
            self._write("PAUSE", (640, 300), big=True)
            self._write("Any key: go on     Esc: quit     R: again     N, B: next and previous level     F11: full screen", (640, 400))
        s.end()

    def _write(self, text: str, place, anchor: str = "center", big: bool = False, box: bool = False) -> None:
        font, canvas = self.big if big else self.font, self.screen.canvas
        image = font.render(text, True, (255, 222, 84) if big else (255, 255, 255))
        rect = image.get_rect(**{anchor: place})
        if box:
            pygame.draw.rect(canvas, (40, 26, 36, 215), rect.inflate(36, 22), border_radius=14)
        canvas.blit(font.render(text, True, (40, 22, 30)), rect.move(2, 3))
        canvas.blit(image, rect)

    def run(self) -> None:
        last = time.perf_counter()
        while self.is_running:
            time.sleep(max(0.0, last + 1 / self.FRAMES - time.perf_counter()))
            now = time.perf_counter()
            dt, last = min(now - last, 0.05), now
            self.tick(dt)
        pygame.quit()


if __name__ == "__main__":
    Game(sys.argv[1] if len(sys.argv) > 1 else "").run()
