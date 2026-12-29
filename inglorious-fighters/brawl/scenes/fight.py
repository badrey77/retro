from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame

from ..config import FRAME
from ..controls import ALONE, FIRST, SECOND, Player
from ..fight import REN, SKILLS, Command, Computer, Fighter, Match, Phase, Rules, Style
from ..fight.training import FrameMeter, InputLog
from ..gamepad import START
from ..places import TEMPLE, Place
from ..view.hud import Hud, draw_hint
from ..view.practice import PracticeHud, Shown
from ..view.world import World
from .base import Scene

if TYPE_CHECKING:
    from ..app import Application


class Dummy:
    """The opponent in practice."""

    HABITS = "stands", "guards", "crouches", "fights back"

    def __init__(self) -> None:
        self.habit = 0
        self._computer = Computer(SKILLS[1])

    def command(self, me: Fighter, foe: Fighter) -> Command:
        if self.habit == 3:
            return self._computer.command(me, foe)
        return (Command(), Command(guard=True), Command(y=-1))[self.habit]


class Bout:
    """A match, its picture and whoever steers: runs the fight in even steps, however fast the screen is."""

    def __init__(self, app: "Application", match: Match, steer, is_quiet: bool = False, aside: float = 0.0, on_step: Callable[[], None] | None = None) -> None:
        self._on_step = on_step
        self.match, self._app, self._steer, self._is_quiet = match, app, steer, is_quiet
        self.world = World(app.stage, match, aside)
        self.hud = Hud(match)
        self._ahead = 0.0

    def update(self, dt: float) -> None:
        match = self.match
        is_slow = match.phase is Phase.ENDED and match.end == "ko" and match.time < 48
        pace = 0.36 if is_slow else 1.0
        self._ahead += dt * pace
        while self._ahead >= FRAME:
            self._ahead -= FRAME
            match.update(*self._steer(self.world.camera.eye))
            self._app.keys.looked()
            if self._on_step:
                self._on_step()
            for event in match.events:
                self.world.show(event)
                self.hud.show(event)
                self._app.audio.show(event, match, self._is_quiet)
            match.events.clear()
        self.world.update(dt, dt * pace)
        self.hud.update(dt)

    def draw(self) -> None:
        self.world.draw(self._ahead / FRAME)


class FightScene(Scene):
    ALONE, VERSUS, PRACTICE, LADDER = "alone", "versus", "practice", "ladder"
    SWITCHES = {pygame.K_F1: "moves", pygame.K_F2: "buttons", pygame.K_F3: "frames"}
    shown = Shown()          # the same for every practice
    is_fight = True
    cues = {}
    pad_keys = {START: pygame.K_ESCAPE}

    def __init__(self, app: "Application", mode: str = ALONE, skill: int = 1, styles: tuple[Style, Style] = (REN, REN), place: Place = TEMPLE) -> None:
        super().__init__(app)
        self.mode, self.skill, self.styles, self.place = mode, skill, styles, place
        self.dummy = Dummy()
        self.restart()

    def restart(self) -> None:
        app = self.app
        self.match = Match(self.styles, Rules(is_practice=self.mode == self.PRACTICE), self.place)
        if self.mode == self.VERSUS:
            players = Player(app.keys, FIRST, app.pads, 0), Player(app.keys, SECOND, app.pads, 1)
            self._steer = lambda eye: tuple(p.command(f, eye) for p, f in zip(players, self.match.fighters))
        else:
            player = Player(app.keys, ALONE, app.pads, None)
            other = self.dummy if self.mode == self.PRACTICE else self._opponent()
            self._steer = lambda eye: (player.command(self.match.fighters[0], eye), other.command(self.match.fighters[1], self.match.fighters[0]))
        self._log, self._meter = InputLog(), FrameMeter()
        self._practice_hud = PracticeHud(self.match, self._log, self._meter, self.shown)
        self.bout = Bout(app, self.match, self._steer, on_step=self._watch if self.mode in (self.PRACTICE, self.LADDER) else None)
        app.audio.announcer.hush()
        app.audio.prepare(self.match)

    def _opponent(self) -> Computer:
        return Computer(SKILLS[self.skill])

    def _watch(self) -> None:
        """After every frame of practice."""
        me = self.match.fighters[0]
        self._log.update(me.command, 1 if me.way.dot(self.bout.world.camera.eye.right) >= 0 else -1)
        self._meter.update(self.match, self.match.events)

    def handle(self, event: pygame.event.Event) -> None:
        if self.mode == self.PRACTICE and event.type == pygame.KEYDOWN and event.key in self.SWITCHES:
            name = self.SWITCHES[event.key]
            setattr(self.shown, name, not getattr(self.shown, name))
            return
        from .menus import PauseScene
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE or event.type == pygame.WINDOWFOCUSLOST and not self.match.is_over:
            self.app.scenes.push(PauseScene(self.app, self))

    def update(self, dt: float) -> None:
        self.bout.update(dt)
        if self.match.is_over:
            self._finish()

    def _finish(self) -> None:
        from .menus import ResultScene
        self.app.scenes.push(ResultScene(self.app, self))

    def draw(self, target: pygame.Surface) -> None:
        self.bout.draw()
        self.bout.hud.draw(target)
        if self.mode == self.PRACTICE:
            self._practice_hud.draw(target, self.app.scenes.current is not self)
            draw_hint(target, self.app.pads.hint("F1: list of moves     F2: buttons     F3: frame data     Esc: options", "{START}: options, list of moves, buttons, frame data"))
