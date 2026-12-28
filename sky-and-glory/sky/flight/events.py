from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

from pygame import Vector3

if TYPE_CHECKING:
    from .aircraft import Aircraft
    from .goals import Objective
    from .ground import Site


@dataclass(frozen=True)
class ShotEvent:
    shooter: "Aircraft"
    is_cannon: bool


@dataclass(frozen=True)
class HitEvent:
    target: "Aircraft"
    shooter: "Aircraft"
    place: Vector3
    is_cannon: bool


@dataclass(frozen=True)
class KillEvent:
    target: "Aircraft"
    shooter: "Aircraft | None"
    loses_wing: bool


@dataclass(frozen=True)
class CrashEvent:
    """Something reached the ground."""
    place: Vector3
    is_land: bool
    size: float


@dataclass(frozen=True)
class BombEvent:
    place: Vector3
    is_land: bool
    has_hit: bool


@dataclass(frozen=True)
class DustEvent:
    """A bullet reached the ground."""
    place: Vector3
    is_land: bool


@dataclass(frozen=True)
class FlakEvent:
    """A shell burst in the air."""
    place: Vector3


@dataclass(frozen=True)
class LaunchEvent:
    """The player's squadron dropped a bomb or fired a rocket."""
    craft: "Aircraft"
    kind: str


@dataclass(frozen=True)
class SiteEvent:
    """A target on the ground was destroyed."""
    site: "Site"


@dataclass(frozen=True)
class AmmoEvent:
    """The player is short of something."""
    what: str        # low, out, or load for the last bomb or rocket


@dataclass(frozen=True)
class GoalEvent:
    """An objective was decided."""
    objective: "Objective"


@dataclass(frozen=True)
class MessageEvent:
    text: str
    is_good: bool | None = None


class Events:
    def __init__(self) -> None:
        self._listeners: dict[type, list[Callable]] = defaultdict(list)

    def subscribe(self, kind: type, listener: Callable) -> None:
        self._listeners[kind].append(listener)

    def close(self) -> None:
        """Forget all listeners, and with them everything that was drawn for this battle."""
        self._listeners.clear()

    def emit(self, event) -> None:
        for listener in self._listeners[type(event)]:
            listener(event)
