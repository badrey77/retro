"""Title, instructions, pause, result and the best list."""
from __future__ import annotations

import math
from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface, Vector3

from ..audio import Cue
from ..game import CHAPTERS, MODES, SKILLS, STORY, Shootout
from ..game import poses as p
from ..game.people import Person, Role
from ..game.props import furnish
from ..game.ride import Key, Ride
from ..game.shootout import Phase
from ..scores import Entry, rank_of
from ..ui import GAIN, GOLD, INK, MUTED, draw_hint, draw_panel, draw_poster, draw_text, number
from ..view.hud import draw_bars, draw_iris
from ..view.light import EVENING
from ..view.world import World
from .base import MENU_CUES, Scene

if TYPE_CHECKING:
    from ..app import Application

ENTER = pygame.K_RETURN, pygame.K_KP_ENTER
SIGHTS = (       # slow rides around the town
    (Key(0, (15, 9, 47), (-4, 3, 6), 48), Key(11, (4, 4.5, 41), (-1, 2.5, 6), 48)),
    (Key(0, (4.6, 1.0, 14), (-8, 2.4, 6), 52), Key(9, (4.2, 1.3, 1), (-8, 2.4, -5), 52)),
    (Key(0, (-5.4, 4.9, -4), (3, 2, -30), 50), Key(9, (-2.0, 6.2, -6), (0, 6, -58), 46)),
    (Key(0, (-9.6, 1.9, -20), (-17, 1.6, -20.3), 60), Key(9, (-11.2, 2.2, -18.4), (-18, 2.0, -23), 58)))


def how_far(entry: Entry) -> str:
    if entry.chapter == "end":
        return "The end"
    if entry.mode in ("survival", "time", "wanted"):
        return f"{entry.got} caught" if entry.mode == "wanted" else f"{entry.got} stage{'s' * (entry.got != 1)}"
    return next((f"Chapter {c.number}" for c in CHAPTERS if c.key == entry.chapter), "The end")


class Menu:
    """Lines to choose from, with keys or the mouse."""

    def __init__(self, items: list[tuple[str, str]], centre: tuple[int, int], size: int = 36, gap: int = 56) -> None:
        self.items, self.at = items, 0        # key, text
        self._centre, self._size, self._gap = centre, size, gap

    def rect(self, i: int) -> Rect:
        rect = Rect(0, 0, 430, self._gap - 6)
        rect.center = self._centre[0], self._centre[1] + i * self._gap
        return rect

    def handle(self, event: pygame.event.Event, audio) -> str | None:
        """Returns the key of what was chosen."""
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_UP, pygame.K_DOWN):
            self.at = (self.at + (1 if event.key == pygame.K_DOWN else -1)) % len(self.items)
        elif event.type == pygame.KEYDOWN and event.key in ENTER:
            return self.items[self.at][0]
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            over = next((i for i in range(len(self.items)) if self.rect(i).collidepoint(event.pos)), None)
            if over is not None:
                if over != self.at:
                    self.at = over
                    audio.play(Cue.MOVE)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    audio.play(Cue.CONFIRM)
                    return self.items[over][0]
        return None

    def draw(self, target: Surface) -> None:
        for i, (_, text) in enumerate(self.items):
            rect = self.rect(i)
            draw_panel(target, rect, 235 if i == self.at else 165)
            if i == self.at:
                pygame.draw.rect(target, GOLD, rect, 3, border_radius=10)
            draw_poster(target, text, rect.center, self._size if i == self.at else self._size - 5, GOLD if i == self.at else INK)


