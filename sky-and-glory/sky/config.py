"""One unit is one metre, times are seconds, angles are radians. x points north, y up and z east."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DisplayConfig:
    width: int = 1280
    height: int = 720
    max_fps: int = 120
    title: str = "Sky & Glory"

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height


GRAVITY = 9.81
KMH, MPH, FEET = 3.6, 2.23694, 3.28084
