"""What makes one car different from another: paint, stats and the power-ups that change them."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum

from .config import CarSpec


class Stat(Enum):
    SPEED = "Speed"
    ACCELERATION = "Acceleration"
    STEADINESS = "Road steadiness"

    @property
    def label(self) -> str:
        return self.value


@dataclass(frozen=True)
class CarStats:
    """Three values on a 1 to 10 scale. All fives gives the base CarSpec."""

    speed: int = 5
    acceleration: int = 5
    steadiness: int = 5    # how firmly the car holds the road

    MIN, MAX, AVERAGE = 1, 10, 5    # unannotated, so these are constants and not fields

    def __post_init__(self) -> None:
        for stat in Stat:
            if not self.MIN <= self[stat] <= self.MAX:
                raise ValueError(f"{stat.label} must be between {self.MIN} and {self.MAX}, got {self[stat]}")

    def __getitem__(self, stat: Stat) -> int:
        return getattr(self, stat.name.lower())

    def apply_to(self, base: CarSpec) -> CarSpec:
        def scale(value: int, per_point: float) -> float:
            return 1 + (value - self.AVERAGE) * per_point

        return replace(base,
                       max_speed=base.max_speed * scale(self.speed, 0.024),
                       acceleration=base.acceleration * scale(self.acceleration, 0.075),
                       grip=base.grip * scale(self.steadiness, 0.07))


class PowerUp(Enum):
    """Each one trades a stat for another. The six cover every possible trade."""

    LIGHTNING = ("Lightning", Stat.SPEED, Stat.STEADINESS)
    COMET = ("Comet", Stat.SPEED, Stat.ACCELERATION)
    FLAME = ("Flame", Stat.ACCELERATION, Stat.SPEED)
    FEATHER = ("Feather", Stat.ACCELERATION, Stat.STEADINESS)
    ROCK = ("Rock", Stat.STEADINESS, Stat.ACCELERATION)
    ANCHOR = ("Anchor", Stat.STEADINESS, Stat.SPEED)

    def __init__(self, label: str, raises: Stat, lowers: Stat) -> None:
        self.label = label
        self.raises = raises
        self.lowers = lowers

    @property
    def bonus(self) -> int:
        return 3

    @property
    def penalty(self) -> int:
        return 2

    def effect_on(self, stat: Stat) -> int:
        return self.bonus * (stat is self.raises) - self.penalty * (stat is self.lowers)


@dataclass(frozen=True)
class Loadout:
    """An immutable choice of different power-ups."""

    power_ups: tuple[PowerUp, ...] = ()

    LIMIT = 3

    def __post_init__(self) -> None:
        if len(self.power_ups) > self.LIMIT:
            raise ValueError(f"At most {self.LIMIT} power-ups can be chosen")
        if len(set(self.power_ups)) != len(self.power_ups):
            raise ValueError("The same power-up cannot be chosen twice")

    def __contains__(self, power_up: PowerUp) -> bool:
        return power_up in self.power_ups

    def __len__(self) -> int:
        return len(self.power_ups)

    @property
    def is_full(self) -> bool:
        return len(self) == self.LIMIT

    def toggled(self, power_up: PowerUp) -> "Loadout":
        """Add or remove a power-up."""
        if power_up in self:
            return Loadout(tuple(p for p in self.power_ups if p is not power_up))
        return Loadout((*self.power_ups, power_up))

    @property
    def stats(self) -> CarStats:
        def total(stat: Stat) -> int:
            value = CarStats.AVERAGE + sum(p.effect_on(stat) for p in self.power_ups)
            return max(CarStats.MIN, min(CarStats.MAX, value))

        return CarStats(*(total(stat) for stat in Stat))


class Paint(Enum):
    RED = ("Red", (214, 40, 48))
    ORANGE = ("Orange", (236, 116, 40))
    YELLOW = ("Yellow", (236, 180, 40))
    GREEN = ("Green", (54, 168, 106))
    TEAL = ("Teal", (32, 164, 172))
    BLUE = ("Blue", (52, 128, 214))
    PURPLE = ("Purple", (150, 86, 196))
    PINK = ("Pink", (236, 110, 160))
    WHITE = ("White", (240, 240, 240))
    GRAPHITE = ("Graphite", (60, 66, 80))

    def __init__(self, label: str, rgb: tuple[int, int, int]) -> None:
        self.label = label
        self.rgb = rgb


@dataclass(frozen=True)
class CarSetup:
    paint: Paint = Paint.RED
    loadout: Loadout = field(default_factory=Loadout)

    @property
    def stats(self) -> CarStats:
        """Stats are never set directly: they follow from the power-ups."""
        return self.loadout.stats
