"""Fight them all: one after the other, with quarrels, continues and three letters at the end."""
from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface, Vector3

from .. import story
from ..announcer import NUMBERS
from ..audio import Cue
from ..fight import SKILLS, STYLES, CallEvent, Computer, Phase, Style
from ..fight import poses as p
from ..ladder import Ladder, Tally
from ..places import Place
from ..scores import Entry, ScoreBook
from ..story import Line
from ..ui import INK, MUTED, draw_panel, draw_text, wrapped
from ..view.comic import Actor, ComicPage, Diorama, lettering, looking
from ..view.hud import GOLD, draw_hint
from .base import MENU_CUES, Scene
from .fight import FightScene

if TYPE_CHECKING:
    from ..app import Application

ENTER = pygame.K_RETURN, pygame.K_KP_ENTER
QUIET = {pygame.K_RETURN: Cue.CONFIRM, pygame.K_KP_ENTER: Cue.CONFIRM, pygame.K_ESCAPE: Cue.BACK}
COUNT = 9
CONTINUE, GAME_OVER, PERFECT = "Continue?", "Game over!", "Perfect!"
COUNTING = tuple(reversed(("Zero", *NUMBERS, "Six", "Seven", "Eight", "Nine")))


def number(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def draw_star(target: Surface, centre: tuple[float, float], size: float) -> None:
    points = [(centre[0] + math.sin(i * math.pi / 5) * size * (1 if i % 2 == 0 else 0.45), centre[1] - math.cos(i * math.pi / 5) * size * (1 if i % 2 == 0 else 0.45)) for i in range(10)]
    pygame.draw.polygon(target, (30, 22, 10), [(x + 1, y + 2) for x, y in points])
    pygame.draw.polygon(target, GOLD, points)


def draw_best(target: Surface, rect: Rect, book: ScoreBook, mark: Entry | None = None, name: str | None = None) -> None:
    """The list of the best. name: what is being entered for the marked one."""
    draw_panel(target, rect, 228)
    draw_text(target, "Fight them all", (rect.centerx, rect.y + 34), 32, GOLD, "center", True, True)
    names = {style.key: style.name for style in STYLES}
    x = rect.x + 28
    for dx, text, anchor in ((0, "", "topleft"), (52, "Name", "topleft"), (244, "Points", "topright"), (276, "Fighter", "topleft"), (404, "Beaten", "topleft"), (484, "Level", "topleft")):
        draw_text(target, text, (x + dx, rect.y + 64), 16, MUTED, anchor)
    if not book.entries:
        draw_text(target, "Nobody yet. The first place is free.", (rect.centerx, rect.centery), 22, INK, "center")
    for i, entry in enumerate(book.entries):
        y = rect.y + 90 + i * 37
        if entry is mark:
            pygame.draw.rect(target, (98, 70, 28), (rect.x + 14, y - 4, rect.w - 28, 34), border_radius=7)
        color = GOLD if entry is mark else INK
        draw_text(target, f"{i + 1}.", (x + 34, y), 22, MUTED, "topright")
        draw_text(target, name if entry is mark and name else entry.name, (x + 52, y), 23, color, bold=True)
        draw_text(target, number(entry.points), (x + 244, y), 22, color, "topright", True)
        draw_text(target, names.get(entry.fighter, entry.fighter), (x + 276, y + 1), 20, INK)
        if entry.beaten >= len(STYLES) - 1:
            draw_star(target, (x + 422, y + 13), 11)
        else:
            draw_text(target, str(entry.beaten), (x + 422, y + 1), 20, INK, "midtop")
        draw_text(target, SKILLS[min(entry.skill, len(SKILLS) - 1)].name, (x + 484, y + 1), 20, MUTED)


class LadderScene(Scene):
    """The way so far. All other scenes of this mode lie on top of this one and tell it when they are done."""

    cues = QUIET

    def __init__(self, app: "Application", style: Style, skill: int, seed: int | None = None) -> None:
        super().__init__(app)
        self.ladder = Ladder(style, skill, seed)
        self._child: Scene | None = None
        self._quits = False
        self._age = 0.0
        self._script = self._story()
        app.audio.announcer.prepare(PERFECT, CONTINUE, GAME_OVER, *COUNTING)
        self.go_on()

    # --- the course of events ---

    def _story(self) -> Iterator[Scene | None]:
        """Each scene is shown until it calls go_on(). None is the ladder itself."""
        app, ladder = self.app, self.ladder
        while not ladder.is_done and not self._quits:
            foe, place = ladder.foe, ladder.foe.home
            self._show_foe()
            yield None
            if self._quits:
                break
            yield QuarrelScene(app, self.go_on, ladder.style, foe, place, f"{place.name}, shortly before the fight", story.before(foe.key, ladder.style.key))
            while True:
                fight = LadderFight(app, self.go_on, ladder)
                yield fight
                if fight.is_given_up:
                    self._quits = True
                    break
                is_won = fight.match.winner is fight.match.fighters[0]
                yield QuarrelScene(app, self.go_on, ladder.style, foe, place, "Shortly afterwards", story.after(foe.key, ladder.style.key, is_won, ladder.stage))
                if is_won:
                    ladder.won()
                    break
                ask = ContinueScene(app, self.go_on, ladder.style, place, ladder)
                yield ask
                if not ask.is_yes:
                    self._quits = True
                    break
                ladder.go_on()
        if ladder.is_done:
            app.scores.crown(ladder.style.key, ladder.skill)
            yield FinaleScene(app, self.go_on, ladder)
        entry = app.scores.submit(ladder.points, ladder.style.key, ladder.stage, ladder.skill)
        if entry:
            yield NameScene(app, self.go_on, entry)
        elif ladder.points:
            yield BestScene(app, self.go_on)

    def go_on(self) -> None:
        if self._child:
            self.app.scenes.pop()
            self._child = None
        self._age = 0.0
        try:
            self._child = next(self._script)
        except StopIteration:
            from .menus import TitleScene
            while not isinstance(self.app.scenes.current, TitleScene):
                self.app.scenes.pop()
            return
        if self._child:
            self.app.scenes.push(self._child)

    # --- the ladder itself ---

    def _show_foe(self) -> None:
        foe = self.ladder.foe
        self._diorama = Diorama(self.app.stage, foe.home, [Actor(foe, Vector3(0, 0, 0), Vector3(-0.35, 0, 1), foe.stance)])

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN or self._age < 0.3:
            return
        if event.key in ENTER:
            self.go_on()
        elif event.key == pygame.K_ESCAPE:
            self._quits = True
            if not self.ladder.points:
                self._script.close()
                self.app.scenes.pop()
            else:
                self.go_on()

    def update(self, dt: float) -> None:
        self._age += dt
        self._diorama.time += dt

    def draw(self, target: Surface) -> None:
        ladder, foe = self.ladder, self.ladder.foe
        turn, at = 0.16 * math.sin(self._age * 0.4) - 0.08, Vector3(-0.35, 0.98, 0)
        self._diorama.draw((looking(at + Vector3(math.sin(turn), 0.10, math.cos(turn)) * 4.3, at, 34), None))
        draw_text(target, "Fight them all", (56, 34), 50, GOLD, bold=True, italic=True, shadow=True)
        for i, style in enumerate(ladder.foes):       # the last one is at the top
            rect = Rect(56, 118 + (len(ladder.foes) - 1 - i) * 92, 400, 80)
            is_now, is_beaten = i == ladder.stage, i < ladder.stage
            draw_panel(target, rect, 235 if is_now else 165)
            color = tuple(c if not is_beaten else c // 2 for c in style.colors[0])
            pygame.draw.rect(target, color, (rect.x, rect.y, 10, rect.h), border_top_left_radius=10, border_bottom_left_radius=10)
            if is_now:
                pygame.draw.rect(target, GOLD, rect, 3, border_radius=10)
            draw_text(target, str(i + 1), (rect.x + 38, rect.centery), 34, GOLD if is_now else MUTED, "center", True, True)
            draw_text(target, style.name, (rect.x + 70, rect.y + 10), 30, MUTED if is_beaten else INK, bold=True, italic=True)
            draw_text(target, f"{style.art}, {style.home.name}", (rect.x + 70, rect.y + 48), 17, MUTED)
            if is_beaten:
                draw_star(target, (rect.right - 36, rect.centery), 17)
        rect = Rect(56, 586, 400, 64)
        draw_panel(target, rect, 215)
        draw_text(target, number(ladder.points), (rect.x + 20, rect.centery), 34, GOLD, "midleft", True)
        draw_text(target, f"{ladder.style.name}, {SKILLS[ladder.skill].name.lower()}", (rect.right - 20, rect.centery - 11), 18, INK, "midright")
        draw_text(target, f"Continues: {ladder.continues}", (rect.right - 20, rect.centery + 13), 16, MUTED, "midright")
        rect = Rect(744, 520, 480, 130)
        draw_panel(target, rect, 225)
        draw_text(target, f"Fight {ladder.stage + 1} of {len(ladder.foes)}: {foe.name}", (rect.x + 22, rect.y + 14), 28, INK, bold=True, italic=True)
        for i, line in enumerate(wrapped(foe.story, 18, 436)[:2]):
            draw_text(target, line, (rect.x + 22, rect.y + 54 + i * 22), 18, MUTED)
        draw_text(target, foe.advice, (rect.x + 22, rect.y + 101), 17, GOLD)
        draw_hint(target, self.app.pads.hint("Enter: go     Esc: end here", "{A}: go     {B}: end here"))


class _Part(Scene):
    """A scene on top of the ladder."""

    cues = QUIET

    def __init__(self, app: "Application", on_done: Callable[[], None]) -> None:
        super().__init__(app)
        self._on_done, self._age, self._is_done = on_done, 0.0, False

    def done(self) -> None:
        if not self._is_done:
            self._is_done = True
            self._on_done()


class QuarrelScene(_Part):
    """The other one speaks first, then the player answers."""

    WAIT = 0.45       # nobody should skip a line with the last button of the fight

    def __init__(self, app: "Application", on_done: Callable[[], None], me: Style, foe: Style, place: Place, caption: str, lines: tuple[Line, Line]) -> None:
        super().__init__(app, on_done)
        self._page, self._lines, self._said = ComicPage(app.stage, place, me, foe, caption), lines, 0
        self._since = 0.0

    def _next(self) -> None:
        if self._said < 2:
            self._page.say(1 - self._said, self._lines[self._said])
            self._said += 1
            self._since = 0.0
        else:
            self.done()

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN or self._since < self.WAIT:
            return
        if event.key in ENTER:
            self._next()
        elif event.key == pygame.K_ESCAPE:
            self.done()

    def update(self, dt: float) -> None:
        self._since += dt
        self._page.update(dt)
        if not self._said and self._since > 0.5:
            self._next()

    def draw(self, target: Surface) -> None:
        self._page.draw(target)
        draw_hint(target, self.app.pads.hint("Enter: go on     Esc: skip", "{A}: go on     {B}: skip"))


class LadderFight(FightScene):
    def __init__(self, app: "Application", on_done: Callable[[], None], ladder: Ladder) -> None:
        self.ladder, self._on_done, self.is_given_up = ladder, on_done, False
        self._tally: Tally | None = None
        super().__init__(app, self.LADDER, ladder.skill, (ladder.style, ladder.foe), ladder.foe.home)

    def _opponent(self) -> Computer:
        return Computer(self.ladder.computer)

    def _watch(self) -> None:
        """Counts right after a round has been won."""
        match = self.match
        if match.phase is Phase.READY:
            self._tally = None
        for event in match.events:
            if isinstance(event, CallEvent) and event.key in ("win", "match") and match.winner is match.fighters[0]:
                self._tally = self.ladder.round_won(match)

    def _after_calls(self) -> None:
        if self._tally and self._tally.is_perfect and not self._is_praised:
            self.app.audio.announcer.say(PERFECT)
        self._is_praised = bool(self._tally and self._tally.is_perfect)

    _is_praised = False

    def give_up(self) -> None:
        self.is_given_up = True
        self.app.audio.announcer.hush()
        self._on_done()

    def _finish(self) -> None:
        self._on_done()

    def update(self, dt: float) -> None:
        super().update(dt)
        self._after_calls()

    def draw(self, target: Surface) -> None:
        super().draw(target)
        draw_text(target, number(self.ladder.points), (98, 100), 22, GOLD, bold=True, shadow=True)
        draw_text(target, f"Fight {self.ladder.stage + 1} of {len(self.ladder.foes)}", (target.get_width() - 98, 100), 18, MUTED, "topright", shadow=True)
        if self._tally and self.match.phase in (Phase.CHEER, Phase.OVER):
            rect = Rect(56, 250, 300, 62 + 32 * len(self._tally.rows))
            draw_panel(target, rect, 215)
            for i, (text, points) in enumerate((*self._tally.rows, ("Together", self._tally.points))):
                y = rect.y + 14 + i * 32 + (6 if i == len(self._tally.rows) else 0)
                is_last = i == len(self._tally.rows)
                if is_last:
                    pygame.draw.line(target, (92, 80, 48), (rect.x + 18, y - 3), (rect.right - 18, y - 3))
                draw_text(target, text, (rect.x + 20, y), 21, GOLD if text == "Perfect" or is_last else INK, bold=is_last)
                draw_text(target, number(points), (rect.right - 20, y), 21, GOLD if text == "Perfect" or is_last else INK, "topright", True)


class ContinueScene(_Part):
    """Nine seconds to think about it."""

    def __init__(self, app: "Application", on_done: Callable[[], None], style: Style, place: Place, ladder: Ladder) -> None:
        super().__init__(app, on_done)
        self.is_yes, self._ladder, self._left, self._over = False, ladder, float(COUNT) + 0.99, 0.0
        self._diorama = Diorama(app.stage, place, [Actor(style, Vector3(0, 0, 0), Vector3(0.6, 0, 1), p.KNEEL)])
        self._said = COUNT + 1
        app.audio.announcer.hush()
        app.audio.announcer.say(CONTINUE)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN or self._age < 0.5 or self._over:
            return
        if event.key in ENTER:
            self.is_yes = True
            self.app.audio.announcer.hush()
            self.done()
        elif event.key == pygame.K_ESCAPE:
            self._end()

    def _end(self) -> None:
        self._over = 0.01
        self.app.audio.announcer.hush()
        self.app.audio.announcer.say(GAME_OVER)

    def update(self, dt: float) -> None:
        self._age += dt
        self._diorama.time += dt
        if self._over:
            self._over += dt
            if self._over > 2.6:
                self.done()
            return
        self._left -= dt
        now = int(self._left)
        if self._left <= 0:
            self._end()
        elif now < self._said:
            self._said = now
            if self._age > 0.9:
                self.app.audio.announcer.say(COUNTING[COUNT - now])

    def draw(self, target: Surface) -> None:
        turn, at = 0.4 + self._age * 0.05, Vector3(0, 0.75, 0)
        self._diorama.draw((looking(at + Vector3(math.sin(turn), 0.45, math.cos(turn)) * 4.2, at, 36), None))
        shade = Surface(target.get_size(), pygame.SRCALPHA)
        shade.fill((14, 8, 30, 150))
        target.blit(shade, (0, 0))
        middle = target.get_width() // 2
        if self._over:
            draw_text(target, "Game over", (middle, 200), 120, GOLD, "center", True, True, True)
            return
        draw_text(target, "Continue?", (middle, 110), 84, GOLD, "center", True, True, True)
        beat = 1 - self._left % 1
        draw_text(target, str(int(self._left)), (middle, 560), 190 + round(40 * max(0.0, 0.25 - beat) * 4), INK, "center", True, True, True)
        if self._ladder.points:
            draw_text(target, f"It costs half of your points: {number(self._ladder.points)} become {number(self._ladder.points // 20 * 10)}", (middle, 182), 22, INK, "center", shadow=True)
        draw_hint(target, self.app.pads.hint("Enter: fight again     Esc: give up", "{A}: fight again     {B}: give up"))


class FinaleScene(_Part):
    """All of them are beaten."""

    def __init__(self, app: "Application", on_done: Callable[[], None], ladder: Ladder) -> None:
        super().__init__(app, on_done)
        self._ladder, me = ladder, ladder.style
        losers = [Actor(style, Vector3((-2.75, -1.85, -0.95, 1.05, 2.0)[i], 0, -1.3 - 0.2 * abs(i - 2)), Vector3((2 - i) * 0.12, 0, 1), p.SORRY if i % 2 else p.FOLDED) for i, style in enumerate(ladder.foes)]
        self._hero = Actor(me, Vector3(0, 0, 0.6), Vector3(0.1, 0, 1), p.READY)
        self._diorama = Diorama(app.stage, me.home, [self._hero, *losers])
        app.audio.announcer.prepare(f"{me.name} wins!")
        app.audio.announcer.say(f"{me.name} wins!")

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (*ENTER, pygame.K_ESCAPE) and self._age > 1.0:
            self.done()

    def update(self, dt: float) -> None:
        self._age += dt
        self._diorama.time += dt
        self._hero.update(dt, p.CHEER if self._age > 0.4 else p.READY)

    def draw(self, target: Surface) -> None:
        ladder, middle = self._ladder, target.get_width() // 2
        turn, at = 0.10 * math.sin(self._age * 0.4), Vector3(0, 0.80, 0)
        self._diorama.draw((looking(at + Vector3(math.sin(turn), 0.10, math.cos(turn)) * 6.6, at, 34), None))
        draw_text(target, f"{ladder.style.name} has beaten them all!", (middle, 56), 58, GOLD, "center", True, True, True)
        facts = f"{number(ladder.points)} points     {ladder.perfects} perfect {'round' if ladder.perfects == 1 else 'rounds'}     {ladder.continues} {'continue' if ladder.continues == 1 else 'continues'}"
        draw_text(target, facts, (middle, 104), 23, INK, "center", True, shadow=True)
        if self._age > 1.2:
            rect = Rect(0, 0, 860, 92)
            rect.midbottom = middle, 660
            pygame.draw.rect(target, (24, 22, 32), rect.move(5, 5))
            pygame.draw.rect(target, (252, 246, 226), rect)
            pygame.draw.rect(target, (24, 22, 32), rect, 3)
            for i, line in enumerate(story.LETTER):
                word = lettering(19).render(line, True, (24, 22, 32))
                target.blit(word, word.get_rect(center=(middle, rect.y + 30 + i * 32)))
        draw_hint(target, self.app.pads.hint("Enter: go on", "{A}: go on"))


class BestScene(Scene):
    """The list of the best, from the title or at the end."""

    cues = QUIET

    def __init__(self, app: "Application", on_done: Callable[[], None] | None = None) -> None:
        super().__init__(app)
        self._on_done, self._time = on_done or app.scenes.pop, 0.0
        first = app.scores.entries[0].fighter if app.scores.entries else STYLES[0].key
        style = next((s for s in STYLES if s.key == first), STYLES[0])
        self._diorama = Diorama(app.stage, style.home, [Actor(style, Vector3(0, 0, 0), Vector3(-0.3, 0, 1), p.CHEER)])

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (*ENTER, pygame.K_ESCAPE):
            self._on_done()

    def update(self, dt: float) -> None:
        self._time += dt
        self._diorama.time += dt

    def draw(self, target: Surface) -> None:
        at = Vector3(-1.05, 1.02, 0)
        self._diorama.draw((looking(at + Vector3(0, 0.1, 4.3), at, 36), None))
        self._draw_list(target)

    def _draw_list(self, target: Surface) -> None:
        draw_best(target, Rect(56, 96, 640, 480), self.app.scores)
        draw_hint(target, self.app.pads.hint("Esc: back", "{B}: back"))


class NameScene(BestScene):
    """Three letters, as it should be."""

    LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    cues = {**MENU_CUES, pygame.K_ESCAPE: Cue.CONFIRM}
    takes_text = True

    def __init__(self, app: "Application", on_done: Callable[[], None], entry: Entry) -> None:
        super().__init__(app, on_done)
        self._entry, self._letters, self._at, self.is_signed = entry, list((app.scores.name + "AAA")[:3]), 0, False

    @property
    def name(self) -> str:
        return "".join(self._letters)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if self.is_signed:
            super().handle(event)
            return
        typed = (getattr(event, "unicode", "") or "").upper()
        if event.key in (pygame.K_UP, pygame.K_DOWN):
            now = self.LETTERS.find(self._letters[self._at])
            self._letters[self._at] = self.LETTERS[(now + (1 if event.key == pygame.K_UP else -1)) % len(self.LETTERS)]
        elif event.key in (pygame.K_LEFT, pygame.K_BACKSPACE):
            self._at = max(0, self._at - 1)
        elif event.key == pygame.K_RIGHT:
            self._at = min(2, self._at + 1)
        elif event.key in ENTER and self._at < 2:
            self._at += 1
        elif event.key in (*ENTER, pygame.K_ESCAPE):
            self.app.scores.sign(self._entry, self.name)
            self.is_signed = True
        elif len(typed) == 1 and typed in self.LETTERS:
            self._letters[self._at] = typed
            self._at = min(2, self._at + 1)

    def _draw_list(self, target: Surface) -> None:
        draw_best(target, Rect(56, 30, 640, 480), self.app.scores, self._entry, self.name)
        rect = Rect(56, 522, 640, 130)
        draw_panel(target, rect, 228)
        if self.is_signed:
            draw_text(target, f"Well fought, {self.name}!", rect.center, 40, GOLD, "center", True, True)
            draw_hint(target, self.app.pads.hint("Enter: title screen", "{A}: title screen"))
            return
        draw_text(target, "Your name", (rect.x + 34, rect.centery), 28, INK, "midleft", True)
        for i, letter in enumerate(self._letters):
            box = Rect(rect.x + 290 + i * 100, rect.y + 23, 80, 84)
            pygame.draw.rect(target, (46, 42, 40) if i == self._at else (32, 36, 44), box, border_radius=9)
            draw_text(target, letter, box.center, 58, GOLD if i == self._at else INK, "center", True)
            if i == self._at:
                pygame.draw.rect(target, GOLD, box, 3, border_radius=9)
                for sign in (-1, 1):
                    y = box.centery + sign * 51
                    pygame.draw.polygon(target, GOLD, ((box.centerx, y + sign * 6), (box.centerx - 8, y - sign * 3), (box.centerx + 8, y - sign * 3)))
        draw_hint(target, self.app.pads.hint("Type, or use the arrow keys     Enter: next letter", "D-pad: choose     {A}: next letter"))
