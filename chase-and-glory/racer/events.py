"""Typed publish/subscribe, so gameplay never needs to know about audio, camera or effects."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, TypeVar

from pygame import Vector2

if TYPE_CHECKING:
    from .entities.car import Car
    from .entities.condition import Part
    from .money import Money
    from .race.instant import InstantPowerUp


class Event:
    """Base class of everything sent over an EventBus."""


@dataclass(frozen=True)
class CollisionEvent(Event):
    position: Vector2
    impact: float
    cars: tuple["Car", ...]
    striker: "Car | None" = None    # the one that drove into the other, if two cars met


@dataclass(frozen=True)
class TakedownEvent(Event):
    """A car has been wrecked. Without a striker, its driver managed that alone."""
    victim: "Car"
    striker: "Car | None"
    position: Vector2
    push: Vector2        # direction and strength of the blow
    velocity: Vector2    # of the victim, just after it


@dataclass(frozen=True)
class WreckageEvent(Event):
    """A flying wreck hits something; for the ears only."""
    car: "Car"
    force: float         # 0..1
    breaks_glass: bool = False


@dataclass(frozen=True)
class CountdownEvent(Event):
    remaining: int  # 0 means "go"


@dataclass(frozen=True)
class LapCompletedEvent(Event):
    car: "Car"
    lap_time: float
    is_best: bool


@dataclass(frozen=True)
class CarFinishedEvent(Event):
    car: "Car"
    position: int


@dataclass(frozen=True)
class PowerUpUsedEvent(Event):
    user: "Car"
    power_up: "InstantPowerUp"
    hit: tuple["Car", ...]
    blocked: tuple["Car", ...]    # saved by a shield


@dataclass(frozen=True)
class HazardHitEvent(Event):
    """A car has driven into a trap."""
    car: "Car"
    is_blocked: bool    # saved by a shield


@dataclass(frozen=True)
class CarEliminatedEvent(Event):
    car: "Car"


@dataclass(frozen=True)
class TimeBonusEvent(Event):
    seconds: float


@dataclass(frozen=True)
class PartWornEvent(Event):
    """A part of a car has just dropped to a worse state."""
    car: "Car"
    part: "Part"


@dataclass(frozen=True)
class CoinCollectedEvent(Event):
    car: "Car"
    value: "Money"


@dataclass(frozen=True)
class RepairEndedEvent(Event):
    car: "Car"
    cost: "Money"
    is_complete: bool    # False if the money ran out


E = TypeVar("E", bound=Event)


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[type[Event], list[Callable]] = defaultdict(list)

    def subscribe(self, event_type: type[E], handler: Callable[[E], None]) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event: Event) -> None:
        for handler in self._handlers[type(event)]:
            handler(event)
