"""The shootout itself, and the nine seconds after the last life."""
from __future__ import annotations

import math
from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface, Vector3

from ..announcer import CONTINUE, NUMBERS, OVER
from ..audio import Cue
from ..game import ARCADE, REDWATER, CueEvent, Chapter, Mode, Person, Phase, Role, Shootout
from ..game import poses
from ..game.ride import View
from ..gamepad import A, B, BACK, LB, RB, START, X
from ..ui import BLOOD, GOLD, INK, draw_hint, draw_panel, draw_poster
from ..view.director import last_view
from ..view.hud import Hud, draw_iris
from ..view.world import World
from .base import Scene

if TYPE_CHECKING:
    from ..app import Application

FIRE, RELOAD = pygame.K_LCTRL, pygame.K_r
GUN_BUTTONS = {A: FIRE, RB: FIRE, X: RELOAD, B: RELOAD, LB: RELOAD, START: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}
SIZE = 1280, 720


class GunScene(Scene):
    """The mouse or a stick moves the cross; a click fires."""
    cues: dict = {}
    pad_keys = GUN_BUTTONS
    is_fight = True
    STICK = 1050        # pixels a second

    def __init__(self, app: "Application") -> None:
        super().__init__(app)
        self._pulled = [False, False]
        self._holds = False          # the trigger, with the mouse or a key

    @property
    def aim(self) -> tuple[float, float]:
        """Where the cross is in the picture, both from -1 to 1."""
        x, y = self.app.mouse
        return x / SIZE[0] * 2 - 1, 1 - y / SIZE[1] * 2

    @property
    def slowness(self) -> float:
        """Less than 1 where a stick should move the cross more slowly."""
        return 1.0

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1 or event.type == pygame.KEYUP and event.key == FIRE:
            self._holds = False
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                self._holds = True
                self.fire()
            elif event.button == 3:
                self.reload()
        elif event.type == pygame.KEYDOWN:
            if event.key == FIRE:
                self._holds = not self.app.pads.in_use        # a button of a gamepad is asked directly
                self.fire()
            elif event.key in (RELOAD, pygame.K_SPACE):
                self.reload()
            elif event.key in (pygame.K_ESCAPE, pygame.K_p):
                self.pause()
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.pause()

    def _steer(self, dt: float) -> None:
        pads = self.app.pads
        x, y = pads.axis(pygame.CONTROLLER_AXIS_LEFTX), pads.axis(pygame.CONTROLLER_AXIS_LEFTY)
        push = math.hypot(x, y)
        if push > 0.16:
            speed = self.STICK * min(1.0, (push - 0.16) / 0.80) ** 1.7 * self.slowness * dt / push
            self.app.mouse = max(0, min(SIZE[0], self.app.mouse[0] + x * speed)), max(0, min(SIZE[1], self.app.mouse[1] + y * speed))
        for i, (axis, act) in enumerate(((pygame.CONTROLLER_AXIS_TRIGGERRIGHT, self.fire), (pygame.CONTROLLER_AXIS_TRIGGERLEFT, self.reload))):
            value = pads.axis(axis)
            if value > 0.45 and not self._pulled[i]:
                self._pulled[i] = True
                act()
            elif value < 0.25:
                self._pulled[i] = False

    @property
    def is_held(self) -> bool:
        pads = self.app.pads
        return self._holds or self._pulled[0] or pads.is_down(A) or pads.is_down(RB)

    def fire(self) -> None: ...
    def reload(self) -> None: ...

    def pause(self) -> None:
        from .menus import PauseScene
        self._holds = False
        self.app.scenes.push(PauseScene(self.app))


