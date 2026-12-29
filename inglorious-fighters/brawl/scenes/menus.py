"""Title, pause, result and the list of moves."""
from __future__ import annotations

import random
from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface

from ..controls import ALONE, FIRST, SECOND, key_name
from ..fight import SKILLS, STYLES, Computer, Level, Match, Rules, Style
from ..places import PLACES
from ..ui import INK, MUTED, draw_panel, draw_text, font, text_width
from ..view.hud import GOLD, draw_hint
from ..view.practice import BAD, GOOD, heights, signed, spaced
from .base import Scene
from .fight import Bout, Dummy, FightScene
from .ladder import BestScene, draw_best
from .select import SelectScene

if TYPE_CHECKING:
    from ..app import Application

LEFT, RIGHT, UP, DOWN = pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN
ENTER = pygame.K_RETURN, pygame.K_KP_ENTER


class Entry:
    """A line of a menu. With choices, left and right change it."""

    def __init__(self, text: str, act: Callable[[], None], choices: tuple[str, ...] = (), chosen: int = 0, on_change: Callable[[int], None] | None = None) -> None:
        self.text, self.act, self.choices, self.chosen, self._on_change = text, act, choices, chosen, on_change

    def change(self, step: int) -> None:
        if self.choices:
            self.chosen = (self.chosen + step) % len(self.choices)
            if self._on_change:
                self._on_change(self.chosen)


class Menu:
    LINE = 50

    def __init__(self, entries: list[Entry]) -> None:
        self.entries, self.at = entries, 0

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (UP, DOWN):
            self.at = (self.at + (1 if event.key == DOWN else -1)) % len(self.entries)
        elif event.key in (LEFT, RIGHT):
            self.entries[self.at].change(1 if event.key == RIGHT else -1)
        elif event.key in ENTER:
            self.entries[self.at].act()

    def draw(self, target: Surface, top: int, width: int = 460, middle: int | None = None) -> None:
        middle = middle or target.get_width() // 2
        for i, entry in enumerate(self.entries):
            rect = Rect(0, 0, width, self.LINE - 8)
            rect.midtop = middle, top + i * self.LINE
            draw_panel(target, rect, 215 if i == self.at else 150)
            if i == self.at:
                pygame.draw.rect(target, GOLD, rect, 2, border_radius=10)
            color = INK if i == self.at else MUTED
            if entry.choices:
                draw_text(target, entry.text, (rect.x + 22, rect.centery), 24, color, "midleft", True)
                x = rect.right - 84
                draw_text(target, entry.choices[entry.chosen], (x, rect.centery), 22, GOLD if i == self.at else MUTED, "center", True)
                for sign in (-1, 1):
                    tip = x + sign * 72
                    pygame.draw.polygon(target, color, ((tip, rect.centery), (tip - sign * 10, rect.centery - 7), (tip - sign * 10, rect.centery + 7)))
            else:
                draw_text(target, entry.text, rect.center, 24, color, "center", True)


def logo(size: int = 92) -> Surface:
    face = font(size, True, True)
    words = [face.render(word, True, (255, 255, 255)) for word in ("INGLORIOUS", "FIGHTERS")]
    width = max(w.get_width() for w in words) + 60
    height = words[0].get_height()
    image = Surface((width, round(height * 1.86)), pygame.SRCALPHA)
    for k, (word, top, bottom) in enumerate(zip(words, ((255, 240, 190), (255, 150, 120)), ((255, 150, 40), (196, 28, 36)))):
        x, y = (width - word.get_width()) // 2 + (-14 if k == 0 else 14), round(k * height * 0.80)
        fill = word.copy()
        shade = Surface(word.get_size(), pygame.SRCALPHA)
        for row in range(height):
            t = min(1.0, max(0.0, (row / height - 0.2) / 0.6))
            shade.fill((*(round(a + (b - a) * t) for a, b in zip(top, bottom)), 255), (0, row, word.get_width(), 1))
        fill.blit(shade, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        dark = word.copy()
        dark.fill((26, 14, 34, 255), special_flags=pygame.BLEND_RGBA_MULT)
        for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4), (3, 3), (-3, 3), (3, -3), (-3, -3), (7, 8), (5, 6)):
            image.blit(dark, (x + dx, y + dy + 4))
        image.blit(fill, (x, y + 4))
    return image


