"""Targets on the ground and at sea, and the guns that defend them."""
from __future__ import annotations

from dataclasses import dataclass

from pygame import Vector3

from ..history import Side


@dataclass(frozen=True)
class SiteKind:
    radius: float
    height: float
    health: float
    flak: float = 0.0       # strength of its guns
    is_ship: bool = False


KINDS = {
    "hut": SiteKind(13, 9, 70), "mast": SiteKind(9, 108, 150), "dish": SiteKind(8, 9, 55), "flak": SiteKind(6, 3, 34, 1.0),
    "landing": SiteKind(13, 5, 60, 0.25, True), "freighter": SiteKind(30, 12, 150, 0.4, True), "destroyer": SiteKind(42, 16, 230, 1.3, True),
    "capital": SiteKind(105, 34, 1e9, 1.6, True)}


class Site:
    """Looks enough like an aircraft to be aimed at, and to be the shooter of a bullet."""

    is_player = False

    def __init__(self, kind: str, name: str, place: Vector3, side: Side, velocity: Vector3) -> None:
        self.kind_name, self.kind, self.name = kind, KINDS[kind], name
        self.place, self.side, self.velocity = place, side, velocity
        self.health, self.kills = self.kind.health, 0
        self.wait, self.burst = 0.0, 0
        self.since = 0.0       # seconds since it was destroyed

    @property
    def middle(self) -> Vector3:
        return self.place + Vector3(0, self.kind.height * (0.25 if self.kind_name == "mast" else 0.5), 0)

    @property
    def is_flying(self) -> bool:
        return self.health > 0

    @property
    def condition(self) -> float:
        return max(0.0, self.health / self.kind.health)

    def step(self, dt: float) -> None:
        if self.is_flying:
            self.place += self.velocity * dt
        else:
            self.since += dt
