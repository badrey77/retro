"""What happens, for everybody who shows it or makes it heard."""
from __future__ import annotations

from dataclasses import dataclass

from pygame import Vector3


@dataclass(frozen=True)
class ShotEvent:
    """The player fires. stuff: what was hit; empty for the sky, "person" for somebody."""
    start: Vector3
    end: Vector3
    stuff: str
    is_extra: bool = False       # one more pellet of the same shot


@dataclass(frozen=True)
class HitEvent:
    """Somebody has been hit. part: head, body, hand, hat."""
    person: object
    part: str
    place: Vector3
    points: int
    note: str = ""


@dataclass(frozen=True)
class EnemyShotEvent:
    place: Vector3


@dataclass(frozen=True)
class BreakEvent:
    prop: object
    points: int


@dataclass(frozen=True)
class CatchEvent:
    """Something that came flying was shot."""
    key: str
    place: Vector3
    points: int
    note: str = ""


@dataclass(frozen=True)
class BlastEvent:
    place: Vector3
    reach: float


@dataclass(frozen=True)
class TimeEvent:
    """Seconds are won or lost, in time attack."""
    seconds: float
    place: Vector3 | None = None
    note: str = ""


@dataclass(frozen=True)
class ThudEvent:
    place: Vector3


@dataclass(frozen=True)
class CueEvent:
    """click, reload, loaded, hurt, life, wave, scene, clear, over, last, bell, draw, foul, won, cannon, fuse, fire, crash, thunder, perfect, hurry"""
    key: str
