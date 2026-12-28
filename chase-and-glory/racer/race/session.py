from __future__ import annotations

import math
from dataclasses import dataclass, replace
from enum import Enum, auto
from random import Random

from ..entities import AIController, Car, Controller, Surroundings
from ..entities.status import Eliminated, Ghostly, Nitro
from ..events import CarEliminatedEvent, CarFinishedEvent, CoinCollectedEvent, CountdownEvent, EventBus, LapCompletedEvent
from ..garage import CarSetup, Paint, Perk
from ..money import Money, Wallet
from ..records import RecordBook
from ..track import Track
from .coins import Coin, CoinField
from .collisions import CollisionSystem
from .hazards import HazardField, OilSlick
from .instant import Outcome
from .pickups import Pickup, PickupField
from .progress import LapTracker
from .slipstream import Slipstream
from .settings import RaceConfig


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
    """Simulates a single race; its RaceRules decide how it is won. Knows nothing about drawing or sound."""

    COUNTDOWN = 3.0
    AI_RESCUE_AFTER = 7.0
    DRIVERS = (("Vega", Paint.YELLOW), ("Okoro", Paint.BLUE), ("Lindqvist", Paint.WHITE),
               ("Marchetti", Paint.GREEN), ("Sato", Paint.ORANGE), ("Duarte", Paint.PURPLE),
               ("Novak", Paint.GRAPHITE))
    LAP_GIFTS = {Perk.PHASING: Ghostly, Perk.NITRO: Nitro}
    SPARE_PAINT = Paint.RED    # for the rival whose colour the player picked

    def __init__(self, config: RaceConfig, track: Track, player_controller: Controller, events: EventBus,
                 rng: Random | None = None, records: RecordBook | None = None,
                 wallet: Wallet | None = None) -> None:
        self.config = config
        self.track = track
        self.events = events
        self.phase = RacePhase.COUNTDOWN
        self.time = 0.0
        self.countdown = self.COUNTDOWN
        self._announced = math.ceil(self.COUNTDOWN) + 1
        self._collisions = CollisionSystem(track, events)
        self._slipstream = Slipstream()
        kinds = config.mode.instant_power_ups
        self._field = PickupField(track, events, rng or Random(), kinds,
                                  config.mode.pickup_delay) if kinds else None
        self._hazards = HazardField(events)
        self._coins = CoinField(track, events, Random(f"{config.seed}/coins")) if config.mode.has_coins else None
        self.wallet = wallet            # the player's; without one, repairs are free
        self.collected = Money()        # coins picked up by the player
        self.repair_costs = Money()
        self.rules = config.mode.rules(config, track, records or RecordBook())
        self.cars = self._build_grid(player_controller)
        self.player = self.cars[-1]
        self.trackers = {car: LapTracker(car, track) for car in self.cars}
        self._idle_time = {car: 0.0 for car in self.cars}
        self.rules.prepare(self)

    @property
    def pickups(self) -> list[Pickup]:
        return self._field.pickups if self._field else []

    @property
    def hazards(self) -> list[OilSlick]:
        return self._hazards.hazards

    @property
    def coins(self) -> list[Coin]:
        return self._coins.visible if self._coins else []

    @property
    def player_tracker(self) -> LapTracker:
        return self.trackers[self.player]

    def _build_grid(self, player_controller: Controller) -> list[Car]:
        rng = Random(f"{self.config.seed}/drivers")
        level = self.config.difficulty
        count = min(self.config.mode.opponent_count(self.config.opponents), len(self.DRIVERS))
        skills = sorted((rng.uniform(level.min_skill, level.max_skill) for _ in range(count)), reverse=True)
        player_place = self.config.mode.player_grid_place(count)
        places = [place for place in range(count + 1) if place != player_place]
        cars = [Car(name, self._rival_setup(name, paint), self.config.car, self.track,
                    self.track.grid_slot(place), self.config.mode.rival_driver(skill, Random(f"{self.config.seed}/temper/{name}")))
                for place, (name, paint), skill in zip(places, self.DRIVERS, skills)]
        player = self.config.player
        player = replace(player, loadout=self.config.mode.player_loadout(player.loadout),
                         car=self.config.mode.player_car(player.car))
        cars.append(Car(player.driver, player, self.config.car, self.track,
                        self.track.grid_slot(player_place), player_controller))
        return cars

    def _rival_setup(self, name: str, paint: Paint) -> CarSetup:
        loadout = self.config.mode.rival_loadout(Random(f"{self.config.seed}/loadout/{name}"))
        car = self.config.mode.rival_car(self.config.player.car, Random(f"{self.config.seed}/car/{name}"))
        return CarSetup(self.SPARE_PAINT if paint is self.config.player.paint else paint, loadout, car)

    def step(self, dt: float) -> None:
        if self.phase is RacePhase.COUNTDOWN:
            self._count_down(dt)
        else:
            self.time += dt
        surroundings = Surroundings(self.cars, self.pickups)
        for car in self.cars:
            car.think(surroundings, dt)
            car.step(dt)
        self._collisions.resolve(self.cars)
        if self.phase is not RacePhase.COUNTDOWN:
            self._slipstream.step(self.cars)
        if self._field and self.phase is not RacePhase.COUNTDOWN:
            for user, outcome in self._field.step([standing.car for standing in self.standings()], dt):
                self._apply(user, outcome)
            self._hazards.step(self.cars, dt)
        if self._coins and self.phase is RacePhase.RACING:
            self._collect_coins(dt)
        if self.phase is not RacePhase.COUNTDOWN:
            for car in self.cars:
                self._track_progress(car, dt)
            self.rules.on_step(self, dt)

    def _collect_coins(self, dt: float) -> None:
        self._bank(self._coins.step(self.player, dt))

    def _bank(self, found: Money) -> None:
        if self.player.has_perk(Perk.GOLDEN):
            found += found
        self.collected += found
        if self.wallet:
            self.wallet.earn(found)

    def _apply(self, user: Car, outcome: Outcome) -> None:
        for hazard in outcome.dropped:
            self._hazards.add(hazard)
        if outcome.money and user is self.player and self.phase is RacePhase.RACING:
            self._bank(outcome.money)
            self.events.publish(CoinCollectedEvent(user, outcome.money))

    def _give_lap_gift(self, car: Car) -> None:
        gift = self.LAP_GIFTS.get(car.setup.car.model.perk)
        if gift:
            car.add_status(gift())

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
                self._give_lap_gift(car)

    def _track_progress(self, car: Car, dt: float) -> None:
        tracker = self.trackers[car]
        if tracker.update(self.time, dt) and not tracker.finished:
            is_best = tracker.last_lap == tracker.best_lap
            self.events.publish(LapCompletedEvent(car, tracker.last_lap, is_best))
            self.rules.on_lap(self, car)
            if not tracker.finished:
                self._give_lap_gift(car)
        self._rescue_if_lost(car, tracker, dt)

    @property
    def running(self) -> list[Car]:
        """Cars still in the race, leader first."""
        return [standing.car for standing in self.standings() if not standing.tracker.is_out]

    @property
    def player_place(self) -> int:
        return self._place_of(self.player)

    def _place_of(self, car: Car) -> int:
        return next(standing.position for standing in self.standings() if standing.car is car)

    def finish(self, car: Car) -> None:
        self.trackers[car].finish_time = self.time
        if car is self.player:
            car.controller = AIController(0.7)   # cool-down lap
        self._close(car)

    def eliminate(self, car: Car) -> None:
        self.trackers[car].out_time = self.time
        car.statuses.clear()
        car.add_status(Eliminated())
        self.events.publish(CarEliminatedEvent(car))
        self._close(car)

    def _close(self, car: Car) -> None:
        """The race is over for this car."""
        if car is self.player:
            self.phase = RacePhase.FINISHED
        self.events.publish(CarFinishedEvent(car, self._place_of(car)))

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
        if self.phase is not RacePhase.COUNTDOWN and not car.is_frozen:
            car.place_on_track(self.track.pose_at(self.trackers[car].recovery_distance()))

    def standings(self) -> list[Standing]:
        def order(car: Car) -> tuple[int, float]:
            tracker = self.trackers[car]
            if tracker.finished:
                return 0, tracker.finish_time
            if tracker.is_out:
                return 2, -tracker.out_time    # whoever lasted longer ranks higher
            return 1, -tracker.progress

        return [Standing(place, car, self.trackers[car])
                for place, car in enumerate(self.rules.classify(self, sorted(self.cars, key=order)), 1)]
