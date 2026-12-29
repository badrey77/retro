"""What happens in a fight, for everybody who shows it or makes it heard."""
from __future__ import annotations

from dataclasses import dataclass

from pygame import Vector3


@dataclass(frozen=True)
class HitEvent:
    place: Vector3
    way: Vector3
    damage: int
    is_guarded: bool
    is_counter: bool
    is_heavy: bool
    by: int              # which fighter hit, 0 or 1


@dataclass(frozen=True)
class SwingEvent:
    is_heavy: bool
    by: int


@dataclass(frozen=True)
class StepEvent:
    place: Vector3


@dataclass(frozen=True)
class FallEvent:
    place: Vector3
    is_hard: bool


@dataclass(frozen=True)
class GrabEvent:
    is_escaped: bool


@dataclass(frozen=True)
class CallEvent:
    """The referee: round, fight, ko, out, time, draw, win, match."""
    key: str
