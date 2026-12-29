"""One unit is one metre. Fights run in steps of a sixtieth of a second, called frames, whatever the screen does."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DisplayConfig:
    width: int = 1280
    height: int = 720
    max_fps: int = 120
    title: str = "Inglorious Fighters"

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height


FRAME = 1 / 60
RING_HEIGHT = 0.7     # above the ground around it
