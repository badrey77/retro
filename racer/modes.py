"""Game modes. Add one by subclassing GameMode and listing it in GAME_MODES."""
from __future__ import annotations

from abc import ABC, abstractmethod
from random import Random

from .garage import Loadout, PowerUp


class GameMode(ABC):
    label: str
    summary: tuple[str, ...]
    has_power_ups: bool

    @abstractmethod
    def player_loadout(self, chosen: Loadout) -> Loadout:
        """What the player really races with, given what they picked."""

    @abstractmethod
    def rival_loadout(self, rng: Random) -> Loadout: ...


class ArcadeMode(GameMode):
    label = "Arcade"
    summary = ("Pick up to 3 power-ups before the start.", "Rivals bring their own.")
    has_power_ups = True

    def player_loadout(self, chosen: Loadout) -> Loadout:
        return chosen

    def rival_loadout(self, rng: Random) -> Loadout:
        return Loadout(tuple(rng.sample(list(PowerUp), Loadout.LIMIT)))


class ClassicMode(GameMode):
    label = "Classic"
    summary = ("Identical cars, no power-ups.", "Only driving counts.")
    has_power_ups = False

    def player_loadout(self, chosen: Loadout) -> Loadout:
        return Loadout()

    def rival_loadout(self, rng: Random) -> Loadout:
        return Loadout()


GAME_MODES: tuple[GameMode, ...] = (ArcadeMode(), ClassicMode())
