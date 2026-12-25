"""Typed publish/subscribe, so gameplay never needs to know about audio, camera or effects."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, TypeVar

from pygame import Vector2

if TYPE_CHECKING:
    from .entities.car import Car


class Event:
    """Base class of everything sent over an EventBus."""


@dataclass(frozen=True)
class CollisionEvent(Event):
    position: Vector2
    impact: float
    cars: tuple["Car", ...]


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


E = TypeVar("E", bound=Event)


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[type[Event], list[Callable]] = defaultdict(list)

    def subscribe(self, event_type: type[E], handler: Callable[[E], None]) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event: Event) -> None:
        for handler in self._handlers[type(event)]:
            handler(event)