class PlayScene(GunScene):
    TUNES = {"prison": "night", "mine": "night", "shaft": "charge", "river": "ragtime", "ghost": "night", "siege": "charge"}
    ZOOM, TURN = 13.0, (17.0, 10.0)       # degrees: of a scope, and how far it turns to each side

    def __init__(self, app: "Application", skill: int = 1, chapter: Chapter = REDWATER, before: Shootout | None = None, mode: Mode = ARCADE) -> None:
        super().__init__(app)
        self.skill, self.game, self.world = skill, Shootout(skill, chapter, before, mode, app.scores.locker.loadout), World(app.stage, place=chapter.scenes[0].place)
        self.hud = Hud(self.game)
        self._drawn, self._black = 0.0, 1.0        # the gun, the fade
        self._end = 0.0
        self._cut = None
        self._scoped = 0.0          # 1 while the player looks through the scope
        self._show()

    def on_exit(self) -> None:
        self.app.scores.earn(self.game.take_pay())

    @property
    def slowness(self) -> float:
        """A little help for the stick: the cross moves more slowly over somebody dangerous."""
        for person in self.game.people:
            if person.is_active and not person.is_friend:
                joints = person.body.joints
                x, y, depth = self.world.eye.project(joints["neck"], SIZE)
                cross = self.cross
                if depth > 0 and math.hypot(x - cross[0], y - cross[1]) < 60:
                    return 0.35 if self._scoped > 0.5 else 0.45
        return 0.6 if self._scoped > 0.5 else 1.0

    @property
    def cross(self) -> tuple[float, float]:
        return (640.0, 360.0) if self._scoped > 0.5 else self.app.mouse

    def fire(self) -> None:
        self.world.turn = self.game.gun.bullets
        self.game.fire(self.world.eye.place, self.world.ray(*((0.0, 0.0) if self._scoped > 0.5 else self.aim)))
        self._show()

    def reload(self) -> None:
        self.game.reload()
        self._show()

    @property
    def _skip_to(self) -> float:
        return self.game._ride.seconds - 1.4 if not self.game.chapter.is_mixed else 0.0

    def skip(self) -> None:
        self.game.phase_time = max(self.game.phase_time, self._skip_to)

    def handle(self, event: pygame.event.Event) -> None:
        game = self.game
        if game.scene_at == 0 and game.phase is Phase.RIDE and game.phase_time < self._skip_to and (event.type == pygame.MOUSEBUTTONDOWN or event.type == pygame.KEYDOWN and event.key in (FIRE, RELOAD, pygame.K_SPACE, pygame.K_RETURN)):
            self.skip()        # the view of the town
        else:
            super().handle(event)

    def _enter(self) -> None:
        """The next part, perhaps at another place."""
        scene, at = self.game.scene, self.game.scene_at
        self.app.scores.earn(self.game.take_pay())
        self.world.arm = self.app.audio.arm = self.game.gun.arm
        if (self.world.place, self.world.mood) != (scene.place, scene.light) and at or at and (self.game.chapter.posters or self.game.chapter.is_mixed):
            self._black = 1.0
        self.world.enter(scene.place, scene.light, scene.look)
        self.app.audio.is_rapid = scene.look == "gatling"
        self.app.audio.tune(self.TUNES.get(scene.place, "ride"))
        self.app.audio.around(self.game.place.sound)
        if scene.place == "train" and at in (0, 3):
            self.app.audio.show(CueEvent("whistle"))
        posters = self.game.chapter.posters
        if posters:
            person = Person(Role(posters[at].look.key, (0, 0, 0), how="stand", is_friend=True))
            person.pose = poses.STAND
            self.hud.poster = posters[at], self.world.portrait(person, (240, 240))

    def _show(self) -> None:
        for event in self.game.events:
            self.world.show(event)
            self.hud.show(event)
            self.app.audio.show(event)
            if isinstance(event, CueEvent) and event.key == "scene":
                self._enter()
            if isinstance(event, CueEvent) and event.key == "last":
                self._cut = last_view(self.game.last, self.game) if self.game.last else None
        self.game.events.clear()

    def update(self, dt: float) -> None:
        game = self.game
        self._steer(dt)
        if game.gun.is_automatic and game.phase is Phase.FIGHT and self.is_held:
            self.fire()
        game.update(dt)
        self.world.follow(game.people, game.missiles, game.fires)
        if self.world.has_thundered:
            self.app.audio.show(CueEvent("thunder"))
        self._show()
        opening = game.scene_at == 0 and game.phase is Phase.RIDE and game.phase_time < self._skip_to - 0.2
        goal = 0.0 if opening or game.phase in (Phase.LAST, Phase.DONE, Phase.OVER) else 1.0
        self._drawn += (goal - self._drawn) * min(1.0, 7 * dt)
        self._black = max(0.0, self._black - 1.4 * dt)
        view, aim = game.view, self.aim
        if game.phase is Phase.LAST and self._cut:
            view, aim = self._cut, (0.0, 0.0)
        elif game.phase is Phase.RIDE:
            aim = aim[0] * 0.5, aim[1] * 0.5
        goal = 1.0 if game.scene_at >= 0 and game.scene.look == "scope" and game.phase is Phase.FIGHT else 0.0
        self._scoped += max(-dt * 3, min(dt * 3, goal - self._scoped))
        if self._scoped and not (game.phase is Phase.LAST and self._cut):
            view, aim = self._through_scope(view), (0.0, 0.0)
        self.world.look(view, aim)
        self.world.update(dt, dt * game.pace)
        self.hud.update(dt)
        if game.phase is Phase.OVER and game.phase_time > 1.0:
            self.app.scenes.push(ContinueScene(self.app, game, self._go_on))
        elif game.phase is Phase.DONE:
            self.app.audio.tune("")
            self._end += dt / 1.3
            if self._end >= 1:
                from .chapter import move_on
                from .duel import DuelScene
                if game.chapter.foes:
                    self.app.scenes.reset(DuelScene(self.app, game, self.skill))
                else:
                    move_on(self.app, game, self.skill)

    def _through_scope(self, view: View) -> View:
        """The mouse turns the rifle."""
        t = self._scoped * self._scoped * (3 - 2 * self._scoped)
        x, y = self.aim
        way = Vector3(view.way)
        way.rotate_ip(-x * self.TURN[0] * t, Vector3(0, 1, 0))
        way.rotate_ip(y * self.TURN[1] * t, way.cross(Vector3(0, 1, 0)))
        return View(view.place, view.place + way * 30, view.fov + (self.ZOOM - view.fov) * t)

    def _go_on(self) -> None:
        self.game.go_on()
        self.app.audio.tune(self.TUNES.get(self.game.scene.place, "ride"))

    def draw(self, target: Surface) -> None:
        game = self.game
        is_cut = game.phase is Phase.LAST and self._cut is not None
        gun = (self.aim, game.gun.age, 1 - game.gun.loading / game.gun.RELOAD if game.gun.loading > 0 else 0.0, self._drawn)
        self.world.draw(game.people, game.props, None if is_cut or self._drawn < 0.02 or self._scoped > 0.3 else gun, True, game.missiles)
        self.hud.draw(target, self.world.eye, self.app.mouse if self._drawn > 0.5 else None, 0.0 if is_cut else self._scoped)
        if self._black > 0:
            shade = Surface(target.get_size(), pygame.SRCALPHA)
            shade.fill((8, 6, 6, round(255 * self._black)))
            target.blit(shade, (0, 0))
        draw_iris(target, self._end)
        if game.scene_at == 0 and game.phase is Phase.RIDE and 1 < game.phase_time < self._skip_to:
            draw_hint(target, self.app.pads.hint("Click to skip", "{A} to skip"))


