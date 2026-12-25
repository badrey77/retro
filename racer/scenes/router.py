from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ..modes import GameMode
from ..race import RaceConfig
from ..track import Track
from .menu import MenuScene
from .mode_select import ModeSelectScene
from .power_ups import PowerUpScene
from .race import RaceScene

if TYPE_CHECKING:
    from ..app import Application


class SceneRouter:
    """The one place that knows which screen follows which, so scenes need not import each other."""

    def __init__(self, app: "Application") -> None:
        self._app = app

    def show_modes(self, config: RaceConfig) -> None:
        self._app.scenes.reset(ModeSelectScene(self._app, config))

    def show_setup(self, config: RaceConfig, mode: GameMode | None = None, track: Track | None = None) -> None:
        self._app.scenes.reset(MenuScene(self._app, replace(config, mode=mode or config.mode), track))

    def leave_setup(self, config: RaceConfig, track: Track) -> None:
        """Go on from the setup screen, by way of the power-ups if the mode has them."""
        if config.mode.has_power_ups:
            self._app.scenes.reset(PowerUpScene(self._app, config, track))
        else:
            self.start_race(config, track)

    def start_race(self, config: RaceConfig, track: Track) -> None:
        self._app.scenes.reset(RaceScene(self._app, config, track))
