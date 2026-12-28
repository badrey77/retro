"""Everyday traffic: it keeps its lane, mostly, and never hurries."""
from __future__ import annotations

from random import Random

from ..road import Road, Spot
from .car import approach
from .vehicles import Vehicle

LANE = 84.0


class TrafficCar:
    BLINKING = 1.1       # seconds before it changes the lane
    SIDEWAYS, RESPONSE = 95.0, 1.5
    wanders = True       # changes lanes for no reason, and slows down to leave a way through

    def __init__(self, vehicle: Vehicle, color, spot: Spot, lane: int, side: int, speed: float) -> None:
        self.vehicle, self.color, self.spot = vehicle, color, spot
        self.lane, self.side = lane, side      # side: which way it goes at a fork
        self.cruising = self.speed = speed
        self.turned = self.roll = self.shove = 0.0
        self.blinks = 0                        # -1 left, 1 right
        self.closest: float | None = None      # sideways gap while the player passes
        self.was_touched = False
        self.above = 0.0                       # the road; only some can fly
        self._until_change = 0.0

    @property
    def wanted_lateral(self) -> float:
        return self.lane * LANE + self.side * (self.spot.road.half_width(self.spot.distance) - Road.HALF)

    def signal(self, direction: int) -> None:
        self.blinks, self._until_change = direction, self.BLINKING

    def step(self, dt: float, room: float) -> None:
        if self.blinks:
            self._until_change -= dt
            if self._until_change <= 0:
                self.lane, self.blinks = self.lane + self.blinks, 0
        self.speed = approach(self.speed, min(self.cruising, max(60.0, room)), self.RESPONSE, dt)
        aside = max(-self.SIDEWAYS, min(self.SIDEWAYS, (self.wanted_lateral - self.spot.lateral) * self.SIDEWAYS / 53)) + self.shove
        self.shove = approach(self.shove, 0, 2.5, dt)
        self.spot = self.spot.moved(self.speed * dt, aside * dt)
        self.turned = approach(self.turned, aside / max(200.0, self.speed) * 0.8, 6, dt)
        self.roll += self.speed * dt / 3.7


class Traffic:
    AHEAD, BEHIND = 6400.0, 900.0
    PACE = 290.0
    COLORS = ((228, 230, 234), (62, 68, 82), (52, 120, 200), (236, 178, 48), (76, 160, 120), (196, 202, 210), (150, 92, 170), (232, 128, 60))
    LIGHT = (Vehicle.HATCH, Vehicle.SALOON, Vehicle.COUPE, Vehicle.WAGON, Vehicle.VAN)
    HEAVY = (Vehicle.TRUCK, Vehicle.BUS)

    def __init__(self, rng: Random, spacing: float = 1.0) -> None:
        self._rng, self._room_between = rng, spacing
        self.cars: list[TrafficCar] = []
        self._filled_to = 3000.0

    def hold(self, player: Spot) -> None:
        """Let nobody else on the road for now."""
        self._filled_to = max(self._filled_to, player.travelled + self.AHEAD)

    def clear(self, spot: Spot, behind: float, ahead: float) -> None:
        """Make room for a car that comes back."""
        self.cars = [car for car in self.cars if not car.wanders or not ((gap := spot.to(car.spot)) and -behind < gap[0] < ahead)]

    @staticmethod
    def gap(road: Road, distance: float) -> float:
        """Between one group of cars and the next; it gets busier on the way."""
        travelled = road.begins_at + distance
        return max(450.0, 620.0 - travelled / 800) * road.stage.calm

    def step(self, player: Spot, dt: float) -> None:
        self._filled_to += self.PACE * dt    # what is there already drives on; otherwise a slow player would face a jam
        self._fill(player)
        for car in self.cars:
            car.step(dt, self._room(car))
            if car.wanders and not car.blinks and self._rng.random() < dt * 0.045:
                self._change_lane(car)
        self.cars = [car for car in self.cars if (gap := player.to(car.spot)) and -self.BEHIND * (1 if car.wanders else 3) < gap[0] < (self.AHEAD + 1500) * (1 if car.wanders else 3)]

    def _fill(self, player: Spot) -> None:
        while self._filled_to < player.travelled + self.AHEAD:
            ahead = self._filled_to - player.travelled
            here = Spot(player.road, player.distance).moved(ahead)
            is_split = here.road is not player.road or here.road.half_width(here.distance) > Road.HALF * 1.9
            for side in (-1, 1) if is_split and player.road.forks else (self._rng.choice((-1, 1)),):
                spot = Spot(player.road, player.distance).moved(ahead, side * 0.01) if is_split else here
                if not (spot.road.goal and spot.distance > spot.road.goal):
                    self._add_group(spot, side)
            self._filled_to += self.gap(here.road, here.distance) * self._room_between * self._rng.uniform(0.8, 1.25)

    def _add_group(self, spot: Spot, side: int) -> None:
        rng = self._rng
        pace = self.PACE + rng.uniform(-12, 12)    # much the same for all, or they would bunch up into jams
        for lane in rng.sample((-1, 0, 1), 2 if rng.random() < 0.42 else 1):
            vehicle = rng.choice(self.HEAVY) if rng.random() < 0.2 else rng.choice(self.LIGHT)
            speed = pace + rng.uniform(-4, 4)
            car = TrafficCar(vehicle, rng.choice(self.COLORS), Spot(spot.road, spot.distance + rng.uniform(-110, 110)), lane, side, speed)
            car.spot = Spot(car.spot.road, car.spot.distance, car.wanted_lateral)
            self.cars.append(car)

    def _room(self, car: TrafficCar) -> float:
        """The speed that keeps a car away from the one ahead."""
        speed, taken, is_last = car.cruising, {car.lane}, True
        is_wide = car.spot.road.half_width(car.spot.distance) > Road.HALF + 1
        for other in self.cars:
            if other is not car and abs(other.spot.travelled - car.spot.travelled) < 460:
                gap = car.spot.to(other.spot)
                if gap and (other.side == car.side or not is_wide):
                    if gap[0] > 0:
                        taken.add(other.lane)
                    elif gap[0] > -40:
                        is_last = False
                if gap and gap[0] > 0 and abs(gap[1]) < 32:
                    free = gap[0] - (car.vehicle.length + other.vehicle.length) / 2
                    speed = min(speed, other.speed + (free - 70) * 1.2)
        return speed * 0.88 if len(taken) == 3 and is_last and car.wanders else speed    # always leave a way through

    def _change_lane(self, car: TrafficCar) -> None:
        lane = car.lane + self._rng.choice((-1, 1))
        if abs(lane) > 1 or car.spot.road.half_width(car.spot.distance) > Road.HALF + 1:
            return
        for other in self.cars:
            gap = car.spot.to(other.spot) if other is not car else None
            if gap and abs(gap[0]) < 460 and other.lane != car.lane:
                return    # occupied, or the last gap
        car.signal(lane - car.lane)
