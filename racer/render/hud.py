from __future__ import annotations

from abc import ABC, abstractmethod

import pygame
from pygame import Rect, Surface

from ..events import CountdownEvent, LapCompletedEvent
from ..race import RacePhase, RaceSession
from .icons import draw_icon
from .ui import ACCENT, INK, MUTED, TrackMap, draw_panel, draw_text, format_time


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
        place = next(s.position for s in session.standings() if s.car is session.player)
        lap = min(tracker.laps_completed + 1, session.config.laps)
        draw_panel(target, Rect(16, 16, 236, 156))
        draw_text(target, f"P{place}", (32, 24), 48, bold=True)
        draw_text(target, f"of {len(session.cars)}", (108, 50), 20, MUTED)
        draw_text(target, f"Lap {lap}/{session.config.laps}", (236, 50), 20, anchor="topright")
        now = tracker.finish_time if tracker.finished else session.time
        rows = (("Time", format_time(now)), ("Last", format_time(tracker.last_lap)),
                ("Best", format_time(tracker.best_lap)))
        for i, (label, value) in enumerate(rows):
            y = 88 + i * 25
            draw_text(target, label, (32, y), 18, MUTED)
            draw_text(target, value, (236, y), 18, anchor="topright")


class StandingsWidget(HudWidget):
    def draw(self, target: Surface) -> None:
        standings = self.session.standings()
        width = 236 if self.session.config.mode.has_power_ups else 190
        rect = Rect(target.get_width() - width - 16, 16, width, 18 + 25 * len(standings))
        draw_panel(target, rect)
        for i, standing in enumerate(standings):
            y = rect.y + 9 + i * 25
            color = INK if standing.car is self.session.player else MUTED
            draw_text(target, str(standing.position), (rect.x + 14, y), 18, color)
            pygame.draw.rect(target, standing.car.color, (rect.x + 38, y + 5, 14, 12), border_radius=3)
            draw_text(target, standing.car.name, (rect.x + 62, y), 18, color)
            for slot, power_up in enumerate(standing.car.setup.loadout.power_ups):
                draw_icon(target, power_up, Rect(rect.right - 74 + slot * 22, y + 1, 19, 19))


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


class MinimapWidget(HudWidget):
    def __init__(self, session: RaceSession, screen: tuple[int, int]) -> None:
        super().__init__(session)
        self._map = TrackMap(session.track, Rect(16, screen[1] - 196, 240, 180), 4)

    def draw(self, target: Surface) -> None:
        draw_panel(target, self._map.rect, 160)
        self._map.draw(target)
        for car in self.session.cars:       # the player is last, so always on top
            radius = 6 if car is self.session.player else 4
            pygame.draw.circle(target, (12, 14, 18), self._map.locate(car.position), radius + 2)
            pygame.draw.circle(target, car.color, self._map.locate(car.position), radius)


class MessageWidget(HudWidget):
    """Countdown, lap times and warnings."""

    def __init__(self, session: RaceSession) -> None:
        super().__init__(session)
        self._text = ""
        self._time_left = 0.0
        self._size = 44
        session.events.subscribe(CountdownEvent, self._on_countdown)
        session.events.subscribe(LapCompletedEvent, self._on_lap)

    def _show(self, text: str, seconds: float, size: int) -> None:
        self._text, self._time_left, self._size = text, seconds, size

    def _on_countdown(self, event: CountdownEvent) -> None:
        self._show(str(event.remaining) if event.remaining else "Go!", 1.0, 120)

    def _on_lap(self, event: LapCompletedEvent) -> None:
        if event.car is self.session.player:
            suffix = "  best lap" if event.is_best and self.session.player_tracker.laps_completed > 1 else ""
            self._show(format_time(event.lap_time) + suffix, 2.5, 44)

    def update(self, dt: float) -> None:
        self._time_left -= dt

    def draw(self, target: Surface) -> None:
        middle = target.get_width() // 2
        if self._time_left > 0 and self.session.phase is not RacePhase.FINISHED:
            draw_text(target, self._text, (middle + 3, 183), self._size, (12, 14, 18), "center", True)
            draw_text(target, self._text, (middle, 180), self._size, INK, "center", True)
        warning = self._warning()
        if warning:
            draw_panel(target, Rect(middle - 230, 70, 460, 44), 220)
            draw_text(target, warning, (middle, 92), 22, INK, "center")

    def _warning(self) -> str | None:
        if self.session.phase is not RacePhase.RACING:
            return None
        tracker = self.session.player_tracker
        if tracker.wrong_way_time > 0.8:
            return "Wrong way"
        if tracker.missed_checkpoint:
            return "Missed a checkpoint. Press R to go back"
        return None


class Hud:
    def __init__(self, session: RaceSession, screen: tuple[int, int]) -> None:
        self._widgets: list[HudWidget] = [
            RaceInfoWidget(session), StandingsWidget(session), SpeedometerWidget(session),
            MinimapWidget(session, screen), MessageWidget(session),
        ]

    def update(self, dt: float) -> None:
        for widget in self._widgets:
            widget.update(dt)

    def draw(self, target: Surface) -> None:
        for widget in self._widgets:
            widget.draw(target)
