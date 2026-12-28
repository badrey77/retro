from __future__ import annotations

import pygame
from pygame import Rect

from ..announcer import ACCOMPLISHED, AMMUNITION, DONE, FAILED, MISSED, WELCOME, opening, reward_line
from ..audio import Cue
from ..flight import HANDICAPS, AmmoEvent, Battle, GoalEvent, HitEvent, MessageEvent, Result, ShotEvent, State
from ..gamepad import BACK, DOWN, LB, LEFT, RB, RIGHT, START, UP, A, B, X, Y
from ..history import PLANES, Mission
from ..ui import INK, MUTED, draw_panel, draw_text
from ..view.camera import Camera
from ..view.chart import ground_of
from ..view.hud import Hud
from ..view.world import World
from .base import Scene
from .map import MapScene
from .parts import GOLD, headline


class FlyScene(Scene):
    is_flown = True
    cues: dict[int, Cue] = {}
    pad_keys = {START: pygame.K_ESCAPE, X: pygame.K_t, B: pygame.K_v, BACK: pygame.K_f, LEFT: pygame.K_o, DOWN: pygame.K_RETURN, UP: pygame.K_g, RIGHT: pygame.K_n}
    HURRY = 8       # how much faster time passes while the player is at home
    INTRO = 5.2

    def __init__(self, app, mission: Mission, plane: str | None = None) -> None:
        super().__init__(app)
        self.mission, self.plane = mission, plane or mission.plane
        ground = ground_of(*mission.target)
        self.battle = self._make_battle(ground)
        self.battle.player.pilot.is_easy = app.log.is_easy
        self._world = World(self.battle, app.stage, ground)
        self._camera, self._hud = Camera(self.battle), self._make_hud()
        self._camera.view = app.log.view
        self._intro = self.INTRO
        self._since_toggle = self._since_launch = 9.0
        self._flown = self.battle.player
        self._ended = 0.0
        self.battle.events.subscribe(HitEvent, self._on_hit)
        self.battle.events.subscribe(ShotEvent, self._on_shot)
        self.battle.events.subscribe(GoalEvent, self._on_goal)
        self.battle.events.subscribe(AmmoEvent, self._on_ammunition)
        self._later: list[MessageEvent] = []      # until the banner has gone
        self._was_away = False
        self._has_cheered = self._has_called = False
        app.audio.attach(self.battle)
        app.audio.announcer.hush()
        self._announce()

    # --- what the flight school does in another way ---

    BACK_TEXT = "Back to the missions"

    def _make_battle(self, ground) -> Battle:
        return Battle(self.mission, PLANES[self.plane], is_land=ground.is_land, handicap=HANDICAPS[self.app.log.handicap])

    def _make_hud(self) -> Hud:
        return Hud(self.battle, self.app.log.shows_goals, self.app.log.shows_map)

    def _announce(self) -> None:
        self.app.audio.announcer.say(opening(self.mission), self.mission.call)

    def _leave(self) -> None:
        self.battle.leave()

    def restart(self) -> Scene:
        return FlyScene(self.app, self.mission, self.plane)

    def way_back(self) -> Scene:
        from .campaign import CampaignScene
        return CampaignScene(self.app, self.mission.side, self.mission.number)

    # --- all flights ---

    def on_exit(self) -> None:
        self.battle.events.close()
        self.app.audio.detach()
        self.app.audio.announcer.hush()

    def _on_goal(self, event: GoalEvent) -> None:
        """The main objective is announced together with the end of the mission."""
        if not event.objective.is_main and not (self.battle.is_over and self.battle.seconds_to_end <= 0):
            self.app.audio.announcer.say(DONE if event.objective.state is State.DONE else MISSED)

    def _on_hit(self, event: HitEvent) -> None:
        if event.target.is_player:
            self._camera.shake(0.35)

    def _on_shot(self, event: ShotEvent) -> None:
        if event.shooter.is_player:
            self._camera.shake(0.05 if event.is_cannon else 0.02)

    def handle(self, event: pygame.event.Event) -> None:
        pilot = self.battle.player.pilot
        if event.type == pygame.WINDOWFOCUSLOST:
            self._pause()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._pause()
            elif event.key == pygame.K_t:
                self._hud.next_target()
            elif event.key == pygame.K_v:
                self.app.log.view = self._camera.next_view()
                if self.app.log.view == "cockpit":
                    self._tell(self.app.pads.hint("Cockpit: turn your head with Q and E, R looks up, C looks down", "Cockpit: turn your head with the right stick"))
            elif event.key == pygame.K_g:
                self._go_home()
            elif event.key == pygame.K_n and self.battle.player.is_flying:
                self.app.scenes.push(MapScene(self.app, self.battle, self._hud.map, self._hud.SEES))
            elif event.key == pygame.K_f:
                self.app.log.is_easy = pilot.is_easy = not pilot.is_easy
                self.battle.events.emit(MessageEvent("Easy flying: the aircraft keeps itself upright" if pilot.is_easy else "Full control: roll left and right, pull back to climb"))
            elif event.key == pygame.K_o:
                if self._since_toggle > 0.35:    # a button that is held down repeats
                    self.app.log.shows_goals = self._hud.goals.toggle()
                self._since_toggle = 0.0
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._leave()
            elif event.key == pygame.K_i:
                self.app.log.is_inverted = not self.app.log.is_inverted
                self.battle.events.emit(MessageEvent("Up and down swapped" if self.app.log.is_inverted else "Up and down as usual"))

    def _tell(self, text: str) -> None:
        """Show a message, but not across the banner at the start."""
        if self._has_called:
            self.battle.events.emit(MessageEvent(text))
        else:
            self._later = [MessageEvent(text)]

    def _go_home(self) -> None:
        battle = self.battle
        if not battle.player.is_flying or battle.is_over:
            return
        if not battle.handicap.can_rearm:
            self._tell("No rearming with the handicap Ace")
        elif not battle.go_home():
            self._tell("You are on your way home already")

    def _on_ammunition(self, event: AmmoEvent) -> None:
        line = AMMUNITION[self.mission.load[0] if event.what == "load" else event.what]
        self.app.audio.announcer.say(line)
        way_out = f"  {self._hud.keys['home']}: fly home to rearm" if self.battle.can_go_home else ""
        self.battle.events.emit(MessageEvent(line + way_out, False))

    def _pass_time(self, dt: float) -> None:
        """Quicker while the player is at home, in steps that are not too coarse."""
        left = dt * self.HURRY if self.battle.player.is_away else dt
        while left > 1e-6 and not self.battle.is_finished:
            step = min(left, 1 / 30) if self.battle.player.is_away else left
            self.battle.update(step)
            left -= step

    def _pause(self) -> None:
        self.app.scenes.push(PauseScene(self.app, self))

    def update(self, dt: float) -> None:
        self._read_devices(dt)
        names = self.app.pads.names
        self._hud.keys = {"goals": "Left", "load": names["LT"], "leave": "Down", "home": "Up", "map": "Right"} if self.app.pads.in_use else {"goals": "O", "load": "B", "leave": "Enter", "home": "G", "map": "N"}
        self._pass_time(dt)
        is_back = self._was_away and self.battle.player.is_flying
        self._was_away = self.battle.player.is_away
        if is_back:
            self._tell("Back in the fight with a fresh aircraft")
            self.app.audio.announcer.say(WELCOME)
        if is_back or self.battle.player is not self._flown:    # or took over another aircraft
            self._flown = self.battle.player
            view = self._camera.view
            self._camera = Camera(self.battle)
            self._camera.view = view
        self._intro -= dt
        self._since_toggle += dt
        self._since_launch += dt
        if self._intro <= 0 and not self._has_called:
            self._has_called = True
            for event in (*self._later, MessageEvent(self.mission.call)):
                self.battle.events.emit(event)
        self._hud.update(dt)
        self._camera.update(dt, self._hud.target if self._looks else None)
        self._world.update(dt, self._camera.eye.place)
        self.app.audio.update(dt)
        if self.battle.is_over and not self._has_cheered:
            self._has_cheered = True
            has_won = self.battle.result is Result.WON
            self.app.audio.play(Cue.WON if has_won else Cue.LOST)
            self.app.audio.announcer.say(ACCOMPLISHED if has_won else FAILED)
            self._ended = 0.0
        self._ended += dt
        if self.battle.is_finished:
            from .result import ResultScene
            battle = self.battle
            stars = 1 + sum(o.state is State.DONE for o in battle.objectives[1:]) if battle.result is Result.WON else 0
            is_new = self.app.log.note(self.mission, stars, battle.kills, HANDICAPS.index(battle.handicap))
            self.app.scenes.reset(ResultScene(self.app, battle, self.plane, stars, is_new))
            if is_new:
                self.app.audio.announcer.say(reward_line(self.mission))

    @property
    def _looks(self) -> bool:
        return pygame.key.get_pressed()[pygame.K_TAB] or self.app.pads.is_down(Y)

    def _read_devices(self, dt: float) -> None:
        keys, pads, pilot = pygame.key.get_pressed(), self.app.pads, self.battle.player.pilot
        controls = pilot.controls
        across = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT] + pads.stick(pygame.CONTROLLER_AXIS_LEFTX)
        upwards = keys[pygame.K_UP] - keys[pygame.K_DOWN] - pads.stick(pygame.CONTROLLER_AXIS_LEFTY)
        if self.app.log.is_inverted:
            upwards = -upwards
        across, upwards = max(-1.0, min(1.0, across)), max(-1.0, min(1.0, upwards))
        if pilot.is_easy:
            pilot.turn, pilot.climb, pilot.target = across, upwards, self._hud.target
        else:
            controls.pitch, controls.roll = upwards, across
            controls.yaw = keys[pygame.K_d] - keys[pygame.K_a] + (0 if self._camera.is_in_cockpit else pads.stick(pygame.CONTROLLER_AXIS_RIGHTX))
        aside = keys[pygame.K_e] - keys[pygame.K_q] + pads.stick(pygame.CONTROLLER_AXIS_RIGHTX)
        up = keys[pygame.K_r] - keys[pygame.K_c] - pads.stick(pygame.CONTROLLER_AXIS_RIGHTY)
        self._camera.turn_head(max(-1.0, min(1.0, aside)), max(-1.0, min(1.0, up)))
        power = keys[pygame.K_w] - keys[pygame.K_s] + pads.is_down(RB) - pads.is_down(LB)
        pilot.throttle = max(0.0, min(1.0, pilot.throttle + power * dt * 0.8))
        controls.fire = bool(keys[pygame.K_SPACE] or keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL] or pads.is_down(A) or pads.axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT) > 0.4)
        if (keys[pygame.K_b] or pads.axis(pygame.CONTROLLER_AXIS_TRIGGERLEFT) > 0.4) and self._since_launch > 0.4 and self.battle.player.is_flying:
            self._since_launch = 0.0
            self.battle.launch(self.battle.player)

    def draw(self, target: pygame.Surface) -> None:
        eye = self._camera.eye
        player, sits_inside = self.battle.player, self._camera.is_in_cockpit
        self._world.draw(eye, player if (self._camera.is_in_nose or sits_inside) and player.is_flying else None)
        if sits_inside:
            self._world.draw_cockpit(eye)
        self._hud.draw(target, eye, self._looks, self._world.cloud_at(eye.place), sits_inside)
        if self.battle.player.is_away and not self.battle.is_over:
            self._draw_rearming(target)
        elif self._intro > 0 and not self.battle.is_over:
            self._draw_intro(target)
        if self.battle.is_over and (self._ended < 6 or not self.battle.has_extra_time):
            text = {Result.WON: "Mission accomplished", Result.LOST: "Mission failed", Result.DOWN: "Your squadron is out of aircraft"}[self.battle.result]
            image = headline(text, 60)
            target.blit(image, image.get_rect(center=(640, 212)))

    def _draw_rearming(self, target: pygame.Surface) -> None:
        battle = self.battle
        draw_panel(target, Rect(390, 250, 500, 210), 235)
        image = headline("Rearming", 50)
        target.blit(image, image.get_rect(center=(640, 292)))
        draw_text(target, "Your ground crew loads the guns and repairs the aircraft.", (640, 340), 18, INK, "center")
        pygame.draw.rect(target, (12, 15, 20), (430, 366, 420, 14), border_radius=7)
        share = 1 - battle.away / battle.TURNAROUND
        pygame.draw.rect(target, GOLD, (430, 366, max(14, int(420 * share)), 14), border_radius=7)
        if not battle.lives:    # in the flight school
            return
        draw_text(target, "Meanwhile the battle goes on:", (640, 404), 16, MUTED, "center")
        goal = battle.main
        draw_text(target, f"{goal.goal.text}: {goal.progress}", (640, 430), 17, GOLD, "center", bold=True)

    def _draw_intro(self, target: pygame.Surface) -> None:
        """Mission 1 - Start, with the official name."""
        mission, age = self.mission, self.INTRO - self._intro
        fade = min(1.0, age * 4, self._intro * 2)
        image = pygame.Surface((900, 190), pygame.SRCALPHA)
        number = headline(f"Mission {mission.number} – Start!", 64)
        image.blit(number, number.get_rect(midtop=(450, 0)))
        draw_text(image, mission.title, (450, 84), 30, INK, "midtop", bold=True, italic=True, shadow=True)
        draw_text(image, mission.goal.text, (450, 124), 20, GOLD, "midtop", bold=True, shadow=True)
        load = {"bomb": ("B: bomb     ", "{LT}: bomb     "), "rocket": ("B: rocket     ", "{LT}: rocket     ")}.get(mission.load[0], ("", ""))
        hint = self.app.pads.hint(f"Arrow keys: steer     Space: fire     {load[0]}O: objectives", f"Left stick: steer     {{RT}}: fire     {load[1]}D-pad left: objectives")
        draw_text(image, hint, (450, 158), 17, INK, "midtop", shadow=True)
        image.set_alpha(int(255 * fade))
        target.blit(image, (190, 130 - (1 - min(1.0, age * 4)) * 30))


