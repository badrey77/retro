"""Instant power-ups: they act the moment a car touches them."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from pygame import Vector2

from ..entities import Car, DashAutopilot
from ..entities.status import Dashing, Ghostly, Nitro, Shielded, Status, TimeStopped, Zapped
from ..garage import PermanentPowerUp
from ..money import Money
from .hazards import OilSlick


@dataclass(frozen=True)
class Outcome:
    """What it did besides changing the car that used it."""
    hit: tuple[Car, ...] = ()
    blocked: tuple[Car, ...] = ()
    money: Money = Money()
    dropped: tuple[OilSlick, ...] = ()


class InstantPowerUp(ABC):
    label: str
    icon: str
    color: tuple[int, int, int]
    weight: int    # how often it appears, relative to the others

    @abstractmethod
    def use(self, user: Car, cars: list[Car]) -> Outcome: ...


class Boost(InstantPowerUp):
    """Helps whoever picks it up by giving them a status."""

    CLOVER_BONUS = 1.5

    def use(self, user: Car, cars: list[Car]) -> Outcome:
        status = self._new_status()
        if PermanentPowerUp.CLOVER in user.setup.loadout:
            status.prolong(self.CLOVER_BONUS)
        user.add_status(status)
        return Outcome()

    @abstractmethod
    def _new_status(self) -> Status: ...


class Attack(InstantPowerUp):
    """Hinders the other cars, unless a shield absorbs it."""

    def use(self, user: Car, cars: list[Car]) -> Outcome:
        targets = [car for car in cars if car is not user and self._reaches(user, car)]
        blocked = tuple(car for car in targets if car.absorb_hit())
        hit = tuple(car for car in targets if car not in blocked)
        for car in hit:
            self._strike(user, car)
        return Outcome(hit, blocked)

    @abstractmethod
    def _reaches(self, user: Car, other: Car) -> bool: ...

    @abstractmethod
    def _strike(self, user: Car, other: Car) -> None: ...


class Dash(Boost):
    label, icon, color, weight = "Dash", "dash", (255, 150, 50), 5

    def _new_status(self) -> Status:
        return Dashing(DashAutopilot())


class Shield(Boost):
    label, icon, color, weight = "Shield", "shield", (90, 190, 255), 3

    def _new_status(self) -> Status:
        return Shielded()


class Ghost(Boost):
    label, icon, color, weight = "Ghost", "ghost", (206, 196, 255), 2

    def _new_status(self) -> Status:
        return Ghostly()


class TimeStop(Attack):
    label, icon, color, weight = "Time stop", "clock", (150, 226, 240), 1

    def _reaches(self, user: Car, other: Car) -> bool:
        return not other.is_frozen

    def _strike(self, user: Car, other: Car) -> None:
        other.add_status(TimeStopped())


class Shockwave(Attack):
    label, icon, color, weight = "Shockwave", "shockwave", (255, 110, 150), 2
    RADIUS = 340.0
    PUSH = 260.0
    SPEED_KEPT = 0.55

    def _reaches(self, user: Car, other: Car) -> bool:
        return not other.is_intangible and user.position.distance_to(other.position) < self.RADIUS

    def _strike(self, user: Car, other: Car) -> None:
        away = other.position - user.position
        direction = away.normalize() if away.length_squared() else Vector2(1, 0)
        other.velocity = other.velocity * self.SPEED_KEPT + direction * self.PUSH


class NitroBottle(Boost):
    label, icon, color, weight = "Nitro", "nitro", (255, 96, 60), 4

    def _new_status(self) -> Status:
        return Nitro()


class Zap(Attack):
    """Strikes the next car ahead in the race, or the one behind if there is nobody ahead."""

    label, icon, color, weight = "Zap", "zap", (255, 226, 90), 2
    SPEED_KEPT = 0.6

    def use(self, user: Car, cars: list[Car]) -> Outcome:
        place = cars.index(user)
        order = [*reversed(cars[:place]), *cars[place + 1:]]    # nearest rival ahead first
        target = next((car for car in order if self._reaches(user, car)), None)
        return super().use(user, [user, target]) if target else Outcome()

    def _reaches(self, user: Car, other: Car) -> bool:
        return not other.is_intangible

    def _strike(self, user: Car, other: Car) -> None:
        other.velocity *= self.SPEED_KEPT
        other.add_status(Zapped())


class OilCan(InstantPowerUp):
    """Leaves a slick behind the car."""

    label, icon, color, weight = "Oil slick", "oil", (150, 130, 190), 3
    BEHIND = 62.0

    def use(self, user: Car, cars: list[Car]) -> Outcome:
        return Outcome(dropped=(OilSlick(user.position - user.forward * self.BEHIND, user),))


class MoneyBag(InstantPowerUp):
    label, icon, color, weight = "Money bag", "moneybag", (120, 200, 110), 2
    VALUE = Money(5)

    def use(self, user: Car, cars: list[Car]) -> Outcome:
        return Outcome(money=self.VALUE)


class RepairKit(InstantPowerUp):
    """Mends the worst parts a little, without a stop at the shop."""

    label, icon, color, weight = "Repair kit", "wrench", (110, 200, 220), 3
    PORTIONS, PORTION = 2, 0.3

    def use(self, user: Car, cars: list[Car]) -> Outcome:
        if user.condition:
            for _ in range(self.PORTIONS):
                user.condition.repair(self.PORTION)
        return Outcome()


INSTANT_POWER_UPS: tuple[InstantPowerUp, ...] = (
    Dash(), Shield(), Ghost(), TimeStop(), Shockwave(), NitroBottle(), Zap(), OilCan(), MoneyBag(),
)
ENDURANCE_POWER_UPS: tuple[InstantPowerUp, ...] = (RepairKit(), NitroBottle())
