from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from .run import Run


@dataclass(frozen=True)
class Controls:
    throttle: float = 0.0
    brake: float = 0.0
    steer: float = 0.0      # -1 left .. 1 right
    slide: bool = False     # starts a drift without the brake
    skill: bool = False     # the button for what only this car can do


class Driver(ABC):
    @abstractmethod
    def decide(self, run: "Run") -> Controls: ...


class KeyboardDriver(Driver):
    def decide(self, run: "Run") -> Controls:
        keys = pygame.key.get_pressed()

        def held(*wanted: int) -> bool:
            return any(keys[key] for key in wanted)

        return Controls(float(held(pygame.K_UP, pygame.K_w)), float(held(pygame.K_DOWN, pygame.K_s)),
                        held(pygame.K_RIGHT, pygame.K_d) - held(pygame.K_LEFT, pygame.K_a), held(pygame.K_SPACE),
                        held(pygame.K_e, pygame.K_LCTRL, pygame.K_RCTRL))
