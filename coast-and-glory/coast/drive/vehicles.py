from __future__ import annotations

from enum import Enum


class Vehicle(Enum):
    """Everything on wheels, with length, width and height."""

    ROADSTER = (46, 23, 11)
    HATCH = (42, 22, 13)
    SALOON = (47, 23, 12)
    COUPE = (46, 23, 11)
    WAGON = (47, 23, 15)
    VAN = (54, 25, 24)
    TRUCK = (118, 28, 40)
    BUS = (112, 28, 34)
    SPEAR = (48, 22, 10)
    SIDEWINDER = (47, 24, 12)
    BISON = (48, 25, 17)
    SCARAB = (45, 25, 15)
    HOPPER = (49, 23, 12)
    BOLT = (46, 23, 10)
    CHRONO = (46, 24, 11)
    SAUCER = (44, 26, 16)
    GANGSTER = (52, 23, 15)
    POLICE = (47, 23, 16)
    HAULER = (118, 28, 41)

    def __init__(self, length: float, width: float, height: float) -> None:
        self.length, self.width, self.height = length, width, height

    @property
    def is_heavy(self) -> bool:
        return self.length > 60
