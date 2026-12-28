"""The cars to choose from. Each is best at something."""
from __future__ import annotations

from dataclasses import dataclass

from .skills import Dash, Leap, Skill, SlowMotion
from .vehicles import Vehicle


@dataclass(frozen=True)
class Model:
    name: str
    vehicle: Vehicle
    paint: tuple[int, int, int]
    line: str
    ability: str
    about: str                       # what the ability does
    top: float = 690.0
    acceleration: float = 300.0
    sideways: float = 285.0          # fastest change of lane
    push: float = 0.42               # how much bends press outwards
    rough: float = 250.0             # speed beside the road from which it is slowed down
    voice: float = 1.0               # pitch of the engine
    skill: type[Skill] | None = None
    drift_flow: float = 1.0          # how fast drifts fill the flow meter
    keeps_speed: bool = False        # in drifts
    is_towed: bool = False           # pulled along by a slipstream
    rams: bool = False               # pushes light cars away
    is_surefooted: bool = False      # slime does not matter

    @property
    def stats(self) -> tuple[tuple[str, float], ...]:
        """From 0 to 1, for the bars."""
        return (("Top speed", (self.top - 640) / 120), ("Acceleration", (self.acceleration - 200) / 230),
                ("Handling", (self.sideways / self.push - 560) / 260), ("Off-road", (self.rough - 170) / 420))


STELLA = Model("Stella", Vehicle.ROADSTER, (222, 36, 44), "The one it all began with", "All-rounder", "Good at everything, and no bad habits.")

MODELS = (
    STELLA,
    Model("Spear", Vehicle.SPEAR, (40, 110, 220), "Built for the long straight", "Slipstream", "Cars ahead pull it along, and fill the flow meter twice as fast.",
          top=745, acceleration=245, sideways=272, voice=0.92, is_towed=True),
    Model("Sidewinder", Vehicle.SIDEWINDER, (255, 132, 28), "Never seen from the front", "Drift king", "Loses no speed in drifts, and they fill the flow meter twice as fast.",
          top=680, acceleration=315, sideways=280, push=0.45, voice=1.04, drift_flow=2.0, keeps_speed=True),
    Model("Bison", Vehicle.BISON, (62, 128, 84), "Has the right of way", "Bull bar", "Pushes cars and vans off the road instead of crashing into them.",
          top=670, acceleration=265, sideways=262, rough=390, voice=0.74, rams=True),
    Model("Scarab", Vehicle.SCARAB, (250, 200, 40), "Roads are only a suggestion", "All-terrain", "Fast on grass, sand and snow. Slime does not bother it.",
          top=672, acceleration=330, sideways=290, rough=570, voice=0.88, is_surefooted=True),
    Model("Hopper", Vehicle.HOPPER, (86, 206, 176), "From the days of tail fins", "Leap", "Jumps over everything on the road.",
          top=680, acceleration=290, sideways=280, voice=0.97, skill=Leap),
    Model("Bolt", Vehicle.BOLT, (238, 240, 246), "Silent, until you press the button", "Dash", "A short burst far beyond its top speed.",
          top=672, acceleration=400, sideways=285, voice=1.2, skill=Dash),
    Model("Chrono", Vehicle.CHRONO, (134, 104, 214), "Always on time", "Slow motion", "Slows down the world, so there is time to think.",
          top=688, acceleration=285, sideways=292, voice=0.94, skill=SlowMotion),
)


def model_of(name: str) -> Model:
    return next((model for model in MODELS if model.name == name), STELLA)
