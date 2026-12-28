from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

import pygame
from pygame import Rect, Surface

from ..events import (CarEliminatedEvent, CoinCollectedEvent, CountdownEvent, HazardHitEvent,
                      LapCompletedEvent, PartWornEvent, PowerUpUsedEvent, RepairEndedEvent, TakedownEvent, TimeBonusEvent)
from ..race import RacePhase, RaceSession
from ..race.rules import format_time
from .car_diagram import CarDiagram
from .icons import draw_icon, draw_money
from .ui import ACCENT, INK, MUTED, TrackMap, draw_panel, draw_text, fitting_size, text_width


Hint = Callable[[str, str], str]    # picks the text for the keyboard or for the gamepad


def keyboard_hint(keyboard: str, pad: str) -> str:
    return keyboard


class HudWidget(ABC):
    """One self-contained piece of the heads-up display."""

    def __init__(self, session: RaceSession) -> None:
        self.session = session

    def update(self, dt: float) -> None:
        pass

    @abstractmethod
    def draw(self, target: Surface) -> None: ...


class RaceInfoWidget(HudWidget):
    def draw(self, target: Surface) -> None:
        session, tracker = self.session, self.session.player_tracker
        headline = session.rules.headline(session)
        draw_panel(target, Rect(16, 16, 236, 156))
        if len(session.cars) == 1:
            draw_text(target, headline, (32, 32), 36, bold=True)
        else:
            draw_text(target, f"P{session.player_place}", (32, 24), 48, bold=True)
            draw_text(target, f"of {len(session.cars)}", (108, 50), 20, MUTED)
            draw_text(target, headline, (236, 50), 20, anchor="topright")
        now = tracker.finish_time if tracker.finished else session.time
        rows = (("Time", format_time(now)), ("Last", format_time(tracker.last_lap)),
                ("Best", format_time(session.rules.best_lap(session))))
        for i, (label, value) in enumerate(rows):
            y = 88 + i * 25
            draw_text(target, label, (32, y), 18, MUTED)
            draw_text(target, value, (236, y), 18, anchor="topright")


class WalletWidget(HudWidget):
    """The player's money; it lights up when a coin comes in."""

    FLASH = 0.5

    def __init__(self, session: RaceSession) -> None:
        super().__init__(session)
        self._flash = 0.0
        session.events.subscribe(CoinCollectedEvent, self._on_coin)

    def _on_coin(self, event: CoinCollectedEvent) -> None:
        self._flash = self.FLASH

    def update(self, dt: float) -> None:
        self._flash = max(0.0, self._flash - dt)

    def draw(self, target: Surface) -> None:
        if self.session.wallet is None:
            return
        rect = Rect(16, 180, 236, 38)
        draw_panel(target, rect)
        draw_text(target, "Money", (rect.x + 16, rect.centery), 18, MUTED, "midleft")
        color = (255, 214, 72) if self._flash else INK
        draw_money(target, self.session.wallet.balance, (rect.right - 16, rect.centery), 20, color)


class StandingsWidget(HudWidget):
    def draw(self, target: Surface) -> None:
        standings = self.session.standings()
        if len(standings) == 1:
            return
        icons = 74 if self.session.config.mode.has_permanent_power_ups else 0
        names = max(100, *(text_width(standing.car.name, 18) for standing in standings))
        tallies = [self.session.rules.tally(standing.car) for standing in standings]
        icons += max((text_width(tally, 18) + 8 for tally in tallies if tally), default=0)
        width = 62 + names + 16 + icons
        rect = Rect(target.get_width() - width - 16, 16, width, 18 + 25 * len(standings))
        draw_panel(target, rect)
        for i, standing in enumerate(standings):
            y = rect.y + 9 + i * 25
            color = (INK if standing.car is self.session.player else (98, 104, 114) if standing.tracker.is_out
                     else MUTED)
            draw_text(target, str(standing.position), (rect.x + 14, y), 18, color)
            pygame.draw.rect(target, standing.car.color, (rect.x + 38, y + 5, 14, 12), border_radius=3)
            draw_text(target, standing.car.name, (rect.x + 62, y), 18, color)
            if tallies[i]:
                draw_text(target, tallies[i], (rect.right - 14, y), 18, color, "topright")
            for slot, power_up in enumerate(standing.car.setup.loadout.power_ups):
                draw_icon(target, power_up.icon, Rect(rect.right - 74 + slot * 22, y + 1, 19, 19))


