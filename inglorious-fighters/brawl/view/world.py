from __future__ import annotations

from ..fight import CallEvent, FallEvent, HitEvent, Match
from .arenas import arena_of
from .camera import Camera
from .effects import Effects
from .figure import Figures, colors_of
from .stage import Stage


class World:
    """Shows a match in the ring."""

    def __init__(self, stage: Stage, match: Match, aside: float = 0.0) -> None:
        self._stage, self._match, self._styles = stage, match, tuple(f.style for f in match.fighters)
        self._colors = colors_of(self._styles)
        self._arena, self._figures, self._effects = arena_of(stage, match.place), Figures(stage, self._styles), Effects(stage)
        self.camera, self._light, self._time = Camera(match, aside), self._arena.light, 0.0

    def show(self, event) -> None:
        self._effects.show(event)
        if isinstance(event, HitEvent) and not event.is_guarded:
            self.camera.jolt(0.9 if event.is_heavy else 0.35)
            self._arena.excite(0.5 if event.is_heavy else 0.12)
        elif isinstance(event, FallEvent) and event.is_hard:
            self.camera.jolt(0.8)
            self._arena.excite(0.5)
        elif isinstance(event, CallEvent) and event.key in ("ko", "out", "win", "match"):
            self._arena.excite(1.6)

    def update(self, dt: float, fight_dt: float | None = None) -> None:
        """The second time is that of the fight, which may be slower."""
        self._time += dt
        self.camera.update(self._match, dt)
        self._effects.update(dt if fight_dt is None else fight_dt)

    def draw(self, share: float = 1.0) -> None:
        self._figures.place([(f.body_between(share), f.style, color) for f, color in zip(self._match.fighters, self._colors)])
        self._stage.cast_shadows(self._light, self._draw_shadows)
        eye = self.camera.eye
        self._stage.look(eye, self._light)
        self._stage.draw_sky(self._light, self._time)
        self._arena.draw(self._time)
        self._figures.draw()
        self._effects.draw(eye)

    def _draw_shadows(self) -> None:
        self._arena.draw_shadow()
        self._figures.draw_shadow()
