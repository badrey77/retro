from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum, auto
from random import Random

from ..config import RaceConfig
from ..entities import AIController, Car, Controller
from ..events import CarFinishedEvent, CountdownEvent, EventBus, LapCompletedEvent
from ..track import Track
from .collisions import CollisionSystem
from .progress import LapTracker


class RacePhase(Enum):
    COUNTDOWN = auto()
    RACING = auto()
    FINISHED = auto()     # the player is done; the rest of the field keeps driving


@dataclass(frozen=True)
class Standing:
    position: int
    car: Car
    tracker: LapTracker


class RaceSession:
    """Rules and simulation of a single race. Knows nothing about drawing or sound."""

    COUNTDOWN = 3.0
    AI_RESCUE_AFTER = 7.0
    DRIVERS = (("Vega", (236, 180, 40)), ("Okoro", (52, 128, 214)), ("Lindqvist", (240, 240, 240)),
               ("Marchetti", (54, 168, 106)), ("Sato", (236, 116, 40)), ("Duarte", (150, 86, 196)),
               ("Novak", (60, 66, 80)))

    def __init__(self, config: RaceConfig, track: Track, player_controller: Controller, events: EventBus) -> None:
        self.config = config
        self.track = track
        self.events = events
        self.phase = RacePhase.COUNTDOWN
        self.time = 0.0
        self.countdown = self.COUNTDOWN
        self._announced = math.ceil(self.COUNTDOWN) + 1
        self._collisions = CollisionSystem(track, events)
        self.cars = self._build_grid(player_controller)
        self.player = self.cars[-1]
        self.trackers = {car: LapTracker(car, track) for car in self.cars}
        self._idle_time = {car: 0.0 for car in self.cars}

    @property
    def player_tracker(self) -> LapTracker:
        return self.trackers[self.player]

    def _build_grid(self, player_controller: Controller) -> list[Car]:
        rng = Random(f"{self.config.seed}/drivers")
        level = self.config.difficulty
        count = min(self.config.opponents, len(self.DRIVERS))
        skills = sorted((rng.uniform(level.min_skill, level.max_skill) for _ in range(count)), reverse=True)
        cars = [Car(name, color, self.config.car, self.track, self.track.grid_slot(place), AIController(skill))
                for place, ((name, color), skill) in enumerate(zip(self.DRIVERS, skills))]
        cars.append(Car("You", (214, 40, 48), self.config.car, self.track,
                        self.track.grid_slot(count), player_controller))
        return cars

    def step(self, dt: float) -> None:
        if self.phase is RacePhase.COUNTDOWN:
            self._count_down(dt)
        else:
            self.time += dt
        for car in self.cars:
            car.think(self.cars, dt)
            car.step(dt)
        self._collisions.resolve(self.cars)
        if self.phase is not RacePhase.COUNTDOWN:
            for car in self.cars:
                self._track_progress(car, dt)

    def _count_down(self, dt: float) -> None:
        self.countdown -= dt
        remaining = max(0, math.ceil(self.countdown))
        if remaining < self._announced:
            self._announced = remaining
            self.events.publish(CountdownEvent(remaining))
        if remaining == 0:
            self.phase = RacePhase.RACING
            for car in self.cars:
                car.engine_on = True

    def _track_progress(self, car: Car, dt: float) -> None:
        tracker = self.trackers[car]
        if tracker.update(self.time, dt) and not tracker.finished:
            is_best = tracker.last_lap == tracker.best_lap
            self.events.publish(LapCompletedEvent(car, tracker.last_lap, is_best))
            if tracker.laps_completed >= self.config.laps:
                self._finish(car, tracker)
        self._rescue_if_lost(car, tracker, dt)

    def _finish(self, car: Car, tracker: LapTracker) -> None:
        tracker.finish_time = self.time
        place = sum(t.finished for t in self.trackers.values())
        if car is self.player:
            self.phase = RacePhase.FINISHED
            car.controller = AIController(0.7)   # cool-down lap
        self.events.publish(CarFinishedEvent(car, place))

    def _rescue_if_lost(self, car: Car, tracker: LapTracker, dt: float) -> None:
        if not isinstance(car.controller, AIController):
            return
        lost = car.speed < 40 or tracker.missed_checkpoint or tracker.wrong_way_time > 0
        self._idle_time[car] = self._idle_time[car] + dt if lost else 0.0
        if self._idle_time[car] > self.AI_RESCUE_AFTER:
            self._idle_time[car] = 0.0
            self.recover(car)

    def recover(self, car: Car) -> None:
        """Put a car back on the road at its last checkpoint."""
        if self.phase is not RacePhase.COUNTDOWN:
            car.place_on_track(self.track.pose_at(self.trackers[car].recovery_distance()))

    def standings(self) -> list[Standing]:
        def order(car: Car) -> tuple[bool, float]:
            tracker = self.trackers[car]
            return (not tracker.finished, tracker.finish_time if tracker.finished else -tracker.progress)

        return [Standing(place, car, self.trackers[car])
                for place, car in enumerate(sorted(self.cars, key=order), 1)]
