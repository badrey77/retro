"""Drivers: who they are, what they own and what they have achieved."""
from __future__ import annotations

import base64
import json
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4

from .garage import CarBuild, CarModel, CarSetup, Loadout, Paint, Upgrade
from .money import Money, Wallet
from .records import Record, RecordBook

if TYPE_CHECKING:
    from .race import RaceSession


class Garage:
    """The cars somebody owns, the one in use, and those sold, which can be bought back as they were."""

    def __init__(self, builds: tuple[CarBuild, ...] = (CarBuild(),), selected: CarModel = CarModel.ROOKIE,
                 sold: tuple[CarBuild, ...] = ()) -> None:
        self._builds = {build.model: build for build in (CarBuild(), *builds)}    # everybody has the first car
        self._sold = {build.model: build for build in sold if build.model not in self._builds}
        self._selected = selected if selected in self._builds else CarModel.ROOKIE

    @property
    def selected(self) -> CarBuild:
        return self._builds[self._selected]

    @property
    def builds(self) -> tuple[CarBuild, ...]:
        return tuple(self._builds.values())

    @property
    def sold(self) -> tuple[CarBuild, ...]:
        """In the order they were sold."""
        return tuple(self._sold.values())

    def price_of(self, model: CarModel) -> Money:
        """A sold car costs what was paid for it, a new one its list price."""
        return self._sold[model].resale_value if model in self._sold else model.price

    def owns(self, model: CarModel) -> bool:
        return model in self._builds

    def build_of(self, model: CarModel) -> CarBuild:
        """The owned or sold car with its parts, or a new one if it is still in the shop."""
        return self._builds.get(model) or self._sold.get(model) or CarBuild(model)

    def select(self, model: CarModel) -> None:
        if self.owns(model):
            self._selected = model

    def buy_car(self, model: CarModel, wallet: Wallet) -> bool:
        if self.owns(model) or not wallet.spend(self.price_of(model)):
            return False
        self._builds[model] = self._sold.pop(model, None) or CarBuild(model)
        self._selected = model
        return True

    def can_sell(self, model: CarModel) -> bool:
        """The first car stays, so that nobody ends up without one."""
        return self.owns(model) and model is not CarModel.ROOKIE

    def sell_car(self, model: CarModel, wallet: Wallet) -> bool:
        if not self.can_sell(model):
            return False
        self._sold[model] = self._builds.pop(model)
        wallet.earn(self.price_of(model))
        if self._selected is model:
            self._selected = max(self._builds.values(), key=lambda build: build.stats.total).model
        return True

    def buy_upgrade(self, model: CarModel, upgrade: Upgrade, wallet: Wallet) -> bool:
        build = self.build_of(model)
        price = build.next_price(upgrade)
        if not self.owns(model) or price is None or not wallet.spend(price):
            return False
        self._builds[model] = build.upgraded(upgrade)
        return True


@dataclass
class Career:
    races: int = 0
    wins: int = 0
    earned: int = 0    # silver, over the whole career


@dataclass
class SoundSettings:
    music: bool = True
    effects: bool = True


@dataclass(frozen=True)
class Payout:
    """What a race brought in. Coins and repairs were already settled during the race."""

    prizes: tuple[tuple[str, Money], ...]
    coins: Money
    repairs: Money

    @property
    def lines(self) -> tuple[tuple[str, Money], ...]:
        extras = (("Coins collected", self.coins), ("Repairs", -self.repairs))
        return self.prizes + tuple(line for line in extras if line[1])

    @property
    def total(self) -> Money:
        return sum((amount for _, amount in self.lines), Money())


