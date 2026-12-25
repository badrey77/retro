"""Headless checks: python -m unittest"""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from racer.config import CarSpec, Difficulty, RaceConfig, TrackConfig
from racer.entities import AIController
from racer.events import EventBus
from racer.race import RaceSession
from racer.track import TrackFactory
from racer.track.generator import TrackValidator

STEP = 1 / 120


def make_track(seed):
    return TrackFactory(TrackConfig(), CarSpec()).create(seed)


class TrackGenerationTest(unittest.TestCase):
    def test_same_seed_gives_same_track(self):
        a, b = make_track("abc"), make_track("abc")
        self.assertEqual(a.path.points, b.path.points)
        self.assertEqual(a.trees, b.trees)

    def test_seeds_differ(self):
        self.assertNotEqual(make_track("1").path.points, make_track("2").path.points)

    def check_seeds(self, seeds):
        validator = TrackValidator(TrackConfig())
        for seed in seeds:
            with self.subTest(seed=seed):
                track = make_track(str(seed))
                self.assertTrue(validator.is_valid(track.path))
                self.assertTrue(all(track.distance_to_road(t.position) > t.radius for t in track.trees))

    # Two halves, so they can run in separate processes.
    def test_seeds_0_to_12_are_drivable(self):
        self.check_seeds(range(13))

    def test_seeds_13_to_24_are_drivable(self):
        self.check_seeds(range(13, 25))


class RaceTest(unittest.TestCase):
    def make_session(self, seed="7", laps=1):
        config = RaceConfig(seed, laps, 5, Difficulty.HARD)
        return RaceSession(config, make_track(seed), AIController(0.9), EventBus())

    def test_ai_field_finishes(self):
        for seed in ("7", "8", "9"):
            with self.subTest(seed=seed):
                session = self.make_session(seed)
                while session.time < 120 and not all(t.finished for t in session.trackers.values()):
                    session.step(STEP)
                self.assertTrue(all(t.finished for t in session.trackers.values()))
                self.assertEqual([s.position for s in session.standings()], list(range(1, 7)))

    def test_cutting_the_track_does_not_count(self):
        session = self.make_session()
        while session.time < 1:
            session.step(STEP)
        tracker = session.player_tracker
        for fraction in (0.5, 0.98, 0.01):
            session.player.place_on_track(session.track.pose_at(session.track.length * fraction))
            tracker.update(session.time, STEP)
        self.assertEqual(tracker.laps_completed, 0)


if __name__ == "__main__":
    unittest.main()
