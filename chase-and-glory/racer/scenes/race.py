from __future__ import annotations

import pygame
from pygame import Rect, Surface

from ..gamepad import A, B, BACK, START, X, Y, PlayerController
from ..music import Track as Music
from ..events import CarFinishedEvent, EventBus
from ..entities import AIController
from ..entities.status import Cruising
from ..race import RaceConfig, RaceSession
from ..race.rules import format_time
from ..audio import Cue
from ..render.art import Finisher, FinishArt, Illustration, PodiumArt
from ..render.hud import Hud
from ..render.portraits import HelmetStyle, avatar_helmet, draw_portrait
from ..profiles import Payout
from ..render.icons import draw_money
from ..render.ui import ACCENT, GAIN, INK, MUTED, draw_panel, draw_text, fitting_size
from ..view3d.action import ActionCamera
from ..view3d.world import WorldView
from ..track import Track
from .base import Scene


class RaceScene(Scene):
    """Connects simulation, view, HUD and sound, and runs physics at a fixed rate."""

    STEP = 1 / 120
    cues = {}
    pad_keys = {START: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE, Y: pygame.K_r, A: pygame.K_RETURN}

    def __init__(self, app, config: RaceConfig, track: Track) -> None:
        super().__init__(app)
        self.config = config
        self.track = track
        self.session = RaceSession(config, track, PlayerController(app.pads), EventBus(),
                                   records=app.profile.records, wallet=app.profile.wallet)
        self.payout: Payout | None = None
        self.music = Music.ENDURANCE if config.mode.has_pit_lane else Music.RACE
        self._world = WorldView(self.session, app.stage, app.display.title)
        self._hud = Hud(self.session, app.display.size, app.pads.hint)
        self._accumulator = 0.0
        self._cruise: Cruising | None = None
        self.session.events.subscribe(CarFinishedEvent, self._on_finish)
        app.audio.attach(self.session.events, self.session.player)

    @property
    def _alpha(self) -> float:
        return self._accumulator / self.STEP

    def _on_finish(self, event: CarFinishedEvent) -> None:
        if event.car is self.session.player:
            self.payout = self.app.profile.settle(self.session)
            self.app.save()
            self.app.scenes.push(ResultsScene(self.app, self))

    def restart(self) -> None:
        self.app.router.start_race(self.config, self.track, with_intro=False)

    def leave(self) -> None:
        self.app.router.show_setup(self.config, track=self.track)

    def on_exit(self) -> None:
        self.app.audio.silence()
        self.app.save()    # coins and repairs count even if the race is abandoned

    def handle(self, event: pygame.event.Event) -> None:
        if event.type in (pygame.WINDOWFOCUSLOST, pygame.CONTROLLERDEVICEREMOVED):
            self._pause()
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                self._pause()
            elif event.key == pygame.K_r:
                self.session.recover(self.session.player)
            elif event.key == pygame.K_m:
                self.app.audio.toggle_mute()
            elif event.key == pygame.K_RETURN and self._action:
                self._action.skip()

    def _pause(self) -> None:
        self.app.audio.silence()
        self.app.scenes.push(PauseScene(self.app, self))

    @property
    def _action(self) -> ActionCamera | None:
        return self._world.action

    @property
    def _is_replaying(self) -> bool:
        return self._action is not None and self._action.is_active

    def _stand_in(self) -> None:
        """An autopilot drives for as long as the player cannot see the road."""
        player = self.session.player
        if self._is_replaying and not self._cruise and not player.is_frozen:
            self._cruise = Cruising(AIController(0.92))
            player.drop_other_drivers(self._cruise)
            player.add_status(self._cruise)
        elif not self._is_replaying and self._cruise:
            self._cruise.remaining = 0.0
            self._cruise = None

    def update(self, dt: float) -> None:
        self._hud.update(dt)    # announcements keep to the clock on the wall
        if self._action:
            self._action.update(dt)
            self._stand_in()
            dt *= self._action.pace
        self._accumulator += dt
        while self._accumulator >= self.STEP:
            self.session.step(self.STEP)
            self._accumulator -= self.STEP
        self._world.looks_back = pygame.key.get_pressed()[pygame.K_c] or self.app.pads.is_down(X)
        self._world.update(dt, self._alpha)
        if self._is_replaying:
            self._hud.hush()
            self.app.audio.silence()    # only the crash itself can be heard
        else:
            self.app.audio.update(self.session.player)

    def draw(self, target: Surface) -> None:
        if self._is_replaying:
            self._world.draw(self._alpha, self._action.eye(), is_scene=True)
            self._action.draw(target, self.app.pads.hint("Enter to skip", "{A} to skip"))
            return
        self._world.draw(self._alpha)
        self._world.draw_rush(target)
        self._hud.draw(target)
        if self._action:
            self._action.draw_card(target)

    def draw_flight(self, t: float) -> None:
        """The world without displays, with the camera on its way around the car."""
        self._world.draw(1, self._world.flight(t))


