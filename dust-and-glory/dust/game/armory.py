"""What can be bought with the pay: guns, and what makes them better."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Arm:
    key: str
    name: str
    text: str
    price: int
    room: int
    pause: float            # seconds between two shots
    reload: float
    power: float = 1.0      # what a boss loses with one hit
    spread: float = 0.0     # degrees; more than one pellet
    more: int = 1           # rounds that a larger magazine brings


ARMS = (
    Arm("colt", "Peacemaker", "The gun you came with. Six honest bullets.", 0, 6, 0.13, 0.62),
    Arm("schofield", "Schofield", "It breaks open at the top. Nobody loads faster.", 400, 6, 0.12, 0.34),
    Arm("navies", "Two Navies", "One in each hand: twelve shots before you reload.", 900, 12, 0.10, 1.00, more=2),
    Arm("dragoon", "Dragoon", "A horse pistol, slow and heavy. Bosses lose twice as much.", 1300, 6, 0.26, 0.80, 2.0),
    Arm("coach", "Coach gun", "Two barrels that hit everybody in a wide circle. Friends, too.", 1600, 2, 0.20, 0.50, 2.0, 2.6),
    Arm("yellow", "Yellow Boy", "The rifle from Winchester. Fifteen rounds, and strong.", 2400, 15, 0.20, 1.15, 1.5, more=3))


@dataclass(frozen=True)
class Upgrade:
    key: str
    name: str
    text: str
    prices: tuple[int, ...] = (150, 350, 700)


UPGRADES = (
    Upgrade("load", "Quick hands", "Loads faster"),
    Upgrade("room", "More rounds", "More shots before you reload"),
    Upgrade("powder", "Strong powder", "Bosses lose more with every hit"),
    Upgrade("sight", "Fine sights", "A near miss still hits"))
VEST = Upgrade("vest", "Leather vest", "One star more, with every gun", (500, 1200))


def arm_of(key: str) -> Arm:
    return next((a for a in ARMS if a.key == key), ARMS[0])


@dataclass(frozen=True)
class Loadout:
    """What the player takes along."""
    arm: Arm = ARMS[0]
    levels: dict[str, int] = field(default_factory=dict)      # of the upgrades of this gun
    vest: int = 0

    def level(self, key: str) -> int:
        return self.levels.get(key, 0)

    @property
    def room(self) -> int:
        return self.arm.room + self.arm.more * self.level("room")

    @property
    def reload(self) -> float:
        return self.arm.reload * 0.84 ** self.level("load")

    @property
    def power(self) -> float:
        return self.arm.power + 0.5 * self.level("powder")

    @property
    def sight(self) -> float:
        """How much larger everybody is for a bullet."""
        return 1.0 + 0.45 * self.level("sight")


PLAIN = Loadout()


class Locker:
    """The money and everything that was bought with it."""

    def __init__(self) -> None:
        self.money, self.worn, self.vest = 0, ARMS[0].key, 0
        self.owned: dict[str, dict[str, int]] = {ARMS[0].key: {}}       # guns, and the levels of their upgrades

    def read(self, data: dict) -> None:
        self.money, self.vest = max(0, int(data["money"])), max(0, min(len(VEST.prices), int(data.get("vest", 0))))
        known = {a.key for a in ARMS}
        self.owned = {ARMS[0].key: {}} | {str(k): {u.key: max(0, min(len(u.prices), int(levels.get(u.key, 0)))) for u in UPGRADES} for k, levels in data["guns"].items() if k in known}
        self.worn = data["worn"] if data.get("worn") in self.owned else ARMS[0].key

    def written(self) -> dict:
        return {"money": self.money, "worn": self.worn, "vest": self.vest, "guns": self.owned}

    @property
    def loadout(self) -> Loadout:
        return Loadout(arm_of(self.worn), dict(self.owned[self.worn]), self.vest)

    def loadout_of(self, key: str) -> Loadout:
        return Loadout(arm_of(key), dict(self.owned.get(key, {})), self.vest)

    def price(self, upgrade: Upgrade, gun: str = "") -> int | None:
        """Of the next level; None when there is no more."""
        level = self.vest if upgrade is VEST else self.owned.get(gun, {}).get(upgrade.key, 0)
        return upgrade.prices[level] if level < len(upgrade.prices) else None

    def buy_gun(self, key: str) -> bool:
        """Buy it, or take it if it is already there."""
        if key not in self.owned:
            if self.money < arm_of(key).price:
                return False
            self.money -= arm_of(key).price
            self.owned[key] = {}
        self.worn = key
        return True

    def buy(self, upgrade: Upgrade, gun: str = "") -> bool:
        price = self.price(upgrade, gun)
        if price is None or price > self.money or upgrade is not VEST and gun not in self.owned:
            return False
        self.money -= price
        if upgrade is VEST:
            self.vest += 1
        else:
            self.owned[gun][upgrade.key] = self.owned[gun].get(upgrade.key, 0) + 1
        return True
