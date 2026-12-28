"""What follows a journey: the end that came too early, the three letters of the driver, and the results."""
from __future__ import annotations

import math

import pygame
from pygame import Rect, Surface

from ..audio import Cue
from ..config import TO_KMH
from ..drive import Phase, Run, Survival, TimeAttack
from ..gamepad import A, B, BACK, DOWN, LEFT, RIGHT, START, UP
from ..scores import Entry
from ..ui import INK, MUTED, draw_panel, draw_text, fitting_size
from ..view.canvas import Canvas
from ..view.gameovers import out_of_time, towed_away
from ..view.hud import HOT, SEA, SUN
from ..view.table import draw_table
from .base import Scene


class GameOverScene(Scene):
    """The letters fall in front of a moving picture."""

    pad_keys = {A: pygame.K_RETURN, START: pygame.K_RETURN, B: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}
    cues: dict = {}
    LENGTH, FADE = 9.0, 0.6
    FALL, NEXT = 0.42, 0.11      # seconds for each letter, and between two of them
    PICTURES = 1 / 30

    def __init__(self, app, run: Run, then) -> None:
        """Afterwards, the scene that then() makes takes over."""
        super().__init__(app)
        self._run, self._then, self._time = run, then, 0.0
        wide = app.stage.canvas.get_width()
        self._paint = towed_away if run.phase is Phase.WRECKED else out_of_time
        self._canvas, self._painted_at = Canvas(), -1.0
        self._tall = round(wide * Canvas.SIZE[1] / Canvas.SIZE[0])
        self._picture = Surface((wide, self._tall), 0, self._canvas.art)
        self._shade = Surface((wide, 330), pygame.SRCALPHA)    # so that the letters can be read
        for y in range(330):
            self._shade.fill((14, 14, 36, int(170 * (1 - y / 330) ** 0.8)), (0, y, wide, 1))
        self._veil = Surface(app.stage.canvas.get_size())
        app.audio.play(Cue.GAME_OVER)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE) and self._time > 0.5:
            self._close()

    def _close(self) -> None:
        self.app.scenes.pop()
        self.app.scenes.push(self._then())

    def update(self, dt: float) -> None:
        self._time += dt
        if self._time > self.LENGTH:
            self._close()

    @property
    def _reason(self) -> str:
        road, run = self._run.car.spot.road, self._run
        left = ((road.goal or road.length) - run.car.spot.distance) / 10
        far = f"{left / 1000:.1f} km" if left >= 950 else f"{max(10, left // 10 * 10):.0f} m"
        cause = "That was the last life" if run.phase is Phase.WRECKED else "The time ran out"
        return f"{cause} in {road.stage.name}, {far} before the {'finish' if road.goal else 'next fork'}."

    def draw(self, target: Surface) -> None:
        if self._painted_at < 0 or self._time - self._painted_at >= self.PICTURES:
            self._painted_at = self._canvas.time = self._time
            self._canvas.paint = self._run.car.model.paint
            self._paint(self._canvas)
            pygame.transform.smoothscale(self._canvas.art, self._picture.get_size(), self._picture)
        wide, high = target.get_size()
        target.blit(self._picture, (0, (high - self._tall) * 0.62))
        target.blit(self._shade, (0, 0))
        for i, letter in enumerate("GAME OVER"):
            t = (self._time - 0.4 - i * self.NEXT) / self.FALL
            if t > 0 and letter != " ":
                hop = 26 * abs(math.sin((t - 1) * math.pi)) * math.exp(-(t - 1) * 2.4) if t > 1 else 0
                draw_text(target, letter, (wide // 2 + (i - 4) * 104, 108 - (1 - min(1.0, t)) ** 2 * 260 - hop), 150, HOT, "center", True, True, True)
        if self._time > 2.0:
            draw_text(target, self._reason, (wide // 2, 212), fitting_size(self._reason, 32, 1140, True), INK, "center", True, shadow=True)
        if self._time > 2.6 and self._run.mode.has_points:
            draw_text(target, f"Score  {self._run.mode.text(int(self._run.score))}", (wide // 2, 262), 46, SUN, "center", True, True, True)
        draw_text(target, self.app.pads.hint("Enter: next", "{A}: next"), (wide - 24, high - 14), 20, INK, "bottomright", shadow=True)
        dark = max(1 - self._time / self.FADE, (self._time - self.LENGTH) / self.FADE + 1, 0.0)
        if dark > 0:
            self._veil.set_alpha(int(255 * min(1.0, dark)))
            target.blit(self._veil, (0, 0))


class NameScene(Scene):
    """Three letters for the table, as in the arcades."""

    is_overlay = True
    freezes_below = False
    takes_letters = True         # so M does not turn the sound off
    LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.!-"
    pad_keys = {UP: pygame.K_UP, DOWN: pygame.K_DOWN, LEFT: pygame.K_LEFT, RIGHT: pygame.K_RIGHT, A: pygame.K_RETURN, START: pygame.K_RETURN, B: pygame.K_BACKSPACE, BACK: pygame.K_ESCAPE}

    def __init__(self, app, run: Run, entry: Entry, then) -> None:
        super().__init__(app)
        self._run, self._entry, self._then = run, entry, then
        self._name, self._place, self._time = list(app.scores.name), 0, 0.0

    @property
    def name(self) -> str:
        return "".join(self._name)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        letter = event.unicode.upper()
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self._place == 2:
                self._close()
            self._place = min(2, self._place + 1)
        elif event.key == pygame.K_ESCAPE:
            self._close()
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            step = 1 if event.key == pygame.K_UP else -1
            at = self.LETTERS.find(self._name[self._place])
            self._name[self._place] = self.LETTERS[(at + step) % len(self.LETTERS)]
        elif event.key in (pygame.K_LEFT, pygame.K_BACKSPACE):
            self._place = max(0, self._place - 1)
        elif event.key in (pygame.K_RIGHT, pygame.K_SPACE):
            self._place = min(2, self._place + 1)
        elif len(letter) == 1 and letter in self.LETTERS:
            self._name[self._place] = letter
            self._place = min(2, self._place + 1)
            self.app.audio.play(Cue.MOVE)

    def _close(self) -> None:
        self.app.scores.sign(self._entry, self.name)
        self.app.scenes.pop()
        self.app.scenes.push(self._then())

    def update(self, dt: float) -> None:
        self._time += dt

    def draw(self, target: Surface) -> None:
        mode, book, box = self._run.mode, self.app.scores, Rect(0, 0, 700, 470)
        box.center = target.get_rect().center
        draw_panel(target, box, 236)
        table = book.table(mode.name)
        rank = f"Number {table.index(self._entry) + 1} of the best drivers!" if self._entry in table else f"The best so far in {self._entry.ending}!"
        draw_text(target, rank, (box.centerx, box.y + 52), fitting_size(rank, 42, 640, True), SUN, "center", True, True)
        draw_text(target, f"{mode.name}   {mode.text(self._entry.value)}", (box.centerx, box.y + 104), 32, INK, "center", True, True)
        draw_text(target, "Your three letters", (box.centerx, box.y + 146), 22, MUTED, "center")
        for i, letter in enumerate(self._name):
            x, y, is_here = box.centerx + (i - 1) * 146, box.y + 270, i == self._place
            tile = Rect(0, 0, 124, 140)
            tile.center = x, y
            pygame.draw.rect(target, (48, 56, 74) if is_here else (34, 40, 52), tile, border_radius=12)
            draw_text(target, letter, (x, y), 116, SUN if is_here else INK, "center", True)
            if is_here:
                pygame.draw.rect(target, SUN, tile, 4, border_radius=12)
                hop = 4 * abs(math.sin(self._time * 5))
                for side in (-1, 1):
                    top = y + side * (84 + hop)
                    pygame.draw.polygon(target, SUN, ((x - 16, top), (x + 16, top), (x, top + side * 14)))
        hint = self.app.pads.hint("Type, or use the arrows.  Enter: next letter", "Up / down: letter     {A}: next     {B}: back")
        draw_text(target, hint, (box.centerx, box.bottom - 48), 22, MUTED, "center")


class ResultsScene(Scene):
    """The numbers of the day on the left, the table on the right."""

    is_overlay = True
    freezes_below = False
    pad_keys = {A: pygame.K_RETURN, START: pygame.K_RETURN, B: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}

    def __init__(self, app, run: Run, entry: Entry | None, again, title) -> None:
        """The last two make the scenes for another drive and for the way back."""
        super().__init__(app)
        self._run, self._entry, self._again, self._title, self._time = run, entry, again, title, 0.0

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
            self.app.scenes.pop()
            self.app.scenes.reset(self._again() if event.key == pygame.K_RETURN else self._title())

    def update(self, dt: float) -> None:
        self._time += dt

    def _rows(self) -> list[tuple[str, str]]:
        run, mode = self._run, self._run.mode
        arrived = run.phase is Phase.ARRIVED
        minutes, seconds = divmod(run.time_driven, 60)
        road = run.car.spot.road
        average = (road.begins_at + (road.goal or 0) if arrived else run.car.spot.travelled) / max(1.0, run.time_driven) * TO_KMH
        rows = [("Time on the road", f"{minutes:.0f}:{seconds:04.1f}"), ("Average speed", f"{average:.0f} km/h"), ("Near misses", str(run.near_misses)),
                ("Longest drift", f"{run.longest_drift:.1f} s"), ("Crashes", str(run.crashes)), ("Photos taken", f"{len(run.passenger.photos)} of {len(run.route)}"),
                ("Rivals beaten", f"{run.challenges.beaten} of {run.challenges.met}"), ("Strange things seen", f"{run.stories.seen} of {run.stories.met}")]
        if isinstance(mode, TimeAttack):
            rows.insert(1, ("Seconds saved", f"{mode.saved:.0f} s"))
        elif arrived and isinstance(mode, Survival):
            rows.insert(1, ("Lives left", f"{mode.lives}   +{mode.text(mode.lives * mode.LIFE_POINTS)}"))
        elif arrived:
            rows.insert(1, ("Time left", f"{run.time_left:.1f} s   +{mode.text(int(run.time_left * mode.POINTS_PER_SECOND))}"))
        return rows

    def draw(self, target: Surface) -> None:
        run, mode, book = self._run, self._run.mode, self.app.scores
        arrived, box = run.phase is Phase.ARRIVED, Rect(34, 130, 560, 560)
        draw_panel(target, box, 228)
        draw_text(target, "Journey complete" if arrived else "So close!", (box.centerx, box.y + 44), 46, SUN if arrived else INK, "center", True, True)
        half = (len(run.route) + 1) // 2 if len(run.route) > 3 else len(run.route)
        for i, part in enumerate((run.route[:half], run.route[half:])):
            route = "  >  ".join(part)
            draw_text(target, ("> " if i and part else "") + route, (box.centerx, box.y + 86 + i * 24), fitting_size(route, 21, 500), MUTED, "center")
        for i, (label, value) in enumerate(self._rows()):
            draw_text(target, label, (box.x + 44, box.y + 134 + i * 33), 23, MUTED)
            draw_text(target, value, (box.right - 44, box.y + 134 + i * 33), 23, INK, "topright", True)
        draw_text(target, mode.text(mode.result(run)), (box.centerx, box.bottom - 78), 58, SEA, "center", True, True)
        draw_text(target, run.car.model.name, (box.x + 26, box.bottom - 78), 22, MUTED, "midleft", True, True)
        if self._entry and book.is_best(self._entry, mode.name):
            draw_text(target, "New best!", (box.right - 26, box.bottom - 78), 22, SUN, "midright", True, True)
        draw_text(target, self.app.pads.hint("Enter: drive again     Esc: title", "{A}: drive again     {B}: title"), (box.centerx, box.bottom - 28), 20, MUTED, "center")
        draw_table(target, Rect(620, 130, 626, 560), type(mode), book, self._entry, self._time)