class TitleScene(Scene):
    """Two computer fighters show in the background what the game is about."""

    def __init__(self, app: "Application") -> None:
        super().__init__(app)
        self._skill = 1
        self._logo = logo()
        levels = tuple(s.name for s in SKILLS)
        self.menu = Menu([
            Entry("Fight them all", lambda: self._start(FightScene.LADDER), levels, self._skill, self._choose),
            Entry("Single fight", lambda: self._start(FightScene.ALONE), levels, self._skill, self._choose),
            Entry("Two players", lambda: self._start(FightScene.VERSUS)),
            Entry("Practice", lambda: self._start(FightScene.PRACTICE)),
            Entry("Best list", lambda: app.scenes.push(BestScene(app))),
            Entry("Moves and keys", lambda: app.scenes.push(MovesScene(app))),
            Entry("Quit", app.quit)])
        self._idle = 0.0
        self._new_show()

    def _choose(self, skill: int) -> None:
        self._skill = skill
        for entry in self.menu.entries:
            if entry.choices:
                entry.chosen = skill

    def _new_show(self) -> None:
        match, computers = Match(tuple(random.sample(STYLES, 2)), Rules(wins=1), random.choice(PLACES)), (Computer(SKILLS[2]), Computer(SKILLS[2]))
        self._show = Bout(self.app, match, lambda eye: (computers[0].command(*match.fighters), computers[1].command(*match.fighters[::-1])), True, 0.95)

    def _start(self, mode: str) -> None:
        self.app.scenes.push(SelectScene(self.app, mode, self._skill))

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            self._idle = 0.0
        self.menu.handle(event)

    def update(self, dt: float) -> None:
        self._idle += dt
        self._show.update(dt)
        if self._show.match.is_over:
            self._new_show()

    def draw(self, target: Surface) -> None:
        self._show.draw()
        target.blit(self._logo, self._logo.get_rect(midtop=(330, 40)))
        self.menu.draw(target, 292, 420, 330)
        if self._idle % 24 > 12 and self.app.scores.entries:      # nobody is there: show what there is to beat
            draw_best(target, Rect(610, 96, 626, 480), self.app.scores)
        draw_hint(target, self.app.pads.hint("Arrow keys: choose     Enter: go     F11: full screen     M: sound", "D-pad: choose     {A}: go"))


class _Overlay(Scene):
    is_overlay = True

    def _shade(self, target: Surface, opacity: int = 130) -> None:
        shade = Surface(target.get_size(), pygame.SRCALPHA)
        shade.fill((12, 10, 22, opacity))
        target.blit(shade, (0, 0))


