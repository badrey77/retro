from __future__ import annotations

from dataclasses import dataclass, field

from ..config import CarSpec, Difficulty, TrackConfig
from ..garage import CarSetup
from ..track.theme import Theme
from .modes import GAME_MODES, GameMode


@dataclass(frozen=True)
class RaceConfig:
    """Everything chosen before a race."""

    seed: str
    laps: int = 3
    opponents: int = 5
    difficulty: Difficulty = Difficulty.NORMAL
    mode: GameMode = GAME_MODES[0]
    player: CarSetup = field(default_factory=CarSetup)
    landscape: Theme | None = None                   # None: the seed decides
    track: TrackConfig = field(default_factory=TrackConfig)
    car: CarSpec = field(default_factory=CarSpec)    # shared base, before power-ups
