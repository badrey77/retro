"""How a race is won. Each RaceSession owns one RaceRules object."""
from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING

from pygame import Vector2

from ..entities import Car, PitAutopilot
from ..entities.condition import CarCondition, PartState
from ..entities.status import Nitro, PitStop, Repairing, Wrecked
from ..events import CollisionEvent, PartWornEvent, RepairEndedEvent, TakedownEvent, TimeBonusEvent
from ..garage import Perk
from ..money import Money, RepairBill
from ..records import Record, RecordBook, format_time
from ..track import Track
from ..track.geometry import wrap_angle

if TYPE_CHECKING:
    from .session import RaceSession, Standing
    from .settings import RaceConfig


class RaceRules(ABC):
    """Hooks called by the session, plus the wording that depends on them."""

    shows_checkpoints = False

    def __init__(self, config: "RaceConfig", track: Track, records: RecordBook) -> None:
        self.config = config
        self.track = track
        self.records = records

    @property
    def is_record(self) -> bool:
        """Whether the player has just beaten a record of this mode."""
        return False

    def is_final_lap(self, session: "RaceSession") -> bool:
        return False

    # --- hooks -------------------------------------------------------------------------------
    def prepare(self, session: "RaceSession") -> None:
        """Called once, when the cars are on the grid."""

    def on_step(self, session: "RaceSession", dt: float) -> None:
        """Called on every step once the race is under way."""

    def on_lap(self, session: "RaceSession", car: Car) -> None:
        """Called when a car completes a lap."""

    def classify(self, session: "RaceSession", cars: list[Car]) -> list[Car]:
        """The cars from first to last, given their order on the road."""
        return cars

    # --- money and records -------------------------------------------------------------------
    @property
    def fastest_lap_key(self) -> str | None:
        """Where to keep the player's fastest lap, if the mode has no record of its own."""
        return None

    def prizes(self, session: "RaceSession") -> list[tuple[str, Money]]:
        """What the player has earned, once their race is over."""
        return []

    def _scaled(self, silver: float) -> Money:
        return Money(round(silver * self.config.difficulty.prize_factor))

    @staticmethod
    def _beaten_label(count: int) -> str:
        return f"{count} rival{'' if count == 1 else 's'} beaten"

    # --- what the player sees ----------------------------------------------------------------
    def headline(self, session: "RaceSession") -> str:
        return f"Lap {session.player_tracker.laps_completed + 1}"

    def tally(self, car: Car) -> str | None:
        """What to show beside a car in the standings."""
        return None

    def countdown(self) -> float | None:
        """Seconds on the big clock, if the mode has one."""
        return None

    def best_lap(self, session: "RaceSession") -> float | None:
        return session.player_tracker.best_lap

    def ghost_pose(self, session: "RaceSession") -> tuple[Vector2, float] | None:
        return None

    def warning(self, session: "RaceSession") -> str | None:
        """Advice for the player that matters right now."""
        return None

    def verdict(self, session: "RaceSession") -> str:
        place = session.player_place
        name = session.player.name
        return f"{name} wins!" if place == 1 else f"{name} finishes P{place}"

    def result(self, standing: "Standing") -> str:
        tracker = standing.tracker
        return format_time(tracker.finish_time) if tracker.finished else "still racing"


class LapRaceRules(RaceRules):
    """First to complete the set number of laps."""

    PER_LAP, PER_RIVAL_AND_LAP = 2, 1    # silver
    WIN_BONUS = 0.5

    @property
    def fastest_lap_key(self) -> str | None:
        return f"fastest-lap/{self.config.mode.label}/{self.track.title}/{self.track.length:.0f}"

    def prizes(self, session: "RaceSession") -> list[tuple[str, Money]]:
        laps, rivals = self.config.laps, len(session.cars) - 1
        beaten = len(session.cars) - session.player_place
        distance, places = self.PER_LAP * laps, self.PER_RIVAL_AND_LAP * laps * beaten
        lines = [(f"{laps} lap{'' if laps == 1 else 's'} driven", Money(distance))]
        if beaten:
            lines.append((self._beaten_label(beaten), self._scaled(places)))
        if rivals and beaten == rivals:
            lines.append(("Win bonus", self._scaled((distance + places) * self.WIN_BONUS)))
        return lines

    def on_lap(self, session: "RaceSession", car: Car) -> None:
        if session.trackers[car].laps_completed >= self.config.laps:
            session.finish(car)

    def is_final_lap(self, session: "RaceSession") -> bool:
        return self.config.laps > 1 and session.player_tracker.laps_completed == self.config.laps - 1

    def headline(self, session: "RaceSession") -> str:
        lap = min(session.player_tracker.laps_completed + 1, self.config.laps)
        return f"Lap {lap}/{self.config.laps}"