class TitleScene(Scene):
    def __init__(self, app: "Application", skill: int = 1) -> None:
        super().__init__(app)
        self.world, self.skill = World(app.stage), skill
        self._props, self._rides = furnish(), [Ride(keys) for keys in SIGHTS]
        self._sight = self._time = 0
        self.menu = Menu([], (640, 340), 34, 51)
        self._name_items()
        app.audio.tune("ride")
        app.audio.around("")

    def _name_items(self) -> None:
        self.menu.items = [("play", "Story"), ("level", f"<  {SKILLS[self.skill].name}  >"), ("modes", "More modes"), ("armory", "Armory"), ("best", "Best list"), ("help", "How to play"), ("quit", "Quit")]

    def handle(self, event: pygame.event.Event) -> None:
        turn = 0
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFT, pygame.K_RIGHT) and self.menu.at <= 1:
            turn = 1 if event.key == pygame.K_RIGHT else -1
        chosen = self.menu.handle(event, self.app.audio)
        if chosen == "level":
            turn = -1 if event.type == pygame.MOUSEBUTTONDOWN and event.pos[0] < 640 else 1
        if turn:
            self.skill = (self.skill + turn) % len(SKILLS)
            self._name_items()
        if chosen == "play":
            from .chapter import set_out
            set_out(self.app, self.skill, STORY)
        elif chosen == "modes":
            self.app.scenes.reset(ModesScene(self.app, self.skill))
        elif chosen == "armory":
            from .armory import ArmoryScene
            app, skill = self.app, self.skill
            app.scenes.reset(ArmoryScene(app, lambda: app.scenes.reset(TitleScene(app, skill))))
        elif chosen == "best":
            self.app.scenes.push(BestScene(self.app))
        elif chosen == "help":
            self.app.scenes.push(HelpScene(self.app))
        elif chosen == "quit":
            self.app.quit()

    def update(self, dt: float) -> None:
        self._time += dt
        ride = self._rides[self._sight]
        if self._time >= ride.seconds:
            self._time, self._sight = 0.0, (self._sight + 1) % len(self._rides)
            ride = self._rides[self._sight]
        self.world.look(ride.view(self._time))
        self.world.update(dt)

    def draw(self, target: Surface) -> None:
        self.world.draw([], self._props)
        if self.app.scenes.current is not self:
            return
        draw_bars(target, 0.7)
        draw_poster(target, "Dust & Glory", (640, 178), 128, GOLD)
        draw_poster(target, "A story of the old west", (640, 276), 30, INK)
        self.menu.draw(target)
        book = self.app.scores
        if book.entries:
            best = book.entries[0]
            draw_poster(target, f"Best: {best.name}  {number(best.points)}  {title_of(best.mode)}", (640, 692), 24, INK)


def title_of(mode: str) -> str:
    return next((m.title for m in MODES if m.key == mode), "")


class ModesScene(Scene):
    """Everything apart from the story."""

    def __init__(self, app: "Application", skill: int = 1) -> None:
        super().__init__(app)
        self.skill, self.at, self._time = skill, 0, 0.0
        self.rows = [(m.key, m.title, m.text) for m in MODES if m is not STORY] + [("versus", "Two players", "One bell and two buttons, on one machine. First to three.")]
        self.world, self._props, self._ride = World(app.stage), furnish(), Ride(SIGHTS[2])

    def rect(self, i: int) -> Rect:
        return Rect(150, 100 + i * 108, 980, 98)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_DOWN):
                self.at = (self.at + (1 if event.key == pygame.K_DOWN else -1)) % len(self.rows)
            elif event.key in ENTER:
                self.start()
            elif event.key == pygame.K_ESCAPE:
                self.app.scenes.reset(TitleScene(self.app, self.skill))
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            over = next((i for i in range(len(self.rows)) if self.rect(i).collidepoint(event.pos)), None)
            if over is None:
                return
            if over != self.at:
                self.at = over
                self.app.audio.play(Cue.MOVE)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.app.audio.play(Cue.CONFIRM)
                self.start()

    def start(self) -> None:
        key = self.rows[self.at][0]
        if key == "versus":
            from .duel import VersusScene
            self.app.scenes.reset(VersusScene(self.app))
        else:
            from .chapter import set_out
            set_out(self.app, self.skill, next(m for m in MODES if m.key == key))

    def update(self, dt: float) -> None:
        self._time += dt
        self.world.look(self._ride.view(min(self._time, self._ride.seconds)))
        self.world.update(dt)

    def draw(self, target: Surface) -> None:
        self.world.draw([], self._props)
        draw_poster(target, "More modes", (640, 50), 50, GOLD)
        for i, (key, title, text) in enumerate(self.rows):
            rect, best = self.rect(i), self.app.scores.best_of(key)
            draw_panel(target, rect, 245 if i == self.at else 195)
            if i == self.at:
                pygame.draw.rect(target, GOLD, rect, 3, border_radius=10)
            draw_poster(target, title, (rect.x + 24, rect.y + 32), 34, GOLD if i == self.at else INK, "midleft")
            draw_text(target, text, (rect.x + 28, rect.y + 58), 21, INK)
            if best:
                draw_text(target, f"{best[0].name}  {number(best[0].points)}", (rect.right - 24, rect.y + 16), 24, GAIN, "topright", True)
        draw_hint(target, self.app.pads.hint("Click or Enter: begin   Esc: back", "{A}: begin   {B}: back"))


