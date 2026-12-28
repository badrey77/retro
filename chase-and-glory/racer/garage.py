"""What makes one car different from another: paint, stats and the power-ups that change them."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from random import Random

from .config import CarSpec
from .money import Money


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

    @classmethod
    def clamped(cls, *values: int) -> "CarStats":
        return cls(*(max(cls.MIN, min(cls.MAX, value)) for value in values))

    @property
    def total(self) -> int:
        return self.speed + self.acceleration + self.steadiness

    def __getitem__(self, stat: Stat) -> int:
        return getattr(self, stat.name.lower())

    def apply_to(self, base: CarSpec) -> CarSpec:
        def scale(value: int, per_point: float) -> float:
            return 1 + (value - self.AVERAGE) * per_point

        return replace(base,
                       max_speed=base.max_speed * scale(self.speed, 0.024),
                       acceleration=base.acceleration * scale(self.acceleration, 0.075),
                       grip=base.grip * scale(self.steadiness, 0.07))


class PermanentPowerUp(Enum):
    """Chosen before the start and active all race. Most trade stats, the last ones have a talent instead."""

    LIGHTNING = ("Lightning", (3, 0, -2))    # speed, acceleration, steadiness
    COMET = ("Comet", (3, -2, 0))
    FLAME = ("Flame", (-2, 3, 0))
    FEATHER = ("Feather", (0, 3, -2))
    ROCK = ("Rock", (0, -2, 3))
    ANCHOR = ("Anchor", (-2, 0, 3))
    ROCKET = ("Rocket", (4, -1, -2))
    BULL = ("Bull", (-1, 4, -2))
    SPIDER = ("Spider", (-2, -1, 4))
    MAGNET = ("Magnet", (0, 0, 0), ("Coins fly to you",))
    CLOVER = ("Clover", (0, 0, 0), ("Boosts last", "half as long again"))
    ARMOR = ("Armor", (0, 0, 0), ("Crashes hardly", "slow you down"))

    def __init__(self, label: str, effects: tuple[int, int, int], talent: tuple[str, ...] = ()) -> None:
        self.label = label
        self.effects = dict(zip(Stat, effects))
        self.talent = talent    # what it does besides changing stats, in short lines

    @property
    def icon(self) -> str:
        return self.name.lower()

    def effect_on(self, stat: Stat) -> int:
        return self.effects[stat]


@dataclass(frozen=True)
class Loadout:
    """An immutable choice of different power-ups."""

    power_ups: tuple[PermanentPowerUp, ...] = ()

    LIMIT = 3

    def __post_init__(self) -> None:
        if len(self.power_ups) > self.LIMIT:
            raise ValueError(f"At most {self.LIMIT} power-ups can be chosen")
        if len(set(self.power_ups)) != len(self.power_ups):
            raise ValueError("The same power-up cannot be chosen twice")

    def __contains__(self, power_up: PermanentPowerUp) -> bool:
        return power_up in self.power_ups

    def __len__(self) -> int:
        return len(self.power_ups)

    @property
    def is_full(self) -> bool:
        return len(self) == self.LIMIT

    def toggled(self, power_up: PermanentPowerUp) -> "Loadout":
        """Add or remove a power-up."""
        if power_up in self:
            return Loadout(tuple(p for p in self.power_ups if p is not power_up))
        return Loadout((*self.power_ups, power_up))

    def applied_to(self, base: CarStats) -> CarStats:
        return CarStats.clamped(*(base[stat] + sum(p.effect_on(stat) for p in self.power_ups) for stat in Stat))

    @property
    def stats(self) -> CarStats:
        """The effect on an average car."""
        return self.applied_to(CarStats())


class Perk(Enum):
    """What makes a special car special."""

    HEAVY = "Shoves other cars aside, and crashes hardly slow it down"
    GOLDEN = "Every coin and money bag counts double"
    ALL_TERRAIN = "Hardly slows down off the road, and wears out half as fast"
    PHASING = "Drives through everything for 5 seconds at the start of each lap"
    NITRO = "Gets a free nitro at the start of each lap"

    @property
    def description(self) -> str:
        return self.value


class CarModel(Enum):
    """The cars in the shop: ordinary ones first, then the special ones, each from cheap to dear."""

    ROOKIE = ("Rookie", CarStats(5, 5, 5), Money())
    DART = ("Dart", CarStats(7, 5, 4), Money.of(gold=8))
    FOX = ("Fox", CarStats(5, 7, 4), Money.of(gold=10))
    BADGER = ("Badger", CarStats(4, 5, 8), Money.of(gold=12))
    HORNET = ("Hornet", CarStats(6, 8, 4), Money.of(gold=20))
    BISON = ("Bison", CarStats(7, 4, 7), Money.of(gold=24))
    LYNX = ("Lynx", CarStats(6, 6, 7), Money.of(gold=30))
    FALCON = ("Falcon", CarStats(8, 6, 5), Money.of(gold=35))
    MANTIS = ("Mantis", CarStats(5, 9, 6), Money.of(gold=48))
    PHANTOM = ("Phantom", CarStats(7, 7, 7), Money.of(gold=70))
    TITAN = ("Titan", CarStats(6, 4, 8), Money.of(gold=40), Perk.HEAVY)
    MIDAS = ("Midas", CarStats(6, 6, 6), Money.of(gold=45), Perk.GOLDEN)
    NOMAD = ("Nomad", CarStats(6, 5, 8), Money.of(gold=55), Perk.ALL_TERRAIN)
    SPECTRE = ("Spectre", CarStats(7, 7, 6), Money.of(gold=75), Perk.PHASING)
    BOLT = ("Bolt", CarStats(8, 8, 5), Money.of(gold=90), Perk.NITRO)

    def __init__(self, label: str, stats: CarStats, price: Money, perk: Perk | None = None) -> None:
        self.label = label
        self.stats = stats
        self.price = price
        self.perk = perk


class Upgrade(Enum):
    """Parts to fit to a car. Each level adds one point to its stat, for good."""

    ENGINE = ("Race engine", Stat.SPEED, "piston")
    TURBO = ("Turbo", Stat.ACCELERATION, "turbo")
    TYRES = ("Sport tyres", Stat.STEADINESS, "tyre")

    def __init__(self, label: str, stat: Stat, icon: str) -> None:
        self.label = label
        self.stat = stat
        self.icon = icon


@dataclass(frozen=True)
class CarBuild:
    """One car with the parts fitted to it."""

    model: CarModel = CarModel.ROOKIE
    levels: tuple[int, ...] = (0, 0, 0)    # in the order of Upgrade

    PRICES = (Money.of(gold=4), Money.of(gold=7, silver=5), Money.of(gold=14))    # of level 1, 2 and 3

    def __post_init__(self) -> None:
        if len(self.levels) != len(Upgrade) or not all(0 <= level <= len(self.PRICES) for level in self.levels):
            raise ValueError(f"Impossible upgrade levels {self.levels}")

    def level(self, upgrade: Upgrade) -> int:
        return self.levels[list(Upgrade).index(upgrade)]

    def next_price(self, upgrade: Upgrade) -> Money | None:
        """None when fully upgraded."""
        level = self.level(upgrade)
        return self.PRICES[level] if level < len(self.PRICES) else None

    @property
    def resale_value(self) -> Money:
        """Half of what the car and its parts cost."""
        spent = self.model.price.total + sum(price.total for level in self.levels for price in self.PRICES[:level])
        return Money(spent // 2)

    def upgraded(self, upgrade: Upgrade) -> "CarBuild":
        return replace(self, levels=tuple(level + (kind is upgrade) for kind, level in zip(Upgrade, self.levels)))

    @property
    def stats(self) -> CarStats:
        return CarStats.clamped(*(self.model.stats[stat] + sum(self.level(u) for u in Upgrade if u.stat is stat)
                                  for stat in Stat))

    @classmethod
    def rival_of(cls, player: "CarBuild", rng: Random) -> "CarBuild":
        """A car of nearly the player's class: money spent is an advantage, but no walkover."""
        points = player.stats.total
        models = sorted((m for m in CarModel if m.stats.total <= points and not m.perk), key=lambda m: m.stats.total)
        build = cls(rng.choice(models[-3:]))
        for _ in range((points - build.stats.total) // 2):
            open_upgrades = [u for u in Upgrade if build.next_price(u)]
            if open_upgrades:
                build = build.upgraded(rng.choice(open_upgrades))
        return build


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
    car: CarBuild = field(default_factory=CarBuild)
    driver: str = "You"

    @property
    def stats(self) -> CarStats:
        """Stats are never set directly: they follow from the car, its parts and the power-ups."""
        return self.loadout.applied_to(self.car.stats)
