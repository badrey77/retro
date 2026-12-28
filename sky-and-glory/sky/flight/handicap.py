"""How much help a pilot gets with the ammunition. It only concerns the player's aircraft."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Handicap:
    name: str
    text: str
    ammunition: int = 1            # times the real amount
    can_rearm: bool = True         # may fly home for new ammunition and repairs
    is_unlimited: bool = False


HANDICAPS = (Handicap("Ace", "Real ammunition, no rearming", can_rearm=False),
             Handicap("Veteran", "Real ammunition, fly home to rearm"),
             Handicap("Pilot", "Three times the ammunition, fly home to rearm", 3),
             Handicap("Cadet", "Unlimited ammunition, fly home for repairs", is_unlimited=True))
USUAL = 1      # the one to start with