class TakedownRules(LapRaceRules):
    """A lap race on points: some for the place at the finish, some for every rival wrecked on the way."""

    PLACE_POINTS = (10, 7, 5, 4, 3, 2, 1, 0)
    TAKEDOWN_POINTS = 4
    PRIZE = 5                    # silver for each takedown
    HARD_HIT = 78.0              # closing speed that wrecks the car that is hit
    HARD_HIT_BY_RIVAL = 105.0    # the player gets a little more room
    HARD_STOP = 330.0            # the same against trees and buildings
    TOUGHNESS = 1.8              # heavy or armoured cars take that much more
    TRUCE = 4.0                  # seconds after the start, while everybody is still close together
    MEMORY = 2.0                 # seconds in which a crash is still credited to whoever shoved the car

    def prepare(self, session: "RaceSession") -> None:
        self.takedowns = {car: 0 for car in session.cars}
        self._shoves: dict[Car, tuple[Car, float]] = {}    # car -> who touched it last, and when
        self._session = session
        session.events.subscribe(CollisionEvent, self._on_collision)

    def _on_collision(self, event: CollisionEvent) -> None:
        if event.striker is None:
            car = event.cars[0]
            if event.impact > self.HARD_STOP * (self.TOUGHNESS if car.is_tough else 1):
                shover, moment = self._shoves.get(car, (None, 0.0))
                recent = shover is not None and self._session.time - moment < self.MEMORY
                self._wreck(car, shover if recent else None, event)
            return
        victim = next(car for car in event.cars if car is not event.striker)
        self._shoves[victim] = event.striker, self._session.time
        limit = self.HARD_HIT_BY_RIVAL if victim is self._session.player else self.HARD_HIT
        if event.impact > limit * (self.TOUGHNESS if victim.is_tough else 1):
            self._wreck(victim, event.striker, event)

    def _wreck(self, victim: Car, striker: Car | None, event: CollisionEvent) -> None:
        session = self._session
        if session.time < self.TRUCE or victim.is_frozen or session.trackers[victim].finished or victim.absorb_hit():
            return
        push = victim.position - event.position
        push = push.normalize() * event.impact if push.length() > 0.1 else victim.forward * event.impact
        velocity = Vector2(victim.velocity)
        victim.statuses.clear()
        victim.add_status(Wrecked())
        if striker and not session.trackers[striker].finished:
            self.takedowns[striker] += 1
            striker.add_status(Nitro())
        session.events.publish(TakedownEvent(victim, striker, Vector2(event.position), push, velocity))

    def points(self, session: "RaceSession", car: Car, place: int) -> int:
        """Place counts from 0, as on the road."""
        return self.PLACE_POINTS[min(place, len(self.PLACE_POINTS) - 1)] + self.TAKEDOWN_POINTS * self.takedowns[car]

    def classify(self, session: "RaceSession", cars: list[Car]) -> list[Car]:
        """On the road while the race lasts, on points once it is over for the player."""
        self._points = {car: self.points(session, car, place) for place, car in enumerate(cars)}
        if not session.player_tracker.finished:
            return cars
        return sorted(cars, key=lambda car: -self._points[car])

    def tally(self, car: Car) -> str:
        return f"{self._points[car]} pts"

    def prizes(self, session: "RaceSession") -> list[tuple[str, Money]]:
        count = self.takedowns[session.player]
        lines = super().prizes(session)
        return lines + [(f"{count} takedown{'' if count == 1 else 's'}", self._scaled(self.PRIZE * count))] if count else lines

    def result(self, standing: "Standing") -> str:
        count = self.takedowns[standing.car]
        return f"{self._points[standing.car]} points, {count} takedown{'' if count == 1 else 's'}"


