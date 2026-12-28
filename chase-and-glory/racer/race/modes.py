"""Game modes. Add one by subclassing GameMode and listing it in GAME_MODES."""
from __future__ import annotations

from abc import ABC
from random import Random

from ..entities import AggressiveController, AIController, Controller
from ..garage import CarBuild, Loadout, PermanentPowerUp
from .instant import ENDURANCE_POWER_UPS, INSTANT_POWER_UPS, Dash, InstantPowerUp
from .rules import (CheckpointRushRules, EliminationRules, EnduranceRules, LapRaceRules, RaceRules,
                    TakedownRules, TimeTrialRules)


class GameMode(ABC):
    """Which options a race has, which power-ups appear, and which rules decide it."""

    label: str
    summary: tuple[str, ...]
    icons: tuple[str, ...]                     # illustration on the mode screen
    rules: type[RaceRules]
    opponents = range(0, 8)
    uses_laps = True
    lap_choices = (1, 2, 3, 5, 10)
    default_laps = 3
    has_pit_lane = False
    has_wrecks = False                         # heavy crashes destroy cars
    uses_difficulty = True
    has_permanent_power_ups = False            # chosen before the start
    instant_power_ups: tuple[InstantPowerUp, ...] = ()    # picked up on the road
    has_coins = True
    uses_own_cars = True                       # otherwise everybody gets the same basic car
    pickup_delay = (0.4, 1.3)                  # seconds between two of them appearing

    @property
    def is_solo(self) -> bool:
        return len(self.opponents) == 1

    def opponent_count(self, wanted: int) -> int:
        return max(self.opponents[0], min(self.opponents[-1], wanted))

    def player_grid_place(self, rivals: int) -> int:
        """Starting position, counted from 0 at the front."""
        return max(rivals, 3)    # not right under the gantry

    def rival_driver(self, skill: float, rng: Random) -> Controller:
        return AIController(skill)

    def player_loadout(self, chosen: Loadout) -> Loadout:
        """What the player really races with, given what they picked."""
        return chosen if self.has_permanent_power_ups else Loadout()

    def player_car(self, owned: CarBuild) -> CarBuild:
        return owned if self.uses_own_cars else CarBuild()

    def rival_car(self, player: CarBuild, rng: Random) -> CarBuild:
        return CarBuild.rival_of(player, rng) if self.uses_own_cars else CarBuild()

    def rival_loadout(self, rng: Random) -> Loadout:
        if not self.has_permanent_power_ups:
            return Loadout()
        return Loadout(tuple(rng.sample([p for p in PermanentPowerUp if p is not PermanentPowerUp.MAGNET], Loadout.LIMIT)))


class ArcadeMode(GameMode):
    label = "Arcade"
    summary = ("Choose 3 permanent power-ups at the start,", "then grab instant ones on the track.")
    icons = ("lightning", "rock", "flame")
    rules = LapRaceRules
    has_permanent_power_ups = True
    instant_power_ups = INSTANT_POWER_UPS


class ClassicMode(GameMode):
    label = "Classic"
    summary = ("Identical cars, no power-ups.", "Only driving counts.")
    icons = ("flag",)
    rules = LapRaceRules
    uses_own_cars = False


class EliminationMode(GameMode):
    label = "Elimination"
    summary = ("Every 15 seconds the last car is out.", "Instant power-ups on the track. Be the last one left.")
    icons = ("cross", "shockwave", "shield")
    rules = EliminationRules
    opponents = range(1, 8)
    uses_laps = False
    instant_power_ups = INSTANT_POWER_UPS

    def player_grid_place(self, rivals: int) -> int:
        """Mid-field: starting last would mean being out first."""
        return rivals // 2


class EnduranceMode(GameMode):
    label = "Endurance"
    summary = ("A long race that wears your car out. Tyres expire,", "engines overheat, crashes break things. Watch the",
               "diagram and pay for repairs in the pit lane.")
    icons = ("wrench", "tyre", "flame")
    rules = EnduranceRules
    lap_choices = (8, 12, 20, 30)
    default_laps = 8
    has_pit_lane = True
    instant_power_ups = ENDURANCE_POWER_UPS
    pickup_delay = (5.0, 9.0)


class TakedownMode(GameMode):
    label = "Takedown"
    summary = ("Ram rivals hard enough to wreck them, in slow motion.", "Points for takedowns and for your place decide the race.",
               "Watch your mirrors: they hit back.")
    icons = ("takedown", "tyre", "nitro")
    rules = TakedownRules
    opponents = range(1, 8)
    has_wrecks = True
    instant_power_ups = INSTANT_POWER_UPS

    def rival_driver(self, skill: float, rng: Random) -> Controller:
        return AggressiveController(skill, rng.uniform(0.15, 0.45), rng)


class TimeTrialMode(GameMode):
    label = "Time trial"
    summary = ("Alone on the track against the ghost", "of your best lap. Records are saved.")
    icons = ("clock", "ghost")
    rules = TimeTrialRules
    has_coins = False
    opponents = range(0, 1)
    uses_difficulty = False


class CheckpointRushMode(GameMode):
    label = "Checkpoint rush"
    summary = ("The clock is running out. Each checkpoint adds", "time, but less and less. Grab a dash to keep going.")
    icons = ("clock", "flag", "dash")
    rules = CheckpointRushRules
    opponents = range(0, 1)
    uses_laps = False
    instant_power_ups = tuple(p for p in INSTANT_POWER_UPS if isinstance(p, Dash))
    pickup_delay = (6.0, 10.0)                 # rare, or the autopilot would do most of the driving


GAME_MODES: tuple[GameMode, ...] = (
    ArcadeMode(), ClassicMode(), EnduranceMode(), TakedownMode(), EliminationMode(), TimeTrialMode(), CheckpointRushMode(),
)
