"""Headless checks: python -m unittest"""
import os
import unittest
from functools import lru_cache
from itertools import combinations

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from racer.config import CarSpec, Difficulty, TrackConfig
from racer.entities import AIController
from racer.events import EventBus
from racer.garage import CarSetup, CarStats, Loadout, Paint, PowerUp, Stat
from racer.modes import ArcadeMode, ClassicMode
from racer.race import RaceConfig, RaceSession
from racer.track import TrackFactory
from racer.track.generator import TrackValidator

STEP = 1 / 120


def build_track(seed):
    return TrackFactory(TrackConfig(), CarSpec()).create(seed)


make_track = lru_cache(build_track)    # tracks are read-only during a race


class TrackGenerationTest(unittest.TestCase):
    def test_same_seed_gives_same_track(self):
        a, b = build_track("abc"), build_track("abc")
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


class LoadoutTest(unittest.TestCase):
    def test_no_power_ups_keep_the_base_car(self):
        self.assertEqual(Loadout().stats.apply_to(CarSpec()), CarSpec())

    def test_lightning_and_rock(self):
        self.assertEqual(Loadout((PowerUp.LIGHTNING,)).stats, CarStats(8, 5, 3))
        self.assertEqual(Loadout((PowerUp.ROCK,)).stats, CarStats(5, 3, 8))

    def test_every_loadout_gives_valid_stats(self):
        for count in range(Loadout.LIMIT + 1):
            for choice in combinations(PowerUp, count):
                Loadout(choice).stats    # raises if a value leaves the scale

    def test_limit_and_duplicates(self):
        with self.assertRaises(ValueError):
            Loadout(tuple(PowerUp)[:4])
        with self.assertRaises(ValueError):
            Loadout((PowerUp.ROCK, PowerUp.ROCK))

    def test_toggle_adds_then_removes(self):
        self.assertIn(PowerUp.ROCK, Loadout().toggled(PowerUp.ROCK))
        self.assertEqual(Loadout().toggled(PowerUp.ROCK).toggled(PowerUp.ROCK), Loadout())

    def test_every_stat_makes_the_car_faster(self):
        track = make_track("7")
        for stat in Stat:
            with self.subTest(stat=stat):
                low, high = (self.solo_time(track, CarStats(**{stat.name.lower(): v})) for v in (1, 10))
                self.assertLess(high, low)

    def solo_time(self, track, stats):
        """Race time of a lone expert driver in a car with the given stats."""
        config = RaceConfig(track.seed, 1, 0, car=stats.apply_to(CarSpec()))
        session = RaceSession(config, track, AIController(1.0), EventBus())
        while session.time < 90 and not session.player_tracker.finished:
            session.step(STEP)
        self.assertTrue(session.player_tracker.finished)
        return session.player_tracker.finish_time


class GameModeTest(unittest.TestCase):
    PLAYER = CarSetup(Paint.BLUE, Loadout((PowerUp.LIGHTNING, PowerUp.ROCK)))

    def cars(self, mode, player=PLAYER):
        config = RaceConfig("7", opponents=7, mode=mode, player=player)
        return RaceSession(config, make_track("7"), AIController(1), EventBus()).cars

    def test_arcade_gives_everyone_power_ups(self):
        *rivals, player = self.cars(ArcadeMode())
        self.assertEqual(player.setup, self.PLAYER)
        self.assertTrue(all(rival.setup.loadout.is_full for rival in rivals))

    def test_classic_cars_are_identical(self):
        self.assertEqual({car.spec for car in self.cars(ClassicMode())}, {CarSpec()})

    def test_paints_never_clash(self):
        for paint in Paint:
            self.assertEqual(len({car.color for car in self.cars(ClassicMode(), CarSetup(paint))}), 8)


if __name__ == "__main__":
    unittest.main()