class TimeTrialRules(LapRaceRules):
    """Chase your own best lap, replayed as a ghost."""

    SAMPLE_RATE = 30
    RECORD_PRIZE = Money(6)
    fastest_lap_key = None

    def __init__(self, config: "RaceConfig", track: Track, records: RecordBook) -> None:
        super().__init__(config, track, records)
        # The length guards against replaying a ghost on a track whose shape has since changed.
        self._key = f"time-trial/{track.title}/{track.length:.0f}"
        self._trace: list[list[float]] = []
        self._improved = False

    @property
    def is_record(self) -> bool:
        return self._improved

    def prizes(self, session: "RaceSession") -> list[tuple[str, Money]]:
        lines = [("Distance", Money(self.config.laps))]
        return lines + [("New record", self.RECORD_PRIZE)] if self._improved else lines

    @property
    def record(self) -> Record | None:
        return self.records.best(self._key)

    def on_step(self, session: "RaceSession", dt: float) -> None:
        elapsed = session.player_tracker.current_lap_time(session.time)
        if not session.player_tracker.finished and elapsed * self.SAMPLE_RATE >= len(self._trace):
            car = session.player
            self._trace.append([round(car.position.x, 1), round(car.position.y, 1), round(car.heading, 3)])

    def on_lap(self, session: "RaceSession", car: Car) -> None:
        lap_time = session.player_tracker.last_lap
        if self.record is None or lap_time < self.record.value:
            self.records.save(self._key, Record(lap_time, self._trace))
            self._improved = True
        self._trace = []
        super().on_lap(session, car)

    def best_lap(self, session: "RaceSession") -> float | None:
        return self.record.value if self.record else None

    def ghost_pose(self, session: "RaceSession") -> tuple[Vector2, float] | None:
        if self.record is None or session.player_tracker.finished:
            return None
        moment = session.player_tracker.current_lap_time(session.time) * self.SAMPLE_RATE
        i = int(moment)
        if i + 1 >= len(self.record.trace):
            return None
        (x, y, heading), (x2, y2, heading2) = self.record.trace[i:i + 2]
        t = moment - i
        return Vector2(x, y).lerp((x2, y2), t), heading + wrap_angle(heading2 - heading) * t

    def verdict(self, session: "RaceSession") -> str:
        best = format_time(self.best_lap(session))
        return f"{session.player.name} sets a record: {best}" if self._improved else f"The record stands: {best}"


class EliminationRules(RaceRules):
    """The clock runs down, the last car is out, and it starts again until one remains."""

    FIRST_ROUND = 25.0
    ROUND = 15.0
    PER_RIVAL, WIN_PRIZE = 4, 10    # silver

    def __init__(self, config: "RaceConfig", track: Track, records: RecordBook) -> None:
        super().__init__(config, track, records)
        self._left = self.FIRST_ROUND
        self._over = False

    def prizes(self, session: "RaceSession") -> list[tuple[str, Money]]:
        beaten = len(session.cars) - session.player_place
        lines = [(self._beaten_label(beaten), self._scaled(self.PER_RIVAL * beaten))] if beaten else []
        return lines + [("Last one left", self._scaled(self.WIN_PRIZE))] if session.player_place == 1 else lines

    def on_step(self, session: "RaceSession", dt: float) -> None:
        if self._over:
            return
        self._left -= dt
        if self._left <= 0:
            self._left = self.ROUND
            session.eliminate(session.running[-1])
            if len(session.running) == 1:
                self._over = True
                session.finish(session.running[0])

    def headline(self, session: "RaceSession") -> str:
        return f"{len(session.running)} left"

    def countdown(self) -> float | None:
        return None if self._over else max(0.0, self._left)

    def result(self, standing: "Standing") -> str:
        if standing.tracker.is_out:
            return f"out at {format_time(standing.tracker.out_time)}"
        return "winner" if standing.tracker.finished else "still racing"


class CheckpointRushRules(RaceRules):
    """Every checkpoint adds time to the clock, a little less each time."""

    shows_checkpoints = True
    START_TIME = 7.0
    GENEROSITY = 1.12     # first allowance, relative to a perfect drive at the chosen difficulty
    TIGHTENING = 0.985    # applied again at every checkpoint
    RECORD_PRIZE = Money(6)

    def __init__(self, config: "RaceConfig", track: Track, records: RecordBook) -> None:
        super().__init__(config, track, records)
        self._key = f"checkpoint-rush/{config.difficulty.name}/{track.title}/{track.length:.0f}"
        self._left = self.START_TIME
        self._reached = 0
        self._improved = False
        level = config.difficulty
        perfect = track.racing_line.lap_time(config.car) / track.config.checkpoints
        self._allowance = perfect * self.GENEROSITY / ((level.min_skill + level.max_skill) / 2)

    @property
    def is_record(self) -> bool:
        return self._improved

    def prizes(self, session: "RaceSession") -> list[tuple[str, Money]]:
        lines = [(f"{self._reached} checkpoints", self._scaled(self._reached / 2))]
        return lines + [("New record", self.RECORD_PRIZE)] if self._improved else lines

    def on_step(self, session: "RaceSession", dt: float) -> None:
        if session.player_tracker.finished:
            return
        self._left -= dt
        if session.player_tracker.checkpoints_passed > self._reached:
            self._reached += 1
            self._left += self._allowance
            session.events.publish(TimeBonusEvent(self._allowance))
            self._allowance *= self.TIGHTENING
        if self._left <= 0:
            best = self.records.best(self._key)
            if best is None or self._reached > best.value:
                self.records.save(self._key, Record(self._reached))
                self._improved = True
            session.finish(session.player)

    def headline(self, session: "RaceSession") -> str:
        return f"{self._reached} passed"

    def countdown(self) -> float | None:
        return max(0.0, self._left)

    def verdict(self, session: "RaceSession") -> str:
        if self._improved:
            return f"{session.player.name} sets a record: {self._reached} checkpoints"
        return f"{session.player.name} reaches {self._reached}, record {self.records.best(self._key).value:.0f}"

    def result(self, standing: "Standing") -> str:
        return f"lasted {format_time(standing.tracker.finish_time)}"