@dataclass
class Profile:
    name: str
    avatar: int = 0                 # one of the drawn pictures
    photo: bytes | None = None      # a PNG of the player's own, used instead of the avatar
    paint: Paint = Paint.RED
    wallet: Wallet = field(default_factory=lambda: Wallet(Money.of(gold=2)))
    garage: Garage = field(default_factory=Garage)
    records: RecordBook = field(default_factory=RecordBook)
    career: Career = field(default_factory=Career)
    sound: SoundSettings = field(default_factory=SoundSettings)
    last_played: float = 0.0
    id: str = field(default_factory=lambda: uuid4().hex)

    NAME_LENGTH = 14

    def setup(self, loadout: Loadout = Loadout()) -> CarSetup:
        return CarSetup(self.paint, loadout, self.garage.selected, self.name)

    def settle(self, session: "RaceSession") -> Payout:
        """Collect the prizes of a race that has just ended for the player."""
        payout = Payout(tuple(session.rules.prizes(session)), session.collected, session.repair_costs)
        prize = sum((amount for _, amount in payout.prizes), Money())
        self.wallet.earn(prize)
        self.career.races += 1
        self.career.wins += session.player_place == 1 and len(session.cars) > 1
        self.career.earned += (prize + payout.coins).total
        self._note_fastest_lap(session)
        return payout

    def _note_fastest_lap(self, session: "RaceSession") -> None:
        key, lap = session.rules.fastest_lap_key, session.player_tracker.best_lap
        if key and lap is not None:
            best = self.records.best(key)
            if best is None or lap < best.value:
                self.records.save(key, Record(lap))

    def to_json(self) -> dict:
        return {
            "id": self.id, "name": self.name, "avatar": self.avatar, "paint": self.paint.name,
            "photo": base64.b64encode(self.photo).decode() if self.photo else None,
            "silver": self.wallet.balance.total,
            "cars": {build.model.name: list(build.levels) for build in self.garage.builds},
            "sold_cars": {build.model.name: list(build.levels) for build in self.garage.sold},
            "selected_car": self.garage.selected.model.name,
            "records": self.records.to_json(), "career": asdict(self.career), "sound": asdict(self.sound),
            "last_played": self.last_played,
        }

    @classmethod
    def from_json(cls, raw: dict) -> "Profile":
        """Raises ValueError, KeyError, TypeError or AttributeError if the data makes no sense."""
        cars, sold = (tuple(CarBuild(CarModel[name], tuple(levels)) for name, levels in raw.get(key, {}).items())
                      for key in ("cars", "sold_cars"))    # files from before cars could be bought back have no sold ones
        return cls(str(raw["name"]), int(raw["avatar"]), base64.b64decode(raw["photo"]) if raw["photo"] else None,
                   Paint[raw["paint"]], Wallet(Money(max(0, int(raw["silver"])))),
                   Garage(cars, CarModel[raw["selected_car"]], sold), RecordBook.from_json(raw["records"]),
                   Career(**raw["career"]), SoundSettings(**raw["sound"]), float(raw["last_played"]), str(raw["id"]))


class ProfileStore:
    """Keeps one file per driver. Without a folder they only live in memory."""

    LIMIT = 6

    def __init__(self, folder: Path | None = None, old_records: Path | None = None) -> None:
        self._folder = folder
        self._old_records = old_records    # from before there were profiles; the first driver inherits them
        self._profiles = self._load()

    def _load(self) -> list[Profile]:
        found = []
        for path in sorted(self._folder.glob("*.json")) if self._folder else ():
            try:
                profile = Profile.from_json(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                continue    # damaged: leave the file alone, somebody may be able to rescue it
            if profile.id == path.stem:
                found.append(profile)
        return found

    @property
    def profiles(self) -> list[Profile]:
        """Most recently used first."""
        return sorted(self._profiles, key=lambda profile: -profile.last_played)

    @property
    def is_full(self) -> bool:
        return len(self._profiles) >= self.LIMIT

    def add(self, profile: Profile) -> None:
        if not self._profiles and self._old_records:
            profile.records = RecordBook.from_json(RecordBook(self._old_records).to_json())
        self._profiles.append(profile)
        self.save(profile)

    def save(self, profile: Profile) -> None:
        profile.last_played = time.time()
        if self._folder is None:
            return
        path = self._path(profile)
        temporary = path.with_suffix(".tmp")
        try:
            self._folder.mkdir(exist_ok=True)
            temporary.write_text(json.dumps(profile.to_json()), encoding="utf-8")
            os.replace(temporary, path)
        except OSError:
            pass    # a read-only folder costs the progress, not the game

    def delete(self, profile: Profile) -> None:
        self._profiles.remove(profile)
        if self._folder:
            self._path(profile).unlink(missing_ok=True)

    def _path(self, profile: Profile) -> Path:
        return self._folder / f"{profile.id}.json"
