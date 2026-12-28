from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ..profiles import Profile
from ..race import RaceConfig
from ..race.modes import GameMode
from ..track import Track
from .garage import GarageScene
from .menu import MenuScene
from .mode_select import ModeSelectScene
from .power_ups import PowerUpScene
from .profiles import ProfileEditScene, ProfileSelectScene
from .race import IntroScene, RaceScene
from .title import TitleScene

if TYPE_CHECKING:
    from ..app import Application


class SceneRouter:
    """The one place that knows which screen follows which, so scenes need not import each other."""

    def __init__(self, app: "Application") -> None:
        self._app = app

    def show_title(self, config: RaceConfig) -> None:
        self._app.scenes.reset(TitleScene(self._app, config))

    def show_profiles(self, config: RaceConfig) -> None:
        if self._app.profiles.profiles:
            self._app.scenes.reset(ProfileSelectScene(self._app, config))
        else:
            self.edit_profile(config, None)

    def edit_profile(self, config: RaceConfig, profile: Profile | None) -> None:
        """Without a profile, a new driver is created."""
        self._app.scenes.reset(ProfileEditScene(self._app, config, profile))

    def start_as(self, config: RaceConfig, profile: Profile) -> None:
        self._app.sign_in(profile)
        self.show_modes(replace(config, player=profile.setup()))

    def show_modes(self, config: RaceConfig) -> None:
        self._app.scenes.reset(ModeSelectScene(self._app, self._with_own_car(config)))

    def show_garage(self, config: RaceConfig) -> None:
        self._app.scenes.reset(GarageScene(self._app, config))

    def _with_own_car(self, config: RaceConfig) -> RaceConfig:
        """The paint may have changed on the way, the car in the garage."""
        self._app.profile.paint = config.player.paint
        return replace(config, player=self._app.profile.setup(config.player.loadout))

    def show_setup(self, config: RaceConfig, mode: GameMode | None = None, track: Track | None = None) -> None:
        if mode and mode is not config.mode:
            config = replace(config, mode=mode, laps=mode.default_laps)
        self._app.scenes.reset(MenuScene(self._app, self._with_own_car(config), track))

    def leave_setup(self, config: RaceConfig, track: Track) -> None:
        """Go on from the setup screen, by way of the power-ups if the mode has them."""
        config = self._with_own_car(config)
        if config.mode.has_permanent_power_ups:
            self._app.scenes.reset(PowerUpScene(self._app, config, track))
        else:
            self.start_race(config, track)

    def start_race(self, config: RaceConfig, track: Track, with_intro: bool = True) -> None:
        race = RaceScene(self._app, config, track)
        self._app.scenes.reset(race)
        if with_intro:
            self._app.scenes.push(IntroScene(self._app, race))