class _Page(Scene):
    """Something to read in front of the scene underneath."""
    is_overlay = True
    freezes_below = False
    title = ""
    hint = "Click or Esc: back", "{B}: back"

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (*ENTER, pygame.K_ESCAPE, pygame.K_SPACE) or event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.app.scenes.pop()

    def draw(self, target: Surface) -> None:
        draw_panel(target, Rect(190, 40, 900, 620), 232)
        draw_poster(target, self.title, (640, 92), 54, GOLD)
        self.fill(target)
        draw_hint(target, self.app.pads.hint(*self.hint))

    def fill(self, target: Surface) -> None: ...


class HelpScene(_Page):
    title = "How to play"

    def fill(self, target: Surface) -> None:
        pad = self.app.pads
        rows = (("Aim", pad.hint("Mouse", "Left stick")), ("Fire", pad.hint("Left button", "{RT} or {A}")), ("Reload", pad.hint("Right button, R or Space", "{LT}, {X} or {B}")), ("Pause", pad.hint("Esc", "{START}")))
        for i, (what, how) in enumerate(rows):
            draw_text(target, what, (260, 146 + i * 34), 24, GOLD, bold=True)
            draw_text(target, how, (400, 146 + i * 34), 24, INK)
        tips = (
                "A ring closes around everybody who aims at you. The reddest one fires first.",
                "Head 300, body 100. The gun out of the hand 500: he gives up. A hat 200.",
                "Dynamite, cannonballs and rocks can be shot in the air.",
                "Four in a row without a miss raise the multiplier, up to five times.",
                "People with their hands up are friends. Hitting one costs a life and 1000 points.",
                "Red boxes explode. A golden horseshoe is a life.",
                "In a duel: keep the cross in the holster at the bottom until the bell.",
                "Wanted: compare everybody with the poster. Alive pays three times as much.",
                "A ride has three continues. Points pay for guns and upgrades in the armory.")
        from ..ui import wrapped
        y = 286
        for tip in tips:
            pygame.draw.circle(target, GOLD, (262, y + 12), 4)
            for line in wrapped(tip, 20, 790):
                draw_text(target, line, (282, y), 20, INK)
                y += 24
            y += 5


def draw_best(target: Surface, book, mark: Entry | None = None, name: str = "", top: int = 150, mode: str = "arcade") -> None:
    entries = book.best_of(mode)
    for x, text, anchor in ((300, "Name", "topleft"), (570, "Points", "topright"), (690, "Hits", "topright"), (740, "Level", "topleft"), (890, "Got to", "topleft")):
        draw_text(target, text, (x, top), 20, MUTED, anchor)
    for i in range(book.ROWS):
        y = top + 32 + i * 40
        entry = entries[i] if i < len(entries) else None
        color = GOLD if entry is mark and entry else INK
        draw_text(target, f"{i + 1}.", (280, y), 26, MUTED, "topright")
        if not entry:
            draw_text(target, "---", (300, y), 26, MUTED)
            continue
        draw_text(target, name if entry is mark and name else entry.name, (300, y), 28, color, bold=True)
        draw_text(target, number(entry.points), (570, y), 28, color, "topright", True)
        draw_text(target, f"{entry.accuracy} %", (690, y), 26, color, "topright")
        draw_text(target, SKILLS[min(entry.skill, 2)].name, (740, y), 26, color)
        draw_text(target, how_far(entry), (890, y), 26, color)


class BestScene(_Page):
    """One list for each mode."""
    title = "Best list"

    def __init__(self, app: "Application", at: int | None = None) -> None:
        super().__init__(app)
        books = [bool(app.scores.best_of(m.key)) for m in MODES]
        self.at = at if at is not None else books.index(True) if any(books) else 0

    def tab(self, i: int) -> Rect:
        return Rect(212 + i * 172, 124, 166, 38)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.at = (self.at + (1 if event.key == pygame.K_RIGHT else -1)) % len(MODES)
            return
        over = next((i for i in range(len(MODES)) if self.tab(i).collidepoint(event.pos)), None) if event.type == pygame.MOUSEBUTTONDOWN else None
        if over is None:
            super().handle(event)
        else:
            self.at = over
            self.app.audio.play(Cue.MOVE)

    hint = "Left and right: other lists   Click or Esc: back", "Left and right: other lists   {B}: back"

    def fill(self, target: Surface) -> None:
        for i, mode in enumerate(MODES):
            draw_panel(target, self.tab(i), 255)
            if i == self.at:
                pygame.draw.rect(target, GOLD, self.tab(i), 2, border_radius=10)
            draw_text(target, mode.title, self.tab(i).center, 21, GOLD if i == self.at else MUTED, "center", True)
        draw_best(target, self.app.scores, top=178, mode=MODES[self.at].key)


