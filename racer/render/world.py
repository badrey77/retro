from __future__ import annotations

from pygame import Surface

from ..events import CollisionEvent
from ..race import RaceSession
from .camera import Camera
from .effects import EffectsDirector
from .ground import GroundRenderer
from .pickups import CoinRenderer, HazardRenderer, PickupRenderer
from .pit import PitRenderer
from .sprites import CarRenderer, CheckpointRenderer, GhostRenderer, TreeRenderer


class WorldView:
    """Facade over everything inside the scrolling world, drawn back to front."""

    def __init__(self, session: RaceSession, screen: tuple[int, int]) -> None:
        self._session = session
        self.camera = Camera(screen, session.track.bounds)
        self._ground = GroundRenderer(session.track)
        self._cars = CarRenderer(session.cars)
        self._pit = PitRenderer(session)
        self._hazards = HazardRenderer(session)
        self._coins = CoinRenderer(session)
        self._pickups = PickupRenderer(session)
        self._checkpoints = CheckpointRenderer(session)
        self._ghost = GhostRenderer(session)
        self._trees = TreeRenderer(session.track)
        self._effects = EffectsDirector(session.cars, self._ground, session.events)
        session.events.subscribe(CollisionEvent, self._on_collision)
        self.camera.update(session.player.position, session.player.velocity, 0)
        self._ground.warm_up(self.camera.view)

    def _on_collision(self, event: CollisionEvent) -> None:
        if self._session.player in event.cars:
            self.camera.shake(event.impact / 30)

    def update(self, dt: float, alpha: float) -> None:
        position, _ = self._session.player.pose(alpha)
        self.camera.update(position, self._session.player.velocity, dt)
        self._effects.update(dt)

    def draw(self, target: Surface, alpha: float) -> None:
        self._ground.draw(target, self.camera)
        self._pit.draw_boxes(target, self.camera)
        self._checkpoints.draw(target, self.camera)
        self._hazards.draw(target, self.camera)
        self._coins.draw(target, self.camera)
        self._pickups.draw(target, self.camera)
        self._ghost.draw(target, self.camera)
        self._cars.draw(target, self.camera, alpha)
        self._effects.draw(target, self.camera)
        self._pit.draw_roof(target, self.camera)
        self._trees.draw(target, self.camera)
