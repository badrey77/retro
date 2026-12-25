"""Builds complete tracks from a seed. The same seed always gives the same circuit."""
from __future__ import annotations

from random import Random

from ..config import CarSpec, TrackConfig
from .generator import HullTrackGenerator, TrackGenerator
from .scenery import SceneryPlacer
from .theme import THEMES
from .track import Track


class TrackFactory:
    def __init__(self, config: TrackConfig, spec: CarSpec, generator: TrackGenerator | None = None) -> None:
        self._config = config
        self._spec = spec
        self._generator = generator or HullTrackGenerator(config)

    def create(self, seed: str) -> Track:
        # Independent streams: tweaking scenery never changes the shape of an existing seed.
        path = self._generator.generate(Random(f"{seed}/shape"))
        theme = Random(f"{seed}/theme").choice(THEMES)
        track = Track(seed, path, theme, self._config, self._spec)
        track.add_trees(SceneryPlacer(theme).place(Random(f"{seed}/scenery"), track.bounds, track.distance_to_road))
        return track
