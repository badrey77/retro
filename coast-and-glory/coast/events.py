from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, TypeVar

from pygame import Vector3


@dataclass(frozen=True)
class Event:
    pass


@dataclass(frozen=True)
class CountdownEvent(Event):
    remaining: int    # 0 means go


@dataclass(frozen=True)
class NearMissEvent(Event):
    points: int
    in_a_row: int


@dataclass(frozen=True)
class DriftEndedEvent(Event):
    points: int


@dataclass(frozen=True)
class BumpEvent(Event):
    place: Vector3
    force: float    # 0..1


@dataclass(frozen=True)
class CrashEvent(Event):
    velocity: Vector3
    push: Vector3    # direction and strength of the blow


@dataclass(frozen=True)
class WreckageEvent(Event):
    """A tumbling car hits something; for the ears only."""
    force: float
    breaks_glass: bool = False


@dataclass(frozen=True)
class FlowEvent(Event):
    """The flow meter is full."""


@dataclass(frozen=True)
class LandingEvent(Event):
    force: float


@dataclass(frozen=True)
class CheckpointEvent(Event):
    seconds: float
    stage: str
    note: str = ""


@dataclass(frozen=True)
class LowTimeEvent(Event):
    remaining: int


@dataclass(frozen=True)
class RunEndedEvent(Event):
    arrived: bool


@dataclass(frozen=True)
class PassengerEvent(Event):
    """The passenger says something: a request, or an answer to what came of it."""
    text: str
    is_happy: bool | None        # None: neither
    points: int = 0


@dataclass(frozen=True)
class PhotoEvent(Event):
    """The wish of a stage has come true."""
    stage: str
    is_golden: bool


@dataclass(frozen=True)
class RivalEvent(Event):
    """A rival dares the player, or a race against one is decided."""
    name: str
    text: str
    answer: str
    by_friend: bool
    is_beaten: bool | None       # None: it begins
    points: int = 0
    seconds: float = 0.0


@dataclass(frozen=True)
class SkillEvent(Event):
    """The car does what only this car can."""
    name: str


@dataclass(frozen=True)
class NewsEvent(Event):
    """The radio reports something strange."""
    text: str


@dataclass(frozen=True)
class SoundEvent(Event):
    """Something strange can be heard."""
    name: str
    volume: float


@dataclass(frozen=True)
class ShotEvent(Event):
    start: Vector3
    end: Vector3


@dataclass(frozen=True)
class SmashEvent(Event):
    """The player has run into something strange, or was hit by it."""
    kind: str
    place: Vector3
    color: tuple[int, int, int] = (255, 255, 255)


E = TypeVar("E", bound=Event)


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[type, list[Callable]] = defaultdict(list)

    def subscribe(self, kind: type[E], handler: Callable[[E], None]) -> None:
        self._handlers[kind].append(handler)

    def publish(self, event: Event) -> None:
        for handler in self._handlers[type(event)]:
            handler(event)
