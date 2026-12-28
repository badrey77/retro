"""Silver and gold, and the wallet that holds them."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Money:
    """An amount counted in silver. Ten silver make one gold."""

    total: int = 0    # negative amounts are used for costs

    SILVER_PER_GOLD = 10

    @classmethod
    def of(cls, gold: int = 0, silver: int = 0) -> "Money":
        return cls(gold * cls.SILVER_PER_GOLD + silver)

    @property
    def gold(self) -> int:
        return abs(self.total) // self.SILVER_PER_GOLD

    @property
    def silver(self) -> int:
        return abs(self.total) % self.SILVER_PER_GOLD

    def __add__(self, other: "Money") -> "Money":
        return Money(self.total + other.total)

    def __sub__(self, other: "Money") -> "Money":
        return Money(self.total - other.total)

    def __neg__(self) -> "Money":
        return Money(-self.total)

    def __bool__(self) -> bool:
        return self.total != 0

    def __str__(self) -> str:
        parts = [f"{amount} {name}" for amount, name in ((self.gold, "gold"), (self.silver, "silver")) if amount]
        return ("-" if self.total < 0 else "") + (" ".join(parts) or "0 silver")


class Wallet:
    """Can never go below zero."""

    def __init__(self, balance: Money = Money()) -> None:
        self.balance = balance

    def can_afford(self, price: Money) -> bool:
        return self.balance >= price

    def earn(self, amount: Money) -> None:
        self.balance += amount

    def spend(self, price: Money) -> bool:
        """Pay in full, or not at all."""
        if not self.can_afford(price):
            return False
        self.balance -= price
        return True


class RepairBill:
    """Charges work as it is done, one silver at a time, until the money runs out.

    Without a wallet the work is free: rivals have sponsors.
    """

    def __init__(self, wallet: Wallet | None = None) -> None:
        self._wallet = wallet
        self._owed = 0.0
        self.paid = Money()
        self.is_refused = wallet is not None and not wallet.can_afford(Money(1))

    def charge(self, silver: float) -> bool:
        """Add some work to the bill. False once it can no longer be paid."""
        if self._wallet is None:
            return True
        self._owed += silver
        while self._owed >= 1 and not self.is_refused:
            if self._wallet.spend(Money(1)):
                self._owed -= 1
                self.paid += Money(1)
            else:
                self.is_refused = True
        return not self.is_refused