class SpeedometerWidget(HudWidget):
    TO_KMH = 0.42

    def draw(self, target: Surface) -> None:
        car = self.session.player
        rect = Rect(target.get_width() - 206, target.get_height() - 102, 190, 86)
        draw_panel(target, rect)
        draw_text(target, f"{car.speed * self.TO_KMH:.0f}", (rect.right - 68, rect.y + 8), 46,
                  anchor="topright", bold=True)
        draw_text(target, "km/h", (rect.right - 14, rect.y + 34), 18, MUTED, anchor="topright")
        bar = Rect(rect.x + 14, rect.bottom - 20, rect.w - 28, 8)
        pygame.draw.rect(target, (64, 70, 80), bar, border_radius=4)
        bar.w = int(bar.w * min(1.0, car.speed / car.spec.max_speed))
        pygame.draw.rect(target, ACCENT, bar, border_radius=4)


class ConditionWidget(HudWidget):
    """The car diagram, in modes where parts wear out."""

    def __init__(self, session: RaceSession) -> None:
        super().__init__(session)
        self._diagram = CarDiagram()

    def draw(self, target: Surface) -> None:
        condition = self.session.player.condition
        if condition:
            width, height = self._diagram.SIZE
            self._diagram.draw(target, (target.get_width() - width - 16, target.get_height() - 114 - height), condition)


