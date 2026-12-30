"""One unit is one metre. The way leads along -z; x is to the right, y up. A heading of zero looks along the way."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DisplayConfig:
    width: int = 1280
    height: int = 720
    max_fps: int = 120
    title: str = "Bananas & Glory"

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height
