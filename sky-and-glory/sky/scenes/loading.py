from __future__ import annotations

from ..ui import MUTED, draw_text
from .base import Scene
from .parts import headline


class LoadingScene(Scene):
    """Something to look at while the battle behind the title gets going."""

    def __init__(self, app) -> None:
        super().__init__(app)
        self._step = 0

    def update(self, dt: float) -> None:
        self._step += 1
        if self._step > 2:
            from .title import TitleScene
            self.app.scenes.reset(TitleScene(self.app))

    def draw(self, target) -> None:
        target.fill((24, 40, 66, 255))
        logo = headline("SKY & GLORY", 110)
        target.blit(logo, logo.get_rect(center=(640, 320)))
        draw_text(target, "Warming up the engines", (640, 430), 20, MUTED, "center")