class ClockWidget(HudWidget):
    """The big countdown of modes that have one; it turns red when time is short."""

    HURRY = 5.0

    def draw(self, target: Surface) -> None:
        left = self.session.rules.countdown()
        if left is not None and self.session.phase is RacePhase.RACING:
            rect = Rect(target.get_width() // 2 - 70, 10, 140, 54)
            draw_panel(target, rect, 220)
            draw_text(target, f"{left:.1f}", rect.center, 38, ACCENT if left < self.HURRY else INK, "center", True)


class StatusWidget(HudWidget):
    """Time left on whatever is affecting the player's car."""

    def draw(self, target: Surface) -> None:
        for i, status in enumerate(self.session.player.statuses):
            rect = Rect(0, 0, 264, 38)
            rect.midbottom = (target.get_width() // 2, target.get_height() - 20 - i * 46)
            draw_panel(target, rect, 210)
            draw_text(target, status.label, (rect.x + 14, rect.centery), 18, INK, "midleft")
            bar = Rect(rect.right - 104, rect.centery - 4, 90, 8)
            pygame.draw.rect(target, (64, 70, 80), bar, border_radius=4)
            bar.w = int(bar.w * status.fraction_left)
            pygame.draw.rect(target, status.color, bar, border_radius=4)


class MinimapWidget(HudWidget):
    def __init__(self, session: RaceSession, screen: tuple[int, int]) -> None:
        super().__init__(session)
        self._map = TrackMap(session.track, Rect(16, screen[1] - 196, 240, 180), 4)

    def draw(self, target: Surface) -> None:
        draw_panel(target, self._map.rect, 160)
        self._map.draw(target)
        for coin in self.session.coins:
            if coin.is_gold:
                pygame.draw.circle(target, (250, 196, 52), self._map.locate(coin.position), 3)
        for pickup in self.session.pickups:
            pygame.draw.circle(target, pickup.power_up.color, self._map.locate(pickup.position), 3)
        for car in (car for car in self.session.cars if car.opacity):       # the player is last, so always on top
            radius = 6 if car is self.session.player else 4
            pygame.draw.circle(target, (12, 14, 18), self._map.locate(car.position), radius + 2)
            pygame.draw.circle(target, car.color, self._map.locate(car.position), radius)


class MessageWidget(HudWidget):
    """Countdown, lap times, announcements and warnings."""

    SETTLING, PAUSE = 5.0, 8.0
    ROOM = 480    # between the panels on the left and on the right
    HEIGHT = 124  # above the start gantry and the cars ahead

    def __init__(self, session: RaceSession, hint: Hint = keyboard_hint) -> None:
        super().__init__(session)
        self._hint = hint
        self._text = ""
        self._time_left = 0.0
        self._size = 44
        self._was_leading = True      # the first moments after the start do not count
        self._quiet = self.SETTLING   # seconds until a change of lead is announced
        session.events.subscribe(CountdownEvent, self._on_countdown)
        session.events.subscribe(LapCompletedEvent, self._on_lap)
        session.events.subscribe(PowerUpUsedEvent, self._on_power_up)
        session.events.subscribe(CarEliminatedEvent, self._on_eliminated)
        session.events.subscribe(TimeBonusEvent, self._on_bonus)
        session.events.subscribe(TakedownEvent, self._on_takedown)
        session.events.subscribe(PartWornEvent, self._on_wear)
        session.events.subscribe(RepairEndedEvent, self._on_repair)
        session.events.subscribe(HazardHitEvent, self._on_hazard)

    def _show(self, text: str, seconds: float, size: int) -> None:
        self._text, self._time_left, self._size = text, seconds, size

    def hush(self) -> None:
        self._time_left = 0.0

    def _on_countdown(self, event: CountdownEvent) -> None:
        self._show(str(event.remaining) if event.remaining else "Go!", 1.0, 104)

    def _on_lap(self, event: LapCompletedEvent) -> None:
        if event.car is self.session.player:
            suffix = "  best lap" if event.is_best and self.session.player_tracker.laps_completed > 1 else ""
            if self.session.rules.is_final_lap(self.session):
                self._show(f"Final lap, {event.car.name}!", 2.5, 48)
            else:
                self._show(format_time(event.lap_time) + suffix, 2.5, 44)

    def _on_eliminated(self, event: CarEliminatedEvent) -> None:
        self._show(f"{event.car.name} is out", 2.0, 44)

    def _on_takedown(self, event: TakedownEvent) -> None:
        if event.striker is self.session.player:
            self._show(f"Takedown! {event.victim.name}", 2.0, 48)

    def _on_wear(self, event: PartWornEvent) -> None:
        if event.car is self.session.player:
            self._show(f"{event.part.label} {event.part.state.value}", 1.6, 40)

    def _on_repair(self, event: RepairEndedEvent) -> None:
        if event.car is not self.session.player or self.session.wallet is None:
            return
        if event.is_complete:
            self._show(f"Repaired for {event.cost}", 2.2, 36)
        else:
            self._show(f"Money ran out after {event.cost}" if event.cost else "No money for repairs", 2.2, 36)

    def _on_hazard(self, event: HazardHitEvent) -> None:
        if event.car is self.session.player:
            self._show("Shield held against the oil" if event.is_blocked else "Oil!", 1.2, 40)

    def _on_bonus(self, event: TimeBonusEvent) -> None:
        self._show(f"+{event.seconds:.1f} s", 0.9, 40)

    def _on_power_up(self, event: PowerUpUsedEvent) -> None:
        player = self.session.player
        if event.user is player:
            self._show(event.power_up.label, 1.0, 44)
        elif player in event.hit:
            self._show(f"{event.user.name}: {event.power_up.label}", 1.5, 40)
        elif player in event.blocked:
            self._show(f"Blocked {event.user.name}'s {event.power_up.label.lower()}", 1.5, 36)

    def update(self, dt: float) -> None:
        self._time_left -= dt
        self._announce_lead(dt)

    def _announce_lead(self, dt: float) -> None:
        session = self.session
        if session.phase is not RacePhase.RACING or len(session.cars) == 1:
            return
        self._quiet -= dt
        leads = session.player_place == 1
        if self._quiet <= 0 and self._time_left <= 0 and leads and not self._was_leading:
            self._show(f"{session.player.name} takes the lead!", 2.0, 44)
            self._quiet = self.PAUSE
        if self._quiet <= 0 or not leads:
            self._was_leading = leads

    def draw(self, target: Surface) -> None:
        middle = target.get_width() // 2
        if self._time_left > 0 and self.session.phase is not RacePhase.FINISHED:
            size = fitting_size(self._text, self._size, self.ROOM, True)
            draw_text(target, self._text, (middle + 3, self.HEIGHT + 3), size, (12, 14, 18), "center", True)
            draw_text(target, self._text, (middle, self.HEIGHT), size, INK, "center", True)
        warning = self._warning()
        if warning:
            draw_panel(target, Rect(middle - 230, 162, 460, 44), 220)
            draw_text(target, warning, (middle, 184), 22, INK, "center")

    def _warning(self) -> str | None:
        if self.session.phase is not RacePhase.RACING:
            return None
        tracker = self.session.player_tracker
        if tracker.wrong_way_time > 0.8:
            return "Wrong way"
        if tracker.missed_checkpoint:
            return f"Missed a checkpoint. Press {self._hint('R', '{Y}')} to go back"
        return self.session.rules.warning(self.session)


class Hud:
    def __init__(self, session: RaceSession, screen: tuple[int, int], hint: Hint = keyboard_hint) -> None:
        self._messages = MessageWidget(session, hint)
        self._widgets: list[HudWidget] = [
            RaceInfoWidget(session), WalletWidget(session), StandingsWidget(session), SpeedometerWidget(session),
            StatusWidget(session), ClockWidget(session), ConditionWidget(session),
            MinimapWidget(session, screen), self._messages,
        ]

    def hush(self) -> None:
        """Drop the current announcement."""
        self._messages.hush()

    def update(self, dt: float) -> None:
        for widget in self._widgets:
            widget.update(dt)

    def draw(self, target: Surface) -> None:
        for widget in self._widgets:
            widget.draw(target)