class EnduranceRules(LapRaceRules):
    """A long lap race in which the cars wear out and are repaired at the shop beside the track."""

    SIGN_DISTANCE = 1800.0

    def prepare(self, session: "RaceSession") -> None:
        for car in session.cars:
            car.condition = CarCondition(car.spec, 2.0 if car.has_perk(Perk.ALL_TERRAIN) else 1.0)
        self._states = {car: self._states_of(car) for car in session.cars}
        self.stops = {car: 0 for car in session.cars}
        self._bills: dict[Car, RepairBill] = {}    # of cars in the lane that have been to their box
        session.events.subscribe(CollisionEvent, self._on_collision)

    @staticmethod
    def _states_of(car: Car) -> tuple[PartState, ...]:
        return tuple(part.state for part in car.condition.parts)

    @staticmethod
    def _on_collision(event: CollisionEvent) -> None:
        for car in event.cars:
            car.condition.hit(event.impact * (0.5 if car.is_tough else 1.0))

    def on_step(self, session: "RaceSession", dt: float) -> None:
        self._assist_player(session.player)
        for place, car in enumerate(session.cars):
            car.condition.pit_worthwhile = session.trackers[car].laps_completed < self.config.laps - 1
            self._serve(session, car, place)
            self._announce_wear(session, car)

    def _serve(self, session: "RaceSession", car: Car, place: int) -> None:
        """At most one repair per visit to the lane."""
        if not car.is_in_pit:
            self._bills.pop(car, None)
        elif car not in self._bills and self._is_in_box(car, place) and car.condition.is_serviceable and not car.is_frozen:
            bill = self._bills[car] = RepairBill(session.wallet if car is session.player else None)
            if bill.is_refused:
                session.events.publish(RepairEndedEvent(car, bill.paid, False))
                return
            self.stops[car] += 1
            car.add_status(Repairing(car.condition, bill, lambda: self._close_bill(session, car, bill)))

    @staticmethod
    def _close_bill(session: "RaceSession", car: Car, bill: RepairBill) -> None:
        if car is session.player:
            session.repair_costs += bill.paid
        session.events.publish(RepairEndedEvent(car, bill.paid, not bill.is_refused))

    def _assist_player(self, car: Car) -> None:
        """Entering the lane hands the car to an autopilot; rivals find their own way."""
        if (car.is_in_pit and not self.track.pit_lane.is_past_boxes(car.sample.index)
                and not any(isinstance(status, PitStop) for status in car.statuses)):
            car.add_status(PitStop(PitAutopilot()))

    def _is_in_box(self, car: Car, place: int) -> bool:
        lane = self.track.pit_lane
        if lane is None or not car.is_in_pit:
            return False
        return 0 <= lane.position_of(car.sample.index) - lane.box_index(place) <= 2

    def _announce_wear(self, session: "RaceSession", car: Car) -> None:
        now = self._states_of(car)
        if now == self._states[car]:
            return
        order = list(PartState)
        for part, before, after in zip(car.condition.parts, self._states[car], now):
            if order.index(after) > order.index(before):
                session.events.publish(PartWornEvent(car, part))
        self._states[car] = now

    def warning(self, session: "RaceSession") -> str | None:
        car, lane = session.player, self.track.pit_lane
        if car.is_frozen or car.is_in_pit:
            return None
        near = lane and lane.distance_to_entry(car.sample.distance) < self.SIGN_DISTANCE
        if near and car.condition.in_state(PartState.DAMAGED):
            return f"Repair shop ahead, keep {'right' if lane.side > 0 else 'left'}"
        if car.condition.engine.is_overheating:
            return "Engine overheating. Ease off the throttle"
        return None

    def result(self, standing: "Standing") -> str:
        stops = self.stops[standing.car]
        return f"{super().result(standing)}, {stops} stop{'' if stops == 1 else 's'}"
