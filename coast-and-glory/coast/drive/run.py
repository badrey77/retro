"""One journey from the start to a finish. The mode decides what counts."""
from __future__ import annotations

import math
from enum import Enum, auto
from random import Random

from pygame import Vector3

from ..events import (BumpEvent, CheckpointEvent, CountdownEvent, CrashEvent, DriftEndedEvent, EventBus, FlowEvent, LandingEvent,
                      NearMissEvent, RunEndedEvent, SmashEvent)
from ..road import Journey, Road
from .car import Car
from .controls import Controls, Driver
from .actors import Actor
from .flow import FlowMeter
from .garage import STELLA, Model
from .modes import Arcade, Mode
from .passenger import Passenger
from .pilot import Autopilot
from .rival import Challenges
from .stories import Stories
from .traffic import Traffic, TrafficCar


class Phase(Enum):
    COUNTDOWN = auto()
    DRIVING = auto()
    TIME_UP = auto()     # rolling to a stop
    ARRIVED = auto()
    WRECKED = auto()     # no life left


class Run:
    COUNTDOWN = 3.0
    CRASH_TIME = 3.0
    HARD_HIT = 270.0          # closing speed at which a car takes off
    NEAR, CLOSING = 20.0, 90.0
    FAST = 643.0              # 270 km/h
    CHAIN = 4.0               # seconds until a series of near misses ends
    WAKE = 420.0
    ROLL_OUT = 800.0
    SLIPPERY = 1.0            # seconds on a slick

    def __init__(self, journey: Journey, events: EventBus, driver: Driver, seed: str = "", mode: Mode | None = None, model: Model = STELLA) -> None:
        self.journey, self.events, self.driver = journey, events, driver
        self.mode = mode or Arcade()
        self.car = Car(journey.first, model)
        self.traffic = Traffic(Random(f"{seed}/traffic") if seed else Random(), self.mode.traffic)
        self.flow = FlowMeter()
        self.phase = Phase.COUNTDOWN
        self.clock = self.COUNTDOWN
        self.time_left = journey.first.stage.seconds
        self.time_driven = 0.0
        self.score = 0.0
        self.near_misses = self.crashes = 0
        self.longest_drift = 0.0
        self.overtaken = self.bumps = 0
        self.drift_time = self.wake_time = self.fast_time = self.off_road_time = 0.0    # seconds
        self.passenger = Passenger(Random(f"{seed}/passenger") if seed else Random())
        self.challenges = Challenges(Random(f"{seed}/rivals") if seed else Random())
        self.stories = Stories(Random(f"{seed}/stories") if seed else Random())
        self.slips_for = 0.0
        self.wrecked_for = 0.0         # seconds until the car is back
        self.in_wake = False
        self.route: list[str] = [journey.first.stage.name]
        self._chain, self._chain_time = 0, 0.0
        self._drift_points = 0.0
        self._after = Autopilot(0.7)   # drives on behind the finish

    @property
    def is_over(self) -> bool:
        return self.phase in (Phase.TIME_UP, Phase.ARRIVED, Phase.WRECKED)

    @property
    def is_wrecked(self) -> bool:
        return self.wrecked_for > 0

    def step(self, dt: float) -> None:
        if self.phase is Phase.COUNTDOWN:
            self._count_down(dt)
            return
        skill = self.car.skill
        if skill and skill.is_active:
            dt *= skill.pace
        self._run_clock(dt)
        self.flow.step(dt)
        self._chain_time -= dt
        if self.is_wrecked:
            self.wrecked_for -= dt
            if self.phase is Phase.DRIVING:
                self._meet_people(dt)
            if not self.is_wrecked:
                self.car.restart(260.0)
                self.traffic.clear(self.car.spot, 250, 700)
        else:
            self._drive(dt)
        self.traffic.step(self.car.spot, dt)
        if not self.is_over:
            self.stories.step(self, dt)
        if not self.is_wrecked:
            self._meet_traffic()
        if not self.is_wrecked:
            self._meet_strange_things()
        if not self.is_wrecked:
            self._meet_solids()

    def _count_down(self, dt: float) -> None:
        before = math.ceil(self.clock)
        self.clock -= dt
        if self.clock <= 0:
            self.phase = Phase.DRIVING
            self.events.publish(CountdownEvent(0))
        elif math.ceil(self.clock) != before or before == self.COUNTDOWN and self.clock + dt == self.COUNTDOWN:
            self.events.publish(CountdownEvent(math.ceil(self.clock)))

    def _run_clock(self, dt: float) -> None:
        if self.phase is not Phase.DRIVING:
            return
        self.time_driven += dt
        self.mode.pass_time(self, dt)

    def give_up(self) -> None:
        """The time is over."""
        self._end(Phase.TIME_UP)

    def _end(self, phase: Phase) -> None:
        self._end_drift()
        self.phase = phase
        if phase is Phase.ARRIVED:
            self.mode.finish(self)
        self.events.publish(RunEndedEvent(phase is Phase.ARRIVED))

    def _drive(self, dt: float) -> None:
        car, road = self.car, self.car.spot.road
        before = car.spot
        controls = self._controls()
        if car.skill:
            car.skill.step(self, controls.skill and self.phase is Phase.DRIVING, dt)
        car.step(controls, dt, self.flow.is_active)
        if car.landing > 60:
            self.events.publish(LandingEvent(min(1.0, car.landing / 300)))
        if self.phase is not Phase.DRIVING:
            return
        way = car.spot.travelled - before.travelled
        self.score += way * 0.1 * (2 if self.flow.is_active else 1) * self.mode.factor(self, way)
        self.slips_for = max(0.0, self.slips_for - dt)
        self._reward_drift(dt)
        self._reward_wake(dt)
        self.fast_time += dt * (car.speed >= self.FAST)
        self.off_road_time += dt * car.is_off_road
        self._meet_people(dt)
        if car.spot.road is not road:
            self._enter(car.spot.road)
        elif road.goal and car.spot.distance >= road.goal:
            self._end(Phase.ARRIVED)

    def _controls(self) -> Controls:
        if self.phase is Phase.TIME_UP:
            wanted = self.driver.decide(self)
            return Controls(0, 0.25, wanted.steer)
        if self.phase is Phase.ARRIVED:
            return self._roll_out()
        wanted = self.driver.decide(self)
        if self.slips_for > 0:
            return Controls(wanted.throttle * 0.5, 0.0, max(-1.0, min(1.0, wanted.steer * 0.35 + 0.75 * math.sin(self.slips_for * 11))))
        return wanted

    def _roll_out(self) -> Controls:
        """Behind the finish, to a stop where there is something to see."""
        spot = self.car.spot
        left = max(0.0, spot.road.goal + self.ROLL_OUT - spot.distance)
        steer, wanted = self._after.decide(self).steer, math.sqrt(2 * 330 * left)
        return Controls(float(self.car.speed < wanted - 30), float(self.car.speed > wanted), steer if self.car.speed > 40 else 0.0)

    def _enter(self, road: Road) -> None:
        name, seconds = road.stage.name, road.stage.seconds
        seconds, note = self.mode.enter(self, seconds)
        self.route.append(name)
        self.events.publish(CheckpointEvent(seconds, name, note))

    def _meet_people(self, dt: float) -> None:
        self.challenges.step(self, dt)
        self.passenger.step(self, dt)

    def reward(self, points: int, flow: float) -> None:
        self.score += points
        self._fill_flow(flow)

    def _fill_flow(self, amount: float) -> None:
        if self.flow.add(amount):
            self.events.publish(FlowEvent())

    # --- style ---

    def _reward_drift(self, dt: float) -> None:
        car = self.car
        if not car.drift:
            self._end_drift()
            return
        bend = car.spot.road.curvature_at(car.spot.distance) * car.drift.side
        if bend > 1 / 2600 and not car.is_off_road:    # on a straight it is only smoke
            share = car.drift.angle / car.drift.WIDEST
            self._drift_points += 1100 * share * dt
            self.drift_time += dt
            self.longest_drift = max(self.longest_drift, car.drift.time)
            self._fill_flow(FlowMeter.DRIFT * share * dt * car.model.drift_flow)

    def _end_drift(self) -> None:
        if self._drift_points > 150:
            points = int(self._drift_points) // 10 * 10 * (2 if self.flow.is_active else 1)
            self.score += points
            self.events.publish(DriftEndedEvent(points))
        self._drift_points = 0.0

    @property
    def drift_points(self) -> int:
        return int(self._drift_points) // 10 * 10

    def _reward_wake(self, dt: float) -> None:
        car = self.car
        self.in_wake = False
        for other in self.traffic.cars:
            gap = car.spot.to(other.spot)
            if gap and 40 < gap[0] < self.WAKE and abs(gap[1]) < 18 and car.speed > 380:
                self.in_wake = True
        if self.in_wake:
            self.wake_time += dt
            self._fill_flow(FlowMeter.SLIPSTREAM * dt * (2 if car.model.is_towed else 1))
        car.is_towed = self.in_wake and car.model.is_towed

    def _near_miss(self) -> None:
        self._chain = self._chain + 1 if self._chain_time > 0 else 1
        self._chain_time = self.CHAIN
        self.near_misses += 1
        points = 500 * min(self._chain, 8) * (2 if self.flow.is_active else 1)
        self.score += points
        self._fill_flow(FlowMeter.NEAR_MISS)
        self.events.publish(NearMissEvent(points, self._chain))

    # --- trouble ---

    def _meet_traffic(self) -> None:
        car = self.car
        for other in self.traffic.cars:
            gap = car.spot.to(other.spot)
            if gap is None or abs(gap[0]) > 200:
                continue
            length, width = (car.vehicle.length + other.vehicle.length) / 2, (car.vehicle.width + other.vehicle.width) / 2 - 2
            if abs(gap[0]) < length and abs(gap[1]) < width:
                if car.jump < other.vehicle.height and other.above < 14:
                    self._touch(other, *gap, length, width)
                    if self.is_wrecked:
                        return
            elif abs(gap[0]) < length:
                space = abs(gap[1]) - width
                other.closest = min(space, other.closest) if other.closest is not None else space
            elif gap[0] < 0 and other.closest is not None:
                self.overtaken += car.speed > other.speed
                if (other.closest < self.NEAR and not other.was_touched and car.speed - other.speed > self.CLOSING
                        and self.phase is Phase.DRIVING and not car.is_off_road):
                    self._near_miss()
                other.closest = None

    def _touch(self, other: TrafficCar, ahead: float, aside: float, length: float, width: float) -> None:
        car, closing = self.car, self.car.speed - other.speed
        other.was_touched = True
        self.bumps += 1
        away = -1 if aside > 0 else 1
        is_side_on = width - abs(aside) < 9 or abs(ahead) < length - 26
        if ahead > 0 and not is_side_on and closing > self.HARD_HIT:
            if car.model.rams and not other.vehicle.is_heavy:
                self._ram(other, away, aside)
                return
            self._crash(Vector3(1, 0, away * 0.35) * closing)
            other.speed += 170
            return
        if is_side_on:
            car.bump(car.speed * 0.985, away * 130)
            car.spot = car.spot.moved(0, away * (width - abs(aside) + 0.5))
        elif ahead > 0:
            car.bump(max(0.0, other.speed - 35), car.sideways + away * 60)
            car.spot = car.spot.moved(ahead - length - 0.5)
            other.speed += closing * 0.5
        else:
            other.speed = max(0.0, car.speed - 40)
            other.spot = other.spot.moved(-length - ahead - 0.5)
        other.shove = -away * 90
        self._scratch(0.4)
        self.events.publish(BumpEvent(car.spot.road.place(car.spot.distance, car.spot.lateral - away * 11, 7), min(1.0, 0.3 + abs(closing) / 400)))

    def _ram(self, other: TrafficCar, away: int, aside: float) -> None:
        """Out of the way! It is thrown aside and drives on, a little surprised."""
        car = self.car
        other.speed, other.shove = car.speed * 0.94, -away * 420
        other.spot = other.spot.moved(26, 0)
        car.speed *= 0.88
        self._scratch(0.1)
        self.events.publish(BumpEvent(other.spot.moved(-other.vehicle.length / 2).place + Vector3(0, 7, 0), 0.9))
        self.events.publish(SmashEvent("ram", other.spot.place))

    def _scratch(self, share: float) -> None:
        """Something has touched the car: so much of the flow is lost."""
        self.flow.lose(share)
        self._chain_time = 0.0
        self.mode.bump(self)

    def take_shot(self) -> None:
        """A stray bullet."""
        self.car.speed *= 0.93
        self.bumps += 1
        self._scratch(0.2)
        place = self.car.spot.place + Vector3(0, 8, 0)
        self.events.publish(BumpEvent(place, 0.3))
        self.events.publish(SmashEvent("shot", place))

    def _meet_strange_things(self) -> None:
        car = self.car
        for thing in self.stories.dangers:
            gap = car.spot.to(thing.spot)
            if (gap and abs(gap[0]) < car.vehicle.length / 2 + thing.half[0] and abs(gap[1]) < car.vehicle.width / 2 - 2 + thing.half[1]
                    and car.jump < thing.tall and not self._run_into(thing, gap[1])):
                return

    def _run_into(self, thing: Actor, aside: float) -> bool:
        """Returns whether the car still drives."""
        car, place = self.car, thing.spot.place + Vector3(0, min(thing.tall, 24) / 2, 0)
        away = -1 if aside > 0 else 1
        if thing.effect == "slick":
            if not car.model.is_surefooted and self.slips_for < self.SLIPPERY * 0.4:
                self.slips_for = self.SLIPPERY
                self.events.publish(SmashEvent(thing.kind, place))
            return True
        self.bumps += 1
        self.events.publish(SmashEvent(thing.kind, place, thing.color))
        if thing.effect == "crash" and car.speed > 230:
            self._crash(Vector3(-0.35, 0, away * 0.8) * car.speed)
            return False
        self._scratch(0.3)
        if thing.effect == "crash":
            car.bump(car.speed * 0.4, away * 170)
            car.spot = car.spot.moved(-6, away * 3)
        else:
            thing.knock(car.speed * (1.15 if thing.is_light else 0.9), -away * (90 if thing.is_light else 170))
            car.bump(car.speed * (0.88 if thing.is_light else 0.62), car.sideways + away * 50)
        self.events.publish(BumpEvent(place, 0.35 if thing.is_light else 0.8))
        return True

    def _meet_solids(self) -> None:
        car = self.car
        if car.spot.edge < 20:
            return
        for solid in car.spot.road.solids_near(car.spot.distance):
            along, aside = solid.distance - car.spot.distance, solid.lateral - car.spot.lateral
            if 0 < along < solid.radius + 22 and abs(aside) < solid.radius + 10 and car.jump < solid.height:
                away = -1 if aside > 0 else 1
                if car.speed > 230:
                    self._crash(Vector3(-0.35, 0, away * 0.8) * car.speed)
                else:
                    car.bump(car.speed * 0.4, away * 170)
                    self.bumps += 1
                    self._scratch(0.0)
                    self.events.publish(BumpEvent(car.spot.place + Vector3(0, 6, 0), 0.5))
                return

    def _crash(self, push: Vector3) -> None:
        """The blow is given along the road and across it."""
        car = self.car
        self._drift_points = 0.0
        self._chain_time = 0.0
        self.crashes += 1
        self.flow.lose(1.0)
        self.wrecked_for = self.CRASH_TIME
        forward, _, right = car.spot.road.axes(car.spot.distance)
        velocity = forward * car.speed * 0.62 + right * car.sideways
        self.events.publish(CrashEvent(velocity, forward * push.x + right * push.z))
        car.speed = car.sideways = 0.0
        car.drift = None
        car.is_towed = False
        if car.skill:
            car.skill.stop()
        self.in_wake = False
        self.slips_for = 0.0
        if self.mode.crash(self) and self.phase is Phase.DRIVING:
            self.wrecked_for = math.inf
            self._end(Phase.WRECKED)