class PauseScene(Scene):
    is_overlay = True

    def __init__(self, app: "Application") -> None:
        super().__init__(app)
        self.menu = Menu([("on", "Ride on"), ("help", "How to play"), ("title", "Title screen")], (640, 320))

    def handle(self, event: pygame.event.Event) -> None:
        chosen = self.menu.handle(event, self.app.audio)
        if chosen == "on" or event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.scenes.pop()
        elif chosen == "help":
            self.app.scenes.push(HelpScene(self.app))
        elif chosen == "title":
            self.app.scenes.reset(TitleScene(self.app))

    def draw(self, target: Surface) -> None:
        shade = Surface(target.get_size(), pygame.SRCALPHA)
        shade.fill((20, 12, 8, 130))
        target.blit(shade, (0, 0))
        if self.app.scenes.current is self:
            draw_poster(target, "Pause", (640, 210), 72, GOLD)
            self.menu.draw(target)


class ResultScene(Scene):
    """The evening after: what was hit, and what they will call you."""

    def __init__(self, app: "Application", game: Shootout, is_won: bool) -> None:
        super().__init__(app)
        self.game, self.is_won = game, is_won
        self.world, self._time = World(app.stage, EVENING), 0.0
        self._props = game.props if game.place.key == "town" else furnish()
        self._ride = Ride((Key(0, (2.4, 1.15, -25.5), (-1.2, 1.55, -34), 44), Key(14, (1.5, 1.35, -26.2), (-1.2, 1.55, -34), 40)))
        self.hero = Person(Role("sheriff", (1.0, 0, -29.6), how="stand"))
        self.hero.way, self.hero.pose = Vector3(0.45, 0, 1).normalize(), p.pose(p.STAND, lh=(0.05, 1.0, -0.30), le=(-0.6, 0, -1), yaw=-10)
        skill = SKILLS.index(game.skill)
        self.entry = app.scores.submit(game.points, round(100 * game.tally.accuracy), skill, "end" if is_won else game.chapter.key, game.mode.key, self._got())
        self._skill = skill
        self.pay = game.take_pay()
        app.scores.earn(self.pay)
        app.audio.tune("ride")
        app.audio.around("")

    def _got(self) -> int:
        """Stages that were finished."""
        game = self.game
        before = game.mode.chapters[:game.mode.chapters.index(game.chapter.key)] if game.chapter.key in game.mode.chapters else ()
        return sum(len(c.scenes) if game.mode.clock else c.stages for c in CHAPTERS if c.key in before) + (len(game.scenes) if game.phase is Phase.DONE else max(0, game.scene_at))

    def handle(self, event: pygame.event.Event) -> None:
        if self._time > 0.8 and (event.type == pygame.KEYDOWN and event.key in (*ENTER, pygame.K_ESCAPE, pygame.K_SPACE) or event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
            if self.entry:
                self.app.scenes.push(NameScene(self.app, self.entry, self._skill))
            else:
                self.app.scenes.reset(TitleScene(self.app, self._skill))

    def update(self, dt: float) -> None:
        self._time += dt
        self.world.look(self._ride.view(min(self._time, self._ride.seconds)))
        self.world.update(dt)

    def draw(self, target: Surface) -> None:
        self.world.draw([self.hero] if self.is_won else [], self._props, None, False)
        if self.app.scenes.current is not self:
            return
        draw_iris(target, 1 - self._time / 0.9)
        tally, rect = self.game.tally, Rect(60, 60, 560, 580)
        draw_panel(target, rect, 228)
        draw_poster(target, self.game.chapter.won if self.is_won else self.game.chapter.lost, (rect.centerx, 112), 42, GOLD if self.is_won else INK)
        accuracy = [("Accuracy", f"{round(100 * tally.accuracy)} %")] if tally.shots else []
        rows = [*accuracy, ("Bullseyes", str(tally.heads)), ("Guns shot out of hands", str(tally.hands)), ("Hats", str(tally.hats)), ("Things", str(tally.things)), ("Friends hit", str(tally.friends))] if tally.shots else []
        if tally.shots and self.game.mode.key != "arcade":
            rows.append(("Perfect stages", str(tally.perfect)))
        if tally.bounties and self.game.mode.key != "survival":
            rows.append(("Taken alive", f"{tally.caught} of {tally.bounties}"))
        if tally.fastest:
            rows.append(("Fastest duel", f"{tally.fastest:.2f} s"))
        for i, (what, value) in enumerate(rows):
            if self._time > 0.7 + i * 0.16:
                y = 152 + i * (37 if len(rows) < 9 else 33)
                draw_text(target, what, (100, y), 26, MUTED)
                draw_text(target, value, (580, y), 28, INK, "topright", True)
        if self._time > 2.0:
            draw_poster(target, number(self.game.points), (rect.centerx, 486), 66, GOLD)
            draw_text(target, "They call you", (rect.centerx, 540), 24, MUTED, "center")
            draw_poster(target, rank_of(self.game.points / tally.par), (rect.centerx, 588), 50, INK)
        draw_text(target, f"In your purse: ${number(self.app.scores.locker.money)}", (rect.centerx, 628), 20, GAIN, "center", True)
        draw_hint(target, self.app.pads.hint("Click or Enter: go on", "{A}: go on"))


class NameScene(Scene):
    """Three letters, as it should be."""
    LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    cues = {**MENU_CUES, pygame.K_ESCAPE: Cue.CONFIRM}
    is_overlay = takes_text = True
    freezes_below = False

    def __init__(self, app: "Application", entry: Entry, skill: int) -> None:
        super().__init__(app)
        self._entry, self._skill, self._letters, self._at, self.is_signed = entry, skill, list((app.scores.name + "AAA")[:3]), 0, False

    @property
    def name(self) -> str:
        return "".join(self._letters)

    def _box(self, i: int) -> Rect:
        return Rect(538 + i * 72, 610, 60, 66)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            hit = next((i for i in range(3) if self._box(i).collidepoint(event.pos)), None)
            if self.is_signed:
                self._leave()
            elif hit is not None:
                self._at = hit
                self._turn(1 if event.button == 1 else -1)
            elif Rect(780, 614, 120, 58).collidepoint(event.pos):
                self._sign()
            return
        if event.type != pygame.KEYDOWN:
            return
        if self.is_signed:
            if event.key in (*ENTER, pygame.K_ESCAPE, pygame.K_SPACE):
                self._leave()
            return
        typed = (getattr(event, "unicode", "") or "").upper()
        if event.key in (pygame.K_UP, pygame.K_DOWN):
            self._turn(1 if event.key == pygame.K_UP else -1)
        elif event.key in (pygame.K_LEFT, pygame.K_BACKSPACE):
            self._at = max(0, self._at - 1)
        elif event.key == pygame.K_RIGHT:
            self._at = min(2, self._at + 1)
        elif event.key in ENTER and self._at < 2:
            self._at += 1
        elif event.key in (*ENTER, pygame.K_ESCAPE):
            self._sign()
        elif len(typed) == 1 and typed in self.LETTERS:
            self._letters[self._at] = typed
            self._at = min(2, self._at + 1)

    def _turn(self, by: int) -> None:
        self._letters[self._at] = self.LETTERS[(self.LETTERS.find(self._letters[self._at]) + by) % len(self.LETTERS)]

    def _sign(self) -> None:
        self.app.scores.sign(self._entry, self.name)
        self.is_signed = True

    def _leave(self) -> None:
        self.app.scenes.reset(TitleScene(self.app, self._skill))

    def draw(self, target: Surface) -> None:
        draw_panel(target, Rect(190, 24, 900, 560), 232)
        draw_poster(target, f"Best list: {title_of(self._entry.mode)}", (640, 70), 46, GOLD)
        draw_best(target, self.app.scores, self._entry, self.name, 116, self._entry.mode)
        if self.is_signed:
            draw_poster(target, f"The west remembers {self.name}", (640, 640), 38, GOLD)
            return
        draw_panel(target, Rect(190, 596, 900, 96), 232)
        draw_text(target, "Your three letters", (222, 630), 26, INK)
        for i, letter in enumerate(self._letters):
            box = self._box(i)
            pygame.draw.rect(target, GOLD if i == self._at else MUTED, box, 3, border_radius=8)
            draw_poster(target, letter, box.center, 44, GOLD if i == self._at else INK)
        ok = Rect(780, 614, 120, 58)
        draw_panel(target, ok, 255)
        pygame.draw.rect(target, GOLD, ok, 3, border_radius=10)
        draw_poster(target, "OK", ok.center, 34, GOLD)
