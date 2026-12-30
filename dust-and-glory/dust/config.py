"""One unit is one metre. The street runs from south (+z) to north (-z); west is -x, east is +x."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DisplayConfig:
    width: int = 1280
    height: int = 720
    max_fps: int = 120
    title: str = "Dust & Glory"

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height
