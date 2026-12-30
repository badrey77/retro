"""The gunsmith of Redwater."""
from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface, Vector3

from ..audio import Cue
from ..game import ARMS, UPGRADES, VEST
from ..game.places import PLACES
from ..game.ride import View
from ..ui import BLOOD, GAIN, GOLD, INK, MUTED, draw_hint, draw_panel, draw_poster, draw_text, number, wrapped
from ..view.world import World
from .base import MENU_CUES, Scene

if TYPE_CHECKING:
    from ..app import Application

ENTER = pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE


class ArmoryScene(Scene):
    """Guns on the left, what can be done with them on the right."""

    def __init__(self, app: "Application", on_back: Callable[[], None]) -> None:
        super().__init__(app)
        self.locker, self._on_back = app.scores.locker, on_back
        self.gun = next(i for i, a in enumerate(ARMS) if a.key == self.locker.worn)
        self.column, self.row = 0, 0
        self.world, self._props, self._time = World(app.stage, place="town"), PLACES["town"].furnish(), 0.0
        self.world.enter("town", "evening")
        self._note, self._note_time, self._is_good = "", 9.0, True

    def gun_rect(self, i: int) -> Rect:
        return Rect(40, 96 + i * 88, 330, 78)

    def row_rect(self, i: int) -> Rect:
        """The four upgrades, and the vest below."""
        return Rect(880, 96 + i * 88 + (20 if i == len(UPGRADES) else 0), 360, 78)

    @property
    def rows(self) -> tuple:
        return *UPGRADES, VEST

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._on_back()
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.column = 1 if event.key == pygame.K_RIGHT else 0
            elif event.key in (pygame.K_UP, pygame.K_DOWN):
                step = 1 if event.key == pygame.K_DOWN else -1
                if self.column:
                    self.row = (self.row + step) % len(self.rows)
                else:
                    self.gun = (self.gun + step) % len(ARMS)
            elif event.key in ENTER:
                self._choose()
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            is_click = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
            for i in range(len(ARMS)):
                if is_click and self.gun_rect(i).collidepoint(event.pos):
                    again = self.gun == i and self.column == 0
                    self.column, self.gun = 0, i
                    if again or ARMS[i].key in self.locker.owned:       # the first click only shows what it costs
                        self._choose()
                    else:
                        self.app.audio.play(Cue.MOVE)
            for i in range(len(self.rows)):
                if self.row_rect(i).collidepoint(event.pos):
                    self.column, self.row = 1, i
                    if is_click:
                        self._choose()

    def _choose(self) -> None:
        locker, arm = self.locker, ARMS[self.gun]
        if self.column == 0:
            is_new = arm.key not in locker.owned
            if locker.buy_gun(arm.key):
                self._say(f"The {arm.name} is yours" if is_new else f"You take the {arm.name}", True, is_new)
            else:
                self._say(f"${number(arm.price - locker.money)} more, and it is yours", False)
        else:
            what = self.rows[self.row]
            price = locker.price(what, arm.key)
            if what is not VEST and arm.key not in locker.owned:
                self._say("Buy the gun first", False)
            elif price is None:
                self._say("Better than that is impossible", False)
            elif locker.buy(what, arm.key):
                self._say(f"{what.name}: done", True, True)
            else:
                self._say(f"${number(price - locker.money)} are missing", False)

    def _say(self, text: str, is_good: bool, is_bought: bool = False) -> None:
        self._note, self._note_time, self._is_good = text, 0.0, is_good
        self.app.audio.coin() if is_bought else self.app.audio.play(Cue.CONFIRM if is_good else Cue.BACK)
        if is_good:
            self.app.scores.save()

    def update(self, dt: float) -> None:
        self._time += dt
        self._note_time += dt
        self.world.look(View(Vector3(3.2, 1.7, 27.0), Vector3(-6, 2.2, 14), 46), sway=0.2)
        self.world.update(dt)

    def draw(self, target: Surface) -> None:
        locker, arm = self.locker, ARMS[self.gun]
        self.world.draw([], self._props)
        self.world.show_gun(arm.key, self._time)
        draw_poster(target, "Armory", (640, 44), 52, GOLD)
        draw_poster(target, f"${number(locker.money)}", (1236, 44), 40, GAIN, "midright")
        for i, a in enumerate(ARMS):
            rect, owned = self.gun_rect(i), a.key in locker.owned
            draw_panel(target, rect, 240 if i == self.gun else 190)
            if i == self.gun:
                pygame.draw.rect(target, GOLD if self.column == 0 else MUTED, rect, 3, border_radius=10)
            draw_text(target, a.name, (rect.x + 18, rect.y + 12), 27, GOLD if a.key == locker.worn else INK, bold=True)
            state = "In your holster" if a.key == locker.worn else "Yours" if owned else f"${number(a.price)}"
            draw_text(target, state, (rect.x + 18, rect.y + 45), 20, GAIN if not owned and a.price <= locker.money else MUTED)
        load = locker.loadout_of(arm.key)
        rect = Rect(400, 500, 450, 158)
        draw_panel(target, rect, 225)
        for i, line in enumerate(wrapped(arm.text, 22, 410)):
            draw_text(target, line, (rect.centerx, rect.y + 12 + i * 27), 22, INK, "midtop")
        for i, (what, value) in enumerate((("Rounds", str(load.room)), ("Loading", f"{load.reload:.2f} s"), ("Against bosses", f"{load.power:g}"), ("Shots a second", f"{1 / arm.pause:.1f}"))):
            x, y = rect.x + 20 + i % 2 * 215, rect.y + 82 + i // 2 * 34
            draw_text(target, what, (x, y), 20, MUTED)
            draw_text(target, value, (x + 195, y), 22, INK, "topright", True)
        for i, what in enumerate(self.rows):
            rect, price = self.row_rect(i), locker.price(what, arm.key)
            is_open = what is VEST or arm.key in locker.owned
            draw_panel(target, rect, 240 if self.column and i == self.row else 190)
            if self.column and i == self.row:
                pygame.draw.rect(target, GOLD, rect, 3, border_radius=10)
            draw_text(target, what.name, (rect.x + 18, rect.y + 10), 24, INK if is_open else MUTED, bold=True)
            draw_text(target, what.text, (rect.x + 18, rect.y + 44), 18, MUTED)
            level = locker.vest if what is VEST else load.level(what.key)
            for k in range(len(what.prices)):
                pygame.draw.circle(target, GOLD if k < level else (92, 72, 58), (rect.right - 24 - (len(what.prices) - 1 - k) * 22, rect.y + 24), 7)
            text = "Best there is" if price is None else f"${number(price)}"
            draw_text(target, text, (rect.right - 16, rect.y + 44), 19, MUTED if price is None or not is_open else GAIN if price <= locker.money else BLOOD, "topright", True)
        if self._note_time < 2.4:
            draw_poster(target, self._note, (640, 120), 30, GOLD if self._is_good else INK, opacity=(2.4 - self._note_time) * 2)
        for i, line in enumerate(("100 points pay $1, in every mode.", "Arcade is ridden with the plain Peacemaker.")):
            draw_text(target, line, (625, 446 + i * 23), 18, INK, "midtop", shadow=True)
        draw_hint(target, self.app.pads.hint("Click or Enter: buy, or take the gun   Esc: back", "{A}: buy, or take the gun   {B}: back"))
