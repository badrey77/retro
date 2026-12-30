"""One against one: with the camera of a duel, or two players on one machine."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface, Vector3

from ..game import CueEvent, Shootout
from ..game.duel import FOES, Act, Duel, Versus
from ..game.people import State
from ..game.ride import View
from ..gamepad import BACK, START
from ..icon import paint_star
from ..view.light import LIGHTS
from ..ui import BLOOD, GOLD, INK, draw_hint, draw_panel, draw_poster
from ..view.hud import Hud, draw_bars, draw_cross, draw_iris, ring_color
from ..view.world import World
from ..game.places import PLACES
from .base import Scene
from .play import SIZE, ContinueScene, GunScene

if TYPE_CHECKING:
    from ..app import Application


class DuelScene(GunScene):
    LOW = 590        # pixels from the top; below this line the hand is at the holster

    def __init__(self, app: "Application", game: Shootout, skill: int, number: int = 0, seed: int | None = None) -> None:
        """number: which of the duels of the chapter."""
        super().__init__(app)
        foe = FOES[game.chapter.foes[number]]
        self.game, self.skill, self.world, self.number = game, skill, World(app.stage, LIGHTS[foe.light], foe.place), number
        self.duel = Duel(game.skill.patience, game.skill.worth, seed, foe)
        self.hud = Hud(game)
        self.world.noon = 0.0 if foe.outfit == "crow" else 1.0
        self._props = self.world_props()
        self._open, self._drawn, self._age, self._heart, self._end = 0.0, 0.0, 9.0, 0.0, 0.0
        app.audio.tune("showdown")
        app.audio.around(PLACES[foe.place].sound)
        app.audio.arm = "colt"

    def on_exit(self) -> None:
        self.app.scores.earn(self.game.take_pay())

    def world_props(self) -> list:
        """What stands around; nothing in the way of a bullet."""
        me, props = self.duel.my_place, self.game.props if self.game.chapter.scenes and self.game.place.key == self.world.place else PLACES[self.world.place].furnish()
        return [p for p in props if not (abs(p.place.x) < 1.8 and me.z - 13.5 < p.place.z < me.z + 2 and abs(p.place.y - me.y) < 2)]

    @property
    def is_low(self) -> bool:
        return self.app.mouse[1] >= self.LOW

    def fire(self) -> None:
        if self.duel.act is Act.SHOTS:
            self.duel.skip()
            self.world.noon = 1.0
            return
        if self.duel.act is Act.DRAW and self._age < 0.25:
            return
        if self.duel.act is Act.DRAW:
            self._age, self._drawn = 0.0, 1.0
            self.world.raise_gun(self.aim)
        self.duel.fire(self.world.eye.place, self.world.ray(*self.aim))
        self._show()

    def _show(self) -> None:
        for event in self.duel.events:
            self.world.show(event)
            self.app.audio.show(event)
            if isinstance(event, CueEvent):
                if event.key == "bell":
                    self.world.noon = 1.0
                elif event.key == "draw":
                    self.app.audio.tune("")
                elif event.key == "hurt":
                    self.game.lives -= 1
                    self.game.hurt = 0.0
                elif event.key == "won":
                    self.game.earn(self.duel.points)
        self.duel.events.clear()

    def _again(self) -> None:
        self.game.revive()
        self.app.audio.tune("showdown")

    def update(self, dt: float) -> None:
        duel, act = self.duel, self.duel.act
        self._steer(dt)
        self._open = min(1.0, self._open + dt / 0.9)
        self._age += dt
        self.game.hurt += dt
        duel.update(dt, self.is_low)
        self._show()
        if act is Act.LOST and duel.act is Act.HOLD:
            if self.game.lives <= 0:
                self.app.scenes.push(ContinueScene(self.app, self.game, self._again))
            else:
                self.app.audio.tune("showdown")
        if duel.act in (Act.HOLD, Act.WAIT):
            self._heart += dt
            if self._heart > (0.95 if duel.act is Act.HOLD else 0.72):
                self._heart = 0.0
                self.app.audio.show(CueEvent("heart"))
        goal = 1.0 if duel.act in (Act.DRAW, Act.WON) else 0.0
        self._drawn += (goal - self._drawn) * min(1.0, 16 * dt)
        slow = 0.35 if duel.act is Act.WON and duel.act_time < 1.6 else 1.0
        self.world.look(duel.view, (0.0, 0.0) if not duel.is_first_person else (self.aim[0] * 0.4, self.aim[1] * 0.4), 1.0 if duel.is_first_person else 0.3)
        self.world.update(dt, dt * slow)
        self.hud.update(dt)
        if duel.act is Act.WON and duel.act_time > 3.6:
            self._end += dt / 1.1
            if self._end >= 1:
                from .chapter import move_on
                self.game.tally.duel(duel.took)
                if self.number + 1 < len(self.game.chapter.foes):
                    self.app.scenes.reset(DuelScene(self.app, self.game, self.skill, self.number + 1))
                else:
                    move_on(self.app, self.game, self.skill)

    def draw(self, target: Surface) -> None:
        duel = self.duel
        first = duel.is_first_person
        drawn = duel.act in (Act.WON, Act.LOST) or duel.act is Act.DRAW and duel.act_time > duel.limit * 0.42
        self.world.draw(duel.foes if first else [*duel.foes, duel.me], self._props, (self.aim, self._age, 0.0, self._drawn) if first and self._drawn > 0.02 else None, drawn)
        if self.game.hurt < 0.6:
            self.hud._draw_pain(target, 1 - self.game.hurt / 0.6)
        draw_bars(target, 1.0)
        if not first:
            if duel.shot == "clock":
                draw_poster(target, "High noon", (640, 610), 54, GOLD, opacity=min(1, duel.act_time * 2, (2.6 - duel.act_time) * 3))
            elif duel.shot == "wide":
                draw_poster(target, duel.info.name, (640, 590), 48, GOLD, opacity=min(1, duel.act_time * 3))
                if len(self.game.chapter.foes) > 1:
                    draw_poster(target, f"{'Chapter ' + str(self.game.chapter.number) if self.game.chapter.number else self.game.chapter.title}, duel {self.number + 1} of {len(self.game.chapter.foes)}", (640, 550), 22, INK, opacity=min(1, duel.act_time * 3))
                draw_poster(target, duel.info.text, (640, 636), 25, INK, opacity=min(1, duel.act_time * 3))
            draw_hint(target, self.app.pads.hint("Click to skip", "{A} to skip"))
        else:
            self._draw_fight(target)
        draw_iris(target, 1 - self._open)
        draw_iris(target, self._end)

    def _draw_fight(self, target: Surface) -> None:
        duel, act, low = self.duel, self.duel.act, self.is_low
        self.hud._draw_state(target)
        if act in (Act.HOLD, Act.WAIT, Act.FOUL):
            color, zone = GOLD if low else INK, Rect(0, 0, 460, 76)
            zone.midtop = 640, self.LOW + 10
            draw_panel(target, zone, 200)
            pygame.draw.rect(target, color, zone, 3, border_radius=10)
            draw_poster(target, "Holster" if not low else "Hand at the holster", zone.center, 30, color)
        if act is Act.HOLD and not low:
            draw_poster(target, "Lower your hand", (640, 180), 44, INK)
            y = 520 + 12 * math.sin(duel.time * 6)
            pygame.draw.polygon(target, GOLD, [(620, y), (660, y), (640, y + 28)])
        elif act in (Act.HOLD, Act.WAIT):
            draw_poster(target, "Wait for the bell...", (640, 180), 40, INK)
        elif act is Act.FOUL:
            draw_poster(target, "Too early!", (640, 200), 70, BLOOD)
        elif act is Act.DRAW:
            if duel.act_time < 0.6:
                draw_poster(target, "Draw!", (640, 170), 120, GOLD)
            for foe in duel.foes:
                if foe.state is State.AIMS:
                    joints = foe.body.joints
                    x, y, _ = self.world.eye.project(joints["neck"].lerp(joints["hip"], 0.35), SIZE)
                    pygame.draw.circle(target, (40, 24, 16), (x, y), round(150 - 85 * duel.share) + 2, 9)
                    pygame.draw.circle(target, ring_color(duel.share), (x, y), round(150 - 85 * duel.share), 5)
        elif act is Act.LOST:
            draw_poster(target, "Too slow!", (640, 200), 70, BLOOD)
        elif act is Act.WON:
            draw_poster(target, "Disarmed!" if not duel.foe.has_gun else "Faster!", (640, 150), 54, GOLD)
            draw_poster(target, f"{duel.took:.2f} seconds", (640, 215), 36, INK)
        if act is not Act.WON:
            draw_cross(target, self.app.mouse, math.exp(-self._age * 9))


class VersusScene(Scene):
    """Two players, two buttons, one bell. Other words are only there to fool them."""
    is_fight = True
    cues: dict = {}
    pad_keys = {START: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}
    KEYS = {pygame.K_a: 0, pygame.K_q: 0, pygame.K_LSHIFT: 0, pygame.K_l: 1, pygame.K_RETURN: 1, pygame.K_RSHIFT: 1}
    NAMES = "Left", "Right"

    def __init__(self, app: "Application", seed: int | None = None) -> None:
        super().__init__(app)
        self.game, self.world, self._props = Versus(seed), World(app.stage), PLACES["town"].furnish()
        self._open = 0.0
        app.audio.tune("showdown")
        app.audio.around("")

    def handle(self, event: pygame.event.Event) -> None:
        who = None
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._leave()
                return
            who = self.KEYS.get(event.key)
        elif event.type == pygame.CONTROLLERBUTTONDOWN and event.button not in (START, BACK):
            who = self.app.pads.number_of(event.instance_id) % 2 if len(self.app.pads.all) > 1 else 1
        if who is None:
            return
        if self.game.is_over:
            if self.game.time > 2:
                self.app.scenes.reset(VersusScene(self.app))
            return
        self.game.fire(who)
        self._show()

    def _leave(self) -> None:
        from .menus import TitleScene
        self.app.scenes.reset(TitleScene(self.app))

    def _show(self) -> None:
        for event in self.game.events:
            self.world.show(event)
            self.app.audio.show(event)
        self.game.events.clear()

    def update(self, dt: float) -> None:
        self._open = min(1.0, self._open + dt / 0.8)
        self.game.update(dt)
        self._show()
        near = min(1.0, self.game.time / 5) if not self.game.is_drawn else 1.0
        self.world.look(View(Vector3(0, 1.75, -24.0 - 1.3 * near), Vector3(0, 1.25, -35), 46), sway=0.5)
        self.world.update(dt, dt * (0.4 if self.game.is_drawn and self.game.time < 1 else 1.0))

    def draw(self, target: Surface) -> None:
        game = self.game
        self.world.draw(game.people, self._props, None, game.is_drawn)
        draw_bars(target, 1.0)
        for i, x in enumerate((300, 980)):
            draw_poster(target, self.NAMES[i], (x, 34), 32, GOLD if i == 0 else INK)
            for k in range(game.ROUNDS):
                paint_star(target, (x - 40 + k * 40, 90), 14, GOLD if k < game.wins[i] else (84, 66, 54), (40, 24, 16))
        if game.word and game.word_time < 0.8 and not game.is_drawn:
            draw_poster(target, game.word, (640, 200), 110, GOLD)
        if game.is_drawn:
            name = self.NAMES[game.winner]
            if game.is_over and game.time > 1.4:
                draw_poster(target, f"{name} wins!", (640, 190), 90, GOLD)
            elif game.is_foul:
                draw_poster(target, f"{self.NAMES[1 - game.winner]}: too early!", (640, 190), 60, BLOOD)
            else:
                draw_poster(target, f"{name}: {max(0.0, game.took):.2f} seconds", (640, 190), 56, GOLD)
        text = "Any shot: again   Esc: back" if game.is_over else "Fire when the bell rings and it says Draw!   Left: A   Right: L   or a gamepad each   Esc: back"
        draw_hint(target, text)
        draw_iris(target, 1 - self._open)
