"""Builds complete tracks from a seed. The same seed always gives the same circuit."""
from __future__ import annotations

from random import Random
from typing import Callable

from ..config import CarSpec, TrackConfig
from .generator import HullTrackGenerator, TrackGenerator
from .pit import PitLanePlanner
from .scenery import SceneryPlacer
from .theme import SEEDED_THEMES, Theme
from .track import Track


class TrackFactory:
    def __init__(self, config: TrackConfig, spec: CarSpec,
                 generator: Callable[[TrackConfig], TrackGenerator] = HullTrackGenerator) -> None:
        self._config = config
        self._spec = spec
        self._new_generator = generator

    @staticmethod
    def theme_of(seed: str) -> Theme:
        """The landscape of a seed when none is chosen."""
        return Random(f"{seed}/theme").choice(SEEDED_THEMES)

    def create(self, seed: str, with_pit_lane: bool = False, landscape: Theme | None = None) -> Track:
        theme = landscape or self.theme_of(seed)
        config = theme.shape(self._config)
        # Independent streams: tweaking scenery never changes the shape of an existing seed.
        path = self._new_generator(config).generate(Random(f"{seed}/shape"))
        lane = PitLanePlanner(path, config.road_width / 2).plan() if with_pit_lane else None
        track = Track(seed, path, theme, config, self._spec, lane)
        if theme is not self.theme_of(seed):
            track.title = f"{seed} {theme.name}"
        trees = SceneryPlacer(theme).place(Random(f"{seed}/scenery"), track.bounds, track.distance_to_road)
        if lane:
            spots = [lane.point(k, extra) for k in range(0, lane.count, 4) for extra in (0, 90)]
            trees = [tree for tree in trees if all(tree.position.distance_to(p) > 90 + tree.radius for p in spots)]
        track.add_trees(trees)
        return track
