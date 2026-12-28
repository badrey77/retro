"""Wear and damage. Each part has its own way of breaking and its own effect on the car."""
from __future__ import annotations

from abc import ABC
from dataclasses import replace
from enum import Enum
from typing import TYPE_CHECKING

from ..config import CarSpec

if TYPE_CHECKING:
    from .car import Car


class PartState(Enum):
    GOOD = "good"
    WORN = "worn"
    DAMAGED = "damaged"


class Part(ABC):
    """Health runs from 1 (new) to 0. Performance drops in steps, as the state changes."""

    label: str
    repair_price: int                   # silver, from broken to new
    worn_effect: dict[str, float]       # CarSpec field -> factor
    damaged_effect: dict[str, float]

    WORN_BELOW = 0.6
    DAMAGED_BELOW = 0.25

    def __init__(self) -> None:
        self.health = 1.0
        self.durability = 1.0    # 2 means it lasts twice as long

    @property
    def state(self) -> PartState:
        if self.health < self.DAMAGED_BELOW:
            return PartState.DAMAGED
        return PartState.WORN if self.health < self.WORN_BELOW else PartState.GOOD

    @property
    def effect(self) -> dict[str, float]:
        return {PartState.GOOD: {}, PartState.WORN: self.worn_effect,
                PartState.DAMAGED: self.damaged_effect}[self.state]

    def lose(self, amount: float) -> None:
        self.health = max(0.0, self.health - amount / self.durability)

    def wear(self, car: "Car", dt: float) -> None:
        """Called on every step of driving."""

    def hit(self, impact: float) -> None:
        """Called on a collision."""

    def repair(self, amount: float) -> None:
        self.health = min(1.0, self.health + amount)


class Engine(Part):
    """Suffers when it overheats: long stretches at full throttle and high speed."""

    label = "Engine"
    repair_price = 12
    worn_effect = {"max_speed": 0.95, "acceleration": 0.88}
    damaged_effect = {"max_speed": 0.70, "acceleration": 0.50}

    HEATING, COOLING = 0.135, 0.080
    OVERHEATS_AT = 0.85
    IDLE_TEMPERATURE = 0.3

    def __init__(self) -> None:
        super().__init__()
        self.temperature = self.IDLE_TEMPERATURE    # 1 is far into the red
        self.airflow = 1.0                          # reduced by broken bodywork

    @property
    def is_overheating(self) -> bool:
        return self.temperature > self.OVERHEATS_AT

    def wear(self, car: "Car", dt: float) -> None:
        load = car.controls.throttle * min(1.0, car.speed / car.spec.max_speed) ** 2
        self.temperature += (self.HEATING * load - self.COOLING * self.airflow * self.temperature) * dt
        self.temperature = max(self.IDLE_TEMPERATURE, min(1.1, self.temperature))
        excess = max(0.0, self.temperature - self.OVERHEATS_AT) / (1 - self.OVERHEATS_AT)
        self.lose((0.0018 + 0.030 * excess) * dt)

    def repair(self, amount: float) -> None:
        super().repair(amount)
        self.temperature = self.IDLE_TEMPERATURE


class Tyres(Part):
    """Wear with distance and sliding, and twice as fast once past their service life."""

    label = "Tyres"
    repair_price = 8
    worn_effect = {"grip": 0.90}
    damaged_effect = {"grip": 0.52}

    PER_PIXEL = 1 / 75_000
    SERVICE_LIFE = 38_000.0    # pixels, a little over three laps

    def __init__(self) -> None:
        super().__init__()
        self.distance = 0.0

    @property
    def is_expired(self) -> bool:
        return self.distance > self.SERVICE_LIFE

    def wear(self, car: "Car", dt: float) -> None:
        self.distance += car.speed * dt
        sliding = 0.012 * max(0.0, car.slip - 60) / 100
        self.lose((car.speed * self.PER_PIXEL * (2 if self.is_expired else 1) + sliding) * dt)

    def repair(self, amount: float) -> None:
        super().repair(amount)
        self.distance = 0.0


class Brakes(Part):
    label = "Brakes"
    repair_price = 5
    worn_effect = {"braking": 0.80}
    damaged_effect = {"braking": 0.38}

    def wear(self, car: "Car", dt: float) -> None:
        if car.controls.brake and car.velocity.dot(car.forward) > 20:
            self.lose(0.045 * car.controls.brake * car.speed / car.spec.max_speed * dt)


class Suspension(Part):
    """Hates rough ground, and takes some of every crash."""

    label = "Suspension"
    repair_price = 6
    worn_effect = {"turn_rate": 0.93, "grip": 0.96}
    damaged_effect = {"turn_rate": 0.74, "grip": 0.80}

    def wear(self, car: "Car", dt: float) -> None:
        rough = 0.16 if car.is_offroad else 0.0
        self.lose((0.0012 + rough * min(1.0, car.speed / 300)) * dt)

    def hit(self, impact: float) -> None:
        self.lose(impact / 3000)


class Bodywork(Part):
    """Bends in crashes, which spoils both the airflow and the engine cooling."""

    label = "Bodywork"
    repair_price = 10
    worn_effect = {"max_speed": 0.97}
    damaged_effect = {"max_speed": 0.80, "acceleration": 0.88}

    def hit(self, impact: float) -> None:
        self.lose(impact / 1100)


class CarCondition:
    """All the parts of one car, and the performance that is left."""

    SHOCK_PAUSE = 0.35    # a single crash is not counted again on the following steps

    def __init__(self, healthy_spec: CarSpec, durability: float = 1.0) -> None:
        self._healthy = healthy_spec
        self.engine = Engine()
        self.tyres = Tyres()
        self.brakes = Brakes()
        self.suspension = Suspension()
        self.bodywork = Bodywork()
        self.parts: tuple[Part, ...] = (self.engine, self.tyres, self.brakes, self.suspension, self.bodywork)
        for part in self.parts:
            part.durability = durability
        self.pit_worthwhile = True
        self._since_shock = self.SHOCK_PAUSE

    def step(self, car: "Car", dt: float) -> None:
        self._since_shock += dt
        self.engine.airflow = 0.85 if self.bodywork.state is PartState.DAMAGED else 1.0
        for part in self.parts:
            part.wear(car, dt)

    def hit(self, impact: float) -> None:
        if self._since_shock >= self.SHOCK_PAUSE:
            self._since_shock = 0.0
            for part in self.parts:
                part.hit(impact)

    @property
    def spec(self) -> CarSpec:
        """What the car can still do."""
        values: dict[str, float] = {}
        for part in self.parts:
            for name, factor in part.effect.items():
                values[name] = values.get(name, getattr(self._healthy, name)) * factor
        return replace(self._healthy, **values)

    def in_state(self, state: PartState) -> list[Part]:
        return [part for part in self.parts if part.state is state]

    @property
    def work_left(self) -> float:
        return sum(1 - part.health for part in self.parts)

    @property
    def is_serviceable(self) -> bool:
        """Whether a stop at the shop would do anything."""
        return any(part.health < 0.95 for part in self.parts)

    @property
    def wants_pit(self) -> bool:
        """A sensible driver's opinion."""
        worn, damaged = (len(self.in_state(state)) for state in (PartState.WORN, PartState.DAMAGED))
        return self.pit_worthwhile and (damaged > 0 or worn >= 3)

    def repair(self, amount: float) -> float:
        """Put work into the worst part first. Returns the price in silver."""
        part = min(self.parts, key=lambda p: p.health)
        amount = min(amount, 1 - part.health)
        part.repair(amount)
        return amount * part.repair_price
