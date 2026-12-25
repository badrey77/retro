from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from pygame import Vector2

from ..config import CarSpec
from ..garage import CarSetup, Perk, PermanentPowerUp
from ..track.geometry import clamp
from ..track.theme import Surface
from ..track.track import GridSlot, Track
from .condition import CarCondition
from .entity import Entity
from .status import Status

if TYPE_CHECKING:
    from .controllers import Controller, Surroundings


@dataclass(frozen=True)
class CarControls:
    throttle: float = 0.0   # 0..1
    brake: float = 0.0      # 0..1, reverses when stationary
    steer: float = 0.0      # -1 left .. 1 right
    handbrake: bool = False


class Car(Entity):
    """Arcade model: the tyres cancel sideways motion up to a grip limit, beyond which the car slides."""

    SKID_SLIP = 95.0
    ROUGH = Surface("rough ground", 0.85, 0.25)    # what off-road feels like to an all-terrain car

    def __init__(self, name: str, setup: CarSetup, base_spec: CarSpec, track: Track,
                 slot: GridSlot, controller: "Controller") -> None:
        super().__init__(slot.position, slot.heading)
        self.name = name
        self.setup = setup
        self.spec = setup.stats.apply_to(base_spec)
        self.track = track
        self.controller = controller
        self.controls = CarControls()
        self.condition: CarCondition | None = None    # only in modes with wear
        self.engine_on = False
        self.statuses: list[Status] = []
        self._steer = 0.0
        self.slip = 0.0
        self._locate()

    @property
    def color(self) -> tuple[int, int, int]:
        return self.setup.paint.rgb

    @property
    def forward(self) -> Vector2:
        return Vector2(math.cos(self.heading), math.sin(self.heading))

    @property
    def right(self) -> Vector2:
        return Vector2(-math.sin(self.heading), math.cos(self.heading))

    @property
    def speed(self) -> float:
        return self.velocity.length()

    @property
    def is_skidding(self) -> bool:
        return self.slip > self.SKID_SLIP

    @property
    def is_offroad(self) -> bool:
        return self.surface is self.track.theme.offroad

    def has_perk(self, perk: Perk) -> bool:
        return self.setup.car.model.perk is perk

    @property
    def is_tough(self) -> bool:
        """Pushes others away and shrugs off crashes."""
        return self.has_perk(Perk.HEAVY) or PermanentPowerUp.ARMOR in self.setup.loadout

    @property
    def footing(self) -> Surface:
        """The surface as this car feels it."""
        return self.ROUGH if self.is_offroad and self.has_perk(Perk.ALL_TERRAIN) else self.surface

    @property
    def is_in_pit(self) -> bool:
        return self.track.is_in_pit(self.sample)

    @property
    def body_radius(self) -> float:
        return self.spec.width / 2

    def body_circles(self) -> tuple[Vector2, Vector2]:
        """The collision shape: one circle at each end of the car."""
        reach = self.forward * (self.spec.length / 2 - self.body_radius)
        return self.position + reach, self.position - reach

    def rear_wheels(self) -> tuple[Vector2, Vector2]:
        axle = self.position - self.forward * self.spec.length * 0.3
        side = self.right * self.spec.width * 0.4
        return axle - side, axle + side

    @property
    def is_frozen(self) -> bool:
        return any(status.frozen for status in self.statuses)

    @property
    def is_intangible(self) -> bool:
        return any(status.intangible for status in self.statuses)

    @property
    def driver(self) -> "Controller":
        """Whoever is at the wheel right now: the usual controller, unless a status takes over."""
        return next((status.driver for status in self.statuses if status.driver), self.controller)

    @property
    def opacity(self) -> int:
        return min((status.opacity for status in self.statuses), default=255)

    def add_status(self, status: Status) -> None:
        """Start a status; a second one of the same kind only renews the time."""
        for current in self.statuses:
            if type(current) is type(status):
                current.remaining = status.remaining
                return
        self.statuses.append(status)
        status.begin(self)

    def _drop_status(self, status: Status) -> None:
        self.statuses.remove(status)
        status.end(self)

    def drop_other_drivers(self, keep: Status) -> None:
        """Only one status at a time can be at the wheel."""
        for status in self.statuses[:]:
            if status.driver and status is not keep:
                self._drop_status(status)

    def absorb_hit(self) -> bool:
        """Use up a shield, if there is one."""
        shield = next((status for status in self.statuses if status.blocks_hit), None)
        if shield:
            self._drop_status(shield)
        return shield is not None

    def think(self, surroundings: "Surroundings", dt: float) -> None:
        if self.is_frozen:
            return
        self.controls = self.driver.decide(self, surroundings, dt) if self.engine_on else CarControls()

    def place_on_track(self, slot: GridSlot) -> None:
        self.teleport(slot.position, slot.heading)
        self._steer = self.slip = 0.0
        self._locate()

    def _locate(self) -> None:
        self.sample = self.track.sample(self.position)
        self.surface = self.track.surface_at(self.sample)

    def _simulate(self, dt: float) -> None:
        frozen = self.is_frozen
        for status in self.statuses[:]:
            if frozen and not status.frozen:
                continue    # everything else about the car pauses while time is stopped
            status.step(self, dt)
            status.remaining -= dt
            if status.remaining <= 0:
                self._drop_status(status)
        if not self.is_frozen:
            self._drive(dt)

    def _drive(self, dt: float) -> None:
        along = self.velocity.dot(self.forward)
        along = self._apply_pedals(along, dt)
        sideways = self.velocity.dot(self.right)
        self.velocity = self.forward * along + self.right * sideways
        self._turn(along, dt)
        self._apply_grip(dt)
        self._respect_pit_limit(dt)
        self.position += self.velocity * dt
        self._locate()
        if self.condition:
            self.condition.step(self, dt)
            self.spec = self.condition.spec

    def _respect_pit_limit(self, dt: float) -> None:
        if self.is_in_pit and self.speed > self.track.pit_lane.SPEED_LIMIT:
            self.velocity.scale_to_length(max(self.track.pit_lane.SPEED_LIMIT, self.speed - 1300 * dt))

    def _apply_pedals(self, along: float, dt: float) -> float:
        spec, controls = self.spec, self.controls
        power = math.prod(status.power_factor for status in self.statuses)
        along += controls.throttle * power * spec.acceleration * (1 - max(0.0, along) / spec.max_speed) * dt
        if controls.brake:
            if along > 0:
                along = max(0.0, along - controls.brake * spec.braking * self.footing.grip * dt)
            else:
                along = max(-spec.max_reverse, along - controls.brake * spec.acceleration * 0.6 * dt)
        coasting = spec.coast_drag * (1 - controls.throttle)
        handbrake = 0.7 if controls.handbrake else 0.0
        return along * math.exp(-(coasting + handbrake + self.footing.drag) * dt)

    def _turn(self, along: float, dt: float) -> None:
        spec = self.spec
        response = spec.steer_response * dt
        self._steer += clamp(self.controls.steer - self._steer, -response, response)
        rolling = clamp(along / 130, -1, 1)               # a parked car cannot turn
        calming = 1 + 0.5 * (along / spec.max_speed) ** 2  # less twitchy at speed
        boost = 1.25 if self.controls.handbrake else 1.0
        self.heading += self._steer * spec.turn_rate * rolling * boost / calming * dt

    def _apply_grip(self, dt: float) -> None:
        grip = self.spec.grip * self.footing.grip * math.prod(status.grip_factor for status in self.statuses)
        if self.controls.handbrake:
            grip *= self.spec.handbrake_grip
        sideways = self.velocity.dot(self.right)
        self.slip = abs(sideways)
        correction = min(abs(sideways) * min(1.0, 14 * dt), grip * dt)
        self.velocity -= self.right * math.copysign(correction, sideways)