class RaceOverlay(Scene):
    """Shared behaviour of the panels shown on top of a race."""

    is_overlay = True
    music = None
    pad_keys = {X: pygame.K_n, BACK: pygame.K_q}    # not Y, which puts the car back on the track while driving

    def __init__(self, app, race: RaceScene) -> None:
        super().__init__(app)
        self.race = race

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_m:
                self.app.audio.toggle_mute()
            elif event.key == pygame.K_n:
                self.race.restart()
            elif event.key == pygame.K_q:
                self.race.leave()


class PauseScene(RaceOverlay):
    pad_keys = {**RaceOverlay.pad_keys, **dict.fromkeys((A, B, START), pygame.K_ESCAPE)}

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_RETURN):
            self.app.scenes.pop()
        else:
            super().handle(event)

    def draw(self, target: Surface) -> None:
        rect = Rect(0, 0, 480, 420)
        rect.center = target.get_rect().center
        draw_panel(target, rect, 235)
        draw_text(target, "Paused", (rect.centerx, rect.y + 48), 44, anchor="center", bold=True)
        sound = self.app.audio.settings
        hint = self.app.pads.hint
        rows = ((hint("Esc", "{A}"), "Continue"), (hint("N", "{X}"), "Restart race"), (hint("Q", "{BACK}"), "Back to menu"),
                (hint("Arrows / WASD", "Stick, {RT}, {LT}"), "Drive"), (hint("Space", "{A} or {RB}"), "Handbrake"),
                (hint("R", "{Y}"), "Back to last checkpoint"), (hint("C", "{X}"), "Look back"), ("M", "Mute everything"),
                ("F9", f"Music {'on' if sound.music else 'off'}"), ("F10", f"Effects {'on' if sound.effects else 'off'}"))
        for i, (key, action) in enumerate(rows):
            y = rect.y + 98 + i * 30
            draw_text(target, key, (rect.x + 40, y), 20, MUTED)
            draw_text(target, action, (rect.x + 210, y), 20)


class IntroScene(RaceOverlay):
    """The camera flies around the player's car on the grid. The race waits underneath."""

    is_overlay = False
    LENGTH = 4.5
    cues = {pygame.K_RETURN: Cue.CONFIRM}
    pad_keys = {A: pygame.K_RETURN, START: pygame.K_RETURN, B: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}

    def __init__(self, app, race: RaceScene) -> None:
        super().__init__(app, race)
        self._age = 0.0

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.app.scenes.pop()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.race.leave()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            super().handle(event)

    def update(self, dt: float) -> None:
        self._age += dt
        if self._age > self.LENGTH:
            self.app.scenes.pop()

    def draw(self, target: Surface) -> None:
        self.race.draw_flight(min(1.0, self._age / self.LENGTH))
        session, config = self.race.session, self.race.config
        profile, rivals = self.app.profile, len(session.cars) - 1
        plate = Rect(24, 596, 412, 100)
        draw_panel(target, plate, 225)
        draw_portrait(target, profile.avatar, profile.photo, Rect(plate.x + 12, plate.y + 12, 76, 76))
        name, room = session.player.name, plate.w - 122
        draw_text(target, name, (plate.x + 106, plate.y + 34), fitting_size(name, 34, room, True), anchor="midleft", bold=True)
        details = [config.mode.label]
        if config.mode.uses_laps:
            details.append(f"{config.laps} lap{'' if config.laps == 1 else 's'}")
        if rivals:
            details.append(f"against {rivals} rival{'' if rivals == 1 else 's'}")
        summary = ", ".join(details)
        draw_text(target, summary, (plate.x + 106, plate.y + 70), fitting_size(summary, 20, room), MUTED, "midleft")
        draw_panel(target, Rect(1086, 650, 170, 46), 225)
        draw_text(target, self.app.pads.hint("Enter to start", "{A} to start"), (1171, 673), 20, anchor="center")


