"""Immutable tuning values. Distances are pixels, times are seconds, angles are radians."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


@dataclass(frozen=True)
class DisplayConfig:
    width: int = 1280
    height: int = 720
    max_fps: int = 120
    title: str = "Seeded Circuit"

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height


@dataclass(frozen=True)
class TrackConfig:
    area: tuple[int, int] = (5200, 3800)   # region the control points are scattered in
    margin: int = 700                      # scenery border around the circuit
    control_points: int = 13
    wildness: float = 0.42                 # how far straights get bent, relative to their length
    road_width: float = 180.0
    spacing: float = 14.0                  # distance between centreline points
    min_radius: float = 175.0
    min_gap: float = 80.0                  # free space between two neighbouring road sections
    min_length: float = 9000.0
    checkpoints: int = 12


@dataclass(frozen=True)
class CarSpec:
    length: float = 46.0
    width: float = 23.0
    max_speed: float = 660.0
    max_reverse: float = 160.0
    acceleration: float = 430.0
    braking: float = 780.0
    coast_drag: float = 0.22
    grip: float = 1150.0                   # maximum sideways acceleration
    handbrake_grip: float = 0.32
    turn_rate: float = 3.3
    steer_response: float = 7.0


class Difficulty(Enum):
    EASY = ("Easy", 0.76, 0.86)
    NORMAL = ("Normal", 0.86, 0.95)
    HARD = ("Hard", 0.95, 1.02)

    def __init__(self, label: str, min_skill: float, max_skill: float) -> None:
        self.label = label
        self.min_skill = min_skill
        self.max_skill = max_skill


@dataclass(frozen=True)
class RaceConfig:
    seed: str
    laps: int = 3
    opponents: int = 5
    difficulty: Difficulty = Difficulty.NORMAL
    track: TrackConfig = field(default_factory=TrackConfig)
    car: CarSpec = field(default_factory=CarSpec)