class ContinueScene(Scene):
    """Nine seconds to get up again."""
    is_overlay = True
    cues: dict = {}
    READY = 0.7         # the last shots of a hectic moment do not count
    pad_keys = {A: pygame.K_RETURN, START: pygame.K_RETURN, RB: pygame.K_RETURN, B: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}

    def __init__(self, app: "Application", game: Shootout, on_yes: Callable[[], None]) -> None:
        super().__init__(app)
        self._game, self._on_yes = game, on_yes
        self.time, self._said, self._over = 0.0, 10, -1.0
        app.audio.tune("")
        app.audio.announcer.hush()
        if game.continues > 0:
            app.audio.announcer.say(CONTINUE)
        else:
            self._lose()

    @property
    def count(self) -> int:
        return 9 - max(0, int((self.time - 1.2) / 1.05))

    def handle(self, event: pygame.event.Event) -> None:
        is_yes = event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) or event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
        is_no = event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
        if self.time < self.READY:
            return
        if self._over >= 0:
            if (is_yes or is_no) and self._over > 0.6:
                self._leave()
        elif is_yes:
            self.app.audio.play(Cue.CONFIRM)
            self.app.audio.announcer.hush()
            self.app.scenes.pop()
            self._on_yes()
        elif is_no:
            self._lose()

    def _lose(self) -> None:
        self._over = 0.0
        self.app.audio.announcer.hush()
        self.app.audio.announcer.say(OVER)

    def _leave(self) -> None:
        from .menus import ResultScene
        self.app.scenes.reset(ResultScene(self.app, self._game, False))

    def update(self, dt: float) -> None:
        self.time += dt
        if self._over >= 0:
            self._over += dt
            if self._over > 3:
                self._leave()
        elif self.count < 1:
            self._lose()
        elif self.time > 1.2 and self.count < self._said:
            self._said = self.count
            self.app.audio.announcer.say(NUMBERS[self.count - 1])

    def draw(self, target: Surface) -> None:
        shade = Surface(target.get_size(), pygame.SRCALPHA)
        shade.fill((40, 8, 4, 150))
        target.blit(shade, (0, 0))
        if self._over >= 0:
            draw_poster(target, "Time is up" if self._game.mode.clock else "Game over", (640, 340), 110, BLOOD)
            return
        draw_panel(target, Rect(390, 170, 500, 360), 215)
        draw_poster(target, "Continue?", (640, 230), 58, INK)
        t = (self.time - 1.2) / 1.05 % 1 if self.time > 1.2 else 1
        draw_poster(target, str(max(1, self.count)), (640, 350), 130 if t > 0.2 else 150, GOLD)
        draw_poster(target, "for half of your points", (640, 458), 28, INK)
        left = self._game.continues
        draw_poster(target, "The last one" if left == 1 else f"{left} left", (640, 500), 26, GOLD if left > 1 else BLOOD)
        draw_hint(target, self.app.pads.hint("Click or Enter: get up again   Esc: give up", "{A}: get up again   {B}: give up"))