class ResultsScene(RaceOverlay):
    """Podium for the first three and for records, otherwise the car on the finish line."""

    is_overlay = False
    freezes_below = False    # the others keep racing for their places

    def __init__(self, app, race: RaceScene) -> None:
        super().__init__(app, race)
        self._art = self._choose_art().paint()

    def _choose_art(self) -> Illustration:
        session = self.race.session
        player = session.player
        cars = [standing.car for standing in session.standings()[:3]]
        if len(session.cars) > 1 and player in cars or session.rules.is_record:
            mine = avatar_helmet(self.app.profile.avatar)
            return PodiumArt([Finisher(car.name, car.color, mine if car is player else HelmetStyle(car.color)) for car in cars])
        return FinishArt(self.race.track.theme, player.color)

    def draw(self, target: Surface) -> None:
        session, payout = self.race.session, self.race.payout
        standings, rules = session.standings(), session.rules
        target.blit(self._art, (0, 0))
        rect = Rect(0, 0, 620, 252 + 32 * len(standings) + 25 * len(payout.lines))
        rect.midright = (1256, target.get_height() // 2)
        draw_panel(target, rect, 232)
        profile, verdict = self.app.profile, rules.verdict(session)
        draw_portrait(target, profile.avatar, profile.photo, Rect(rect.x + 24, rect.y + 20, 64, 64))
        draw_text(target, verdict, (rect.x + 106, rect.y + 52), fitting_size(verdict, 40, rect.w - 130, True), anchor="midleft", bold=True)
        columns = (rect.x + 30, rect.x + 78, rect.x + 440, rect.right - 30)
        draw_text(target, "Result", (columns[2], rect.y + 98), 18, MUTED, "topright")
        draw_text(target, "Best lap", (columns[3], rect.y + 98), 18, MUTED, "topright")
        for i, standing in enumerate(standings):
            y = rect.y + 124 + i * 32
            is_player = standing.car is session.player
            color = INK if is_player else MUTED
            tracker = standing.tracker
            draw_text(target, str(standing.position), (columns[0], y), 21, color)
            pygame.draw.rect(target, standing.car.color, (columns[1] - 24, y + 6, 14, 14), border_radius=3)
            result = draw_text(target, rules.result(standing), (columns[2], y), 21, color, "topright")
            name, middle = standing.car.name, y + result.h // 2
            size = fitting_size(name, 21, result.x - columns[1] - 12, is_player)
            draw_text(target, name, (columns[1], middle), size, color, "midleft", is_player)
            draw_text(target, format_time(tracker.best_lap), (columns[3], y), 21, color, "topright")
        self._draw_payout(target, payout, Rect(rect.x + 30, rect.y + 138 + 32 * len(standings), rect.w - 60, 0))
        draw_text(target, self.app.pads.hint("N to race again, Q for the menu", "{X} to race again, {BACK} for the menu"), (rect.centerx, rect.bottom - 24), 19, MUTED, "center")

    @staticmethod
    def _draw_payout(target: Surface, payout: Payout, area: Rect) -> None:
        pygame.draw.line(target, (74, 80, 92), area.topleft, area.topright, 2)
        for i, (label, amount) in enumerate(payout.lines):
            y = area.y + 24 + i * 25
            draw_text(target, label, (area.x, y), 19, MUTED, "midleft")
            draw_money(target, amount, (area.right, y), 19, ACCENT if amount.total < 0 else INK)
        y = area.y + 30 + len(payout.lines) * 25
        draw_text(target, "Total", (area.x, y), 22, INK, "midleft", True)
        draw_money(target, payout.total, (area.right, y), 22, ACCENT if payout.total.total < 0 else GAIN)
