"""One unit is one metre. The drummer sits at the origin and looks along -z, towards the crowd; x is to the right, y up."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DisplayConfig:
    width: int = 1280
    height: int = 720
    max_fps: int = 120
    title: str = "Rock & Glory"

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height