class PauseScene(_Overlay):
    def __init__(self, app: "Application", fight: FightScene) -> None:
        super().__init__(app)
        entries = [Entry("Continue", app.scenes.pop), Entry("Moves and keys", lambda: app.scenes.push(MovesScene(app, fight.styles[0]))),
                   Entry("Start again", self._again), Entry("Other fighters", self._others), Entry("Title screen", self._leave)]
        if fight.mode == FightScene.PRACTICE:
            entries.insert(1, Entry(fight.match.fighters[1].name, app.scenes.pop, Dummy.HABITS, fight.dummy.habit, lambda habit: setattr(fight.dummy, "habit", habit)))
            for k, (text, name) in enumerate((("List of moves", "moves"), ("Buttons", "buttons"), ("Frame data", "frames"))):
                entries.insert(2 + k, Entry(text, app.scenes.pop, ("off", "on"), int(getattr(fight.shown, name)), lambda on, name=name: setattr(fight.shown, name, bool(on))))
        if fight.mode == FightScene.LADDER:
            entries[2:] = [Entry("Give up", self._give_up)]
        self._fight, self.menu = fight, Menu(entries)

    def _again(self) -> None:
        self.app.scenes.pop()
        self._fight.restart()

    def _others(self) -> None:
        self.app.audio.announcer.hush()
        self.app.scenes.pop()
        self.app.scenes.pop()

    def _give_up(self) -> None:
        self.app.scenes.pop()
        self._fight.give_up()

    def _leave(self) -> None:
        self._others()
        while not isinstance(self.app.scenes.current, TitleScene):
            self.app.scenes.pop()

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.scenes.pop()
        else:
            self.menu.handle(event)

    def draw(self, target: Surface) -> None:
        self._shade(target)
        draw_text(target, "Pause", (target.get_width() // 2, 138 if len(self.menu.entries) > 7 else 190), 72, GOLD, "center", True, True, True)
        self.menu.draw(target, 190 if len(self.menu.entries) > 7 else 270)


class ResultScene(PauseScene):
    def __init__(self, app: "Application", fight: FightScene) -> None:
        super().__init__(app, fight)
        self.menu = Menu([Entry("Fight again", self._again), Entry("Other fighters", self._others), Entry("Title screen", self._leave)])

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._leave()
        else:
            self.menu.handle(event)

    def draw(self, target: Surface) -> None:
        a, b = self._fight.match.fighters
        draw_text(target, f"{self._fight.match.winner.name} wins {max(a.wins, b.wins)} : {min(a.wins, b.wins)}", (target.get_width() // 2, 500), 60, GOLD, "center", True, True, True)
        self.menu.draw(target, 548)


class MovesScene(_Overlay):
    """Two pages: the moves of a fighter in sections, and the keys with the rules."""

    LINE, HEAD, TOP = 23, 30, 104
    COLUMNS = (0, "Move"), (176, "Press"), (352, "Height"), (440, "Damage"), (506, "Start"), (558, "Guard")

    def __init__(self, app: "Application", style: Style = STYLES[0]) -> None:
        super().__init__(app)
        self.style, self._shows_keys = style, False

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_ESCAPE, *ENTER):
            self.app.scenes.pop()
        elif event.key in (UP, DOWN):
            self._shows_keys = not self._shows_keys
        elif event.key in (LEFT, RIGHT) and not self._shows_keys:
            self.style = STYLES[(STYLES.index(self.style) + (1 if event.key == RIGHT else -1)) % len(STYLES)]

    def draw(self, target: Surface) -> None:
        self._shade(target, 232)
        if self._shows_keys:
            draw_panel(target, Rect(340, 30, 600, 640), 235)
            self._draw_keys(target, Rect(380, 30, 520, 640))
            draw_hint(target, self.app.pads.hint("Up / Down: moves     Esc: back", "D-pad up / down: moves     {B}: back"))
            return
        draw_panel(target, Rect(12, 12, 1256, 662), 235)
        draw_text(target, f"{self.style.name}, {self.style.art}", (34, 20), 36, GOLD, bold=True, italic=True)
        draw_text(target, "f: towards the opponent    d: down    d/f: both at once    a > b: one after the other    P punch, K kick, G guard", (1250, 26), 16, MUTED, "topright")
        draw_text(target, "Start: frames until it hits    Guard: frames you are ahead (+) or behind (-) if it is guarded", (1250, 48), 16, MUTED, "topright")
        x, y = 34, self.TOP
        self._draw_head(target, x)
        for title, rows in self.style.sections:
            if title == "Combos":
                x, y = 654, self.TOP
                self._draw_head(target, x)
            y = self._draw_section(target, x, y, title, rows)
        draw_hint(target, self.app.pads.hint("Left / Right: other fighter     Up / Down: keys and rules     Esc: back", "D-pad: other fighter, keys and rules     {B}: back"))

    def _draw_head(self, target: Surface, x: int) -> None:
        for dx, text in self.COLUMNS:
            draw_text(target, text, (x + dx, self.TOP - 22), 15, MUTED)

    def _draw_section(self, target: Surface, x: int, y: int, title: str, rows: list) -> int:
        draw_text(target, title, (x, y + 4), 20, GOLD, bold=True)
        pygame.draw.line(target, (92, 80, 48), (x + text_width(title, 20, True) + 12, y + 17), (x + 594, y + 17))
        y += self.HEAD
        for i, (notation, moves) in enumerate(rows):
            last = moves[-1]
            if i % 2 == 0:
                pygame.draw.rect(target, (34, 38, 48), (x - 8, y - 1, 608, self.LINE - 1), border_radius=5)
            is_guardable = last.level not in (Level.GROUND, Level.THROW)
            cells = ((last.name, INK), (spaced(notation), GOLD), (heights(moves), MUTED), (" + ".join(str(m.damage) for m in moves) if len(moves) < 3 else str(sum(m.damage for m in moves)), INK), (str(moves[0].startup), MUTED),
                     (signed(last.guard_frames) if is_guardable else "-", GOOD if is_guardable and last.guard_frames > 0 else BAD if is_guardable and last.guard_frames <= -10 else MUTED))
            for (dx, _), (text, color) in zip(self.COLUMNS, cells):
                draw_text(target, text, (x + dx, y + 1), 17, color)
            y += self.LINE
        return y + 8

    def _draw_keys(self, target: Surface, rect: Rect) -> None:
        x, y = rect.x + 24, 44
        draw_text(target, "Keys and rules", (x, y), 34, GOLD, bold=True, italic=True)
        n = {name: self.app.pads.names[name] for name in "ABXY"}

        def row(name: str, layout) -> tuple[str, str, str, str]:
            return name, *(key_name(getattr(layout, b)[0]) for b in ("punch", "kick", "guard"))

        w = "".join(key_name(getattr(FIRST, d)[0]) for d in ("up", "left", "down", "right"))
        rows = (("", "P", "K", "G"), row("One player: arrows", ALONE), row(f"Player 1: {w}", FIRST), row("Player 2: arrows", SECOND), ("or number pad", "2", "3", "1"), ("Gamepad", n["X"], n["Y"], n["A"]))
        for i, cells in enumerate(rows):
            for cx, cell in zip((x, x + 230, x + 310, x + 390), cells):
                draw_text(target, cell, (cx, y + 52 + i * 32), 20, GOLD if i == 0 else INK)
        texts = (("P punch, K kick, G guard", INK), ("d > f + P: tap down, then forward with punch", MUTED), ("f > f + P: tap forward twice, second time with punch", MUTED), ("Tap forward or back twice: dash", MUTED), ("Tap up or down: step aside", MUTED), ("Hold up: jump     Hold down: crouch", MUTED),
                 ("", INK), ("Guard", GOLD), ("Standing stops high and middle", MUTED), ("Crouching stops low, high goes over you", MUTED), ("Nothing stops a throw: crouch, hit first,", MUTED), ("or press P+G at once to break free", MUTED),
                 ("Out of the ring, and the round is lost", MUTED))
        for i, (text, color) in enumerate(texts):
            draw_text(target, text, (x, y + 256 + i * 27), 20, color)
