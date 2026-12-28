"""Ten units are about one metre, times are seconds, angles are radians."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DisplayConfig:
    width: int = 1280
    height: int = 720
    max_fps: int = 120
    title: str = "Coast & Glory"

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height


TO_KMH = 0.42