class PauseScene(Scene):
    is_overlay = True
    KEYS = (("Left / Right", "bank and turn"), ("Up / Down", "nose up and down"), ("Space or Ctrl", "fire"), ("W / S", "throttle"), ("Tab, held", "look at the target"),
            ("T", "next target"), ("B", "drop a bomb or fire a rocket"), ("G", "fly home to rearm"), ("N", "map"), ("O", "show or hide the objectives"), ("V", "from behind, cockpit or nose"), ("Q E R C", "turn your head in the cockpit"), ("F", "easy flying or full control"), ("I", "swap up and down"), ("M / F11", "sound / full screen"))
    PADS = (("Left stick", "steer"), ("{RT} or {A}", "fire"), ("{LB} / {RB}", "throttle"), ("{Y}, held", "look at the target"), ("{X}", "next target"), ("{LT}", "drop a bomb or fire a rocket"), ("D-pad up", "fly home to rearm"), ("D-pad right", "map"), ("D-pad left", "show or hide the objectives"),
            ("{B}", "from behind, cockpit or nose"), ("Right stick", "turn your head in the cockpit"), ("{BACK}", "easy flying or full control"))

    def __init__(self, app, flight: FlyScene) -> None:
        super().__init__(app)
        self._flight = flight
        self.choice = 0
        app.audio.silence()

    @property
    def ROWS(self) -> tuple[str, ...]:
        return "Fly on", "Start again", self._flight.BACK_TEXT

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.app.scenes.pop()
            elif event.key in (pygame.K_UP, pygame.K_DOWN):
                self.choice = (self.choice + (1 if event.key == pygame.K_DOWN else -1)) % len(self.ROWS)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._go()

    def _go(self) -> None:
        if self.choice == 0:
            self.app.scenes.pop()
        elif self.choice == 1:
            self.app.scenes.reset(self._flight.restart())
        else:
            self.app.scenes.reset(self._flight.way_back())

    @staticmethod
    def _row(index: int) -> Rect:
        return Rect(150, 250 + index * 62, 380, 50)

    def draw(self, target: pygame.Surface) -> None:
        target.fill((10, 16, 28, 150))
        draw_panel(target, Rect(110, 120, 1060, 480), 235)
        image = headline("Paused", 56)
        target.blit(image, (144, 146))
        for i, text in enumerate(self.ROWS):
            rect = self._row(i)
            draw_panel(target, rect, 255)
            if i == self.choice:
                pygame.draw.rect(target, GOLD, rect, 3, border_radius=10)
            draw_text(target, text, (rect.x + 20, rect.centery), 22, INK if i == self.choice else MUTED, "midleft", bold=True)
        pads = self.app.pads
        for i, (key, what) in enumerate(self.PADS if pads.in_use else self.KEYS):
            y = 134 + i * 30
            draw_text(target, key.format(**pads.names), (790, y), 18, GOLD, "topright", bold=True)
            draw_text(target, what, (814, y), 18, INK)
