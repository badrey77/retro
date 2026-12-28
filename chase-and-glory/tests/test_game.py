"""Headless checks: python -m unittest"""
import io
import math
import os
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path
from random import Random
from functools import lru_cache
from itertools import combinations, product

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from pygame import Vector2

from racer.config import CarSpec, Difficulty, TrackConfig
from racer.entities import AIController, CarControls, Controller, DashAutopilot, PitAutopilot
from racer.events import CollisionEvent, EventBus, HazardHitEvent, RepairEndedEvent, TakedownEvent
from racer.garage import (CarBuild, CarModel, CarSetup, CarStats, Loadout, Paint, PermanentPowerUp, Stat,
                          Upgrade)
from racer.money import Money, Wallet
from racer.music import Soundtrack
from racer import gamepad
from racer.app import Application
from racer.scenes.spelling import spell
from tests.virtual_pad import VirtualPad
from racer.storage import PROJECT, SAVES, save_folder
from racer.profiles import Garage, Profile, ProfileStore
from racer.entities.condition import CarCondition, PartState
from racer.entities.status import Cruising, Dashing, Drafting, Ghostly, Nitro, Repairing, Shielded, Slipping, Wrecked
from racer.race import RaceConfig, RacePhase, RaceSession
from racer.race.hazards import HazardField
from racer.race.instant import (Dash, MoneyBag, OilCan, RepairKit, Shield, Shockwave, TimeStop, Zap)
from racer.race.modes import (GAME_MODES, ArcadeMode, CheckpointRushMode, ClassicMode, EliminationMode,
                              EnduranceMode, TakedownMode, TimeTrialMode)
from racer.records import Record, RecordBook
from racer.render.portraits import PhotoLoader, avatar_helmet
from racer.render.art import Finisher, FinishArt, HomeArt, PodiumArt
from racer.synth import Synth
from racer.track import TrackFactory
from racer.track.generator import TrackValidator
from racer.track.theme import THEMES
from racer.view3d.camera import ChaseCamera
from racer.view3d.relief import Relief
from racer.view3d.cars import BODIES, CarBuilder
from racer.view3d.rigid import RigidBody
from racer.view3d.wreck import CENTRE, PANELS, PLACES, WHEELS, WINDOWS, CarKit

STEP = 1 / 120


def build_track(seed, with_pit_lane=False):
    return TrackFactory(TrackConfig(), CarSpec()).create(seed, with_pit_lane)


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
        self.assertEqual(Loadout((PermanentPowerUp.LIGHTNING,)).stats, CarStats(8, 5, 3))
        self.assertEqual(Loadout((PermanentPowerUp.ROCK,)).stats, CarStats(5, 3, 8))

    def test_every_loadout_gives_valid_stats(self):
        for count in range(Loadout.LIMIT + 1):
            for choice in combinations(PermanentPowerUp, count):
                Loadout(choice).stats    # raises if a value leaves the scale

    def test_limit_and_duplicates(self):
        with self.assertRaises(ValueError):
            Loadout(tuple(PermanentPowerUp)[:4])
        with self.assertRaises(ValueError):
            Loadout((PermanentPowerUp.ROCK, PermanentPowerUp.ROCK))

    def test_toggle_adds_then_removes(self):
        self.assertIn(PermanentPowerUp.ROCK, Loadout().toggled(PermanentPowerUp.ROCK))
        self.assertEqual(Loadout().toggled(PermanentPowerUp.ROCK).toggled(PermanentPowerUp.ROCK), Loadout())

    def test_every_stat_makes_the_car_faster(self):
        track = make_track("7")
        for stat in Stat:
            with self.subTest(stat=stat):
                low, high = (self.solo_time(track, CarStats(**{stat.name.lower(): v})) for v in (1, 10))
                self.assertLess(high, low)

    def solo_time(self, track, stats):
        """Race time of a lone expert driver in a car with the given stats."""
        config = RaceConfig(track.seed, 1, 0, mode=ClassicMode(), car=stats.apply_to(CarSpec()))
        session = RaceSession(config, track, AIController(1.0), EventBus())
        while session.time < 90 and not session.player_tracker.finished:
            session.step(STEP)
        self.assertTrue(session.player_tracker.finished)
        return session.player_tracker.finish_time


class GameModeTest(unittest.TestCase):
    PLAYER = CarSetup(Paint.BLUE, Loadout((PermanentPowerUp.LIGHTNING, PermanentPowerUp.ROCK)))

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


class InstantPowerUpTest(unittest.TestCase):
    def setUp(self):
        config = RaceConfig("7", opponents=2)
        self.session = RaceSession(config, make_track("7"), AIController(1), EventBus(), Random(3))
        while self.session.time < 1:
            self.session.step(STEP)
        self.rival, _, self.player = self.session.cars

    def run_for(self, seconds):
        end = self.session.time + seconds
        while self.session.time < end:
            self.session.step(STEP)

    def test_pickups_appear_on_the_road_and_vanish(self):
        seen = {}
        end = self.session.time + 40
        while self.session.time < end:
            self.session.step(STEP)
            for pickup in self.session.pickups:
                self.assertLess(self.session.track.distance_to_road(pickup.position), 0)
                self.assertLessEqual(pickup.age, pickup.lifetime)
                seen[id(pickup)] = pickup
        self.assertGreater(len(seen), 12)
        self.assertGreater(len({type(p.power_up) for p in seen.values()}), 2)
        self.assertTrue(any(p.remaining <= 0 for p in seen.values()), "none expired untouched")

    def test_classic_mode_has_none(self):
        session = RaceSession(RaceConfig("7", opponents=0, mode=ClassicMode()), make_track("7"), AIController(1), EventBus())
        while session.time < 5:
            session.step(STEP)
            self.assertEqual(session.pickups, [])

    def test_dash_is_faster_immediately(self):
        before = self.player.speed
        Dash().use(self.player, self.session.cars)
        self.assertGreater(self.player.speed, before + 100)

    def test_dash_hands_the_car_to_the_autopilot_and_back(self):
        class Asleep(Controller):
            """Holds the throttle and never steers."""
            def decide(self, car, surroundings, dt):
                return CarControls(throttle=1.0)

        self.player.controller = asleep = Asleep()
        track = self.session.track
        for tenth in range(10):    # wherever the dash starts, the car stays on the road
            with self.subTest(lap_fraction=tenth / 10):
                self.player.statuses.clear()
                self.player.place_on_track(track.pose_at(track.length * tenth / 10))
                self.player.velocity = self.player.forward * 300
                Dash().use(self.player, self.session.cars)
                self.assertIsNot(self.player.driver, asleep)
                while any(isinstance(status, Dashing) for status in self.player.statuses):
                    self.session.step(STEP)
                    self.assertFalse(self.player.is_offroad)
                self.assertIs(self.player.driver, asleep)

    def test_time_stop_freezes_only_others_and_restores_speed(self):
        self.player.statuses.clear()
        self.rival.statuses.clear()
        speed, place, mine = self.rival.speed, self.rival.position.copy(), self.player.position.copy()
        TimeStop().use(self.player, self.session.cars)
        self.run_for(1.0)
        self.assertEqual(self.rival.position, place)
        self.assertGreater(self.player.position.distance_to(mine), 50)
        while self.rival.is_frozen:
            self.session.step(STEP)
        self.assertAlmostEqual(self.rival.speed, speed, delta=15)

    def test_shield_blocks_one_attack(self):
        for attack in (TimeStop(), Shockwave()):
            with self.subTest(attack=attack.label):
                self.rival.statuses.clear()
                self.rival.position = self.player.position + (60, 0)
                velocity = self.rival.velocity.copy()
                Shield().use(self.rival, self.session.cars)
                self.assertIn(self.rival, attack.use(self.player, self.session.cars).blocked)
                self.assertEqual(self.rival.velocity, velocity)
                self.assertEqual(self.rival.statuses, [])
                self.assertIn(self.rival, attack.use(self.player, self.session.cars).hit)

    def test_same_status_is_renewed_not_stacked(self):
        for _ in range(2):
            self.player.add_status(Shielded())
        self.assertEqual(sum(isinstance(s, Shielded) for s in self.player.statuses), 1)


class HandsOff(Controller):
    """A player who touches nothing."""

    def decide(self, car, surroundings, dt):
        return CarControls()


class NewPickupTest(unittest.TestCase):
    def session(self, opponents=2, mode=ClassicMode(), **player):
        config = RaceConfig("7", opponents=opponents, mode=mode, player=CarSetup(**player))
        session = RaceSession(config, make_track("7"), HandsOff(), EventBus(), Random(5), wallet=Wallet())
        while session.phase is RacePhase.COUNTDOWN:
            session.step(STEP)
        return session

    def test_nitro_beats_the_normal_top_speed_only_on_throttle(self):
        car = self.session(0).player
        car.statuses.clear()
        speeds = []
        for throttle in (1.0, 0.0):
            car.velocity = car.forward * car.spec.max_speed
            car.controls = CarControls(throttle=throttle)
            car.add_status(Nitro())
            for _ in range(60):
                car.statuses[0].step(car, STEP)
            speeds.append(car.speed)
        self.assertGreater(speeds[0], car.spec.max_speed * 1.2)
        self.assertAlmostEqual(speeds[1], car.spec.max_speed, places=3)

    def test_zap_hits_the_next_car_ahead(self):
        a, b, c = self.session().cars
        self.assertEqual(Zap().use(c, [a, b, c]).hit, (b,))
        self.assertEqual(Zap().use(a, [a, b, c]).hit, (b,))      # the leader strikes backwards
        self.assertEqual(Zap().use(a, [a]).hit, ())
        b.add_status(Shielded())
        self.assertEqual(Zap().use(c, [a, b, c]).blocked, (b,))

    def test_oil_spares_its_owner_then_catches_one_car(self):
        first, second, _ = self.session().cars
        events, hits = EventBus(), []
        events.subscribe(HazardHitEvent, hits.append)
        field = HazardField(events)
        slick, = OilCan().use(first, [first]).dropped
        field.add(slick)
        slick.position = Vector2(first.position)
        field.step([first], STEP)
        self.assertEqual(hits, [])
        second.teleport(slick.position, 0)
        field.step([second], STEP)
        self.assertEqual([hit.car for hit in hits], [second])
        self.assertTrue(any(isinstance(status, Slipping) for status in second.statuses))
        self.assertEqual(field.hazards, [])

    def test_money_bag_pays_the_player_only(self):
        session = self.session()
        outcome = MoneyBag().use(session.player, session.cars)
        session._apply(session.cars[0], outcome)
        self.assertEqual(session.collected, Money())
        session._apply(session.player, outcome)
        self.assertEqual(session.wallet.balance, MoneyBag.VALUE)

    def test_repair_kit_mends_the_worst_parts(self):
        car = self.session().player
        RepairKit().use(car, [car])    # harmless without wear
        car.condition = CarCondition(car.spec)
        car.condition.tyres.health = car.condition.engine.health = 0.2
        RepairKit().use(car, [car])
        self.assertAlmostEqual(car.condition.tyres.health, 0.5)
        self.assertAlmostEqual(car.condition.engine.health, 0.5)

    def test_clover_prolongs_boosts(self):
        car = self.session(mode=ArcadeMode(), loadout=Loadout((PermanentPowerUp.CLOVER,))).player
        car.statuses.clear()
        Shield().use(car, [car])
        self.assertAlmostEqual(car.statuses[0].remaining, Shielded.duration * 1.5)
        self.assertEqual(car.statuses[0].fraction_left, 1.0)
        self.assertEqual(Shielded().remaining, Shielded.duration)

    def test_magnet_reaches_further(self):
        for loadout, expected in ((Loadout(), Money()), (Loadout((PermanentPowerUp.MAGNET,)), Money(1))):
            session = self.session(0, ArcadeMode(), loadout=loadout)
            coin = next(coin for coin in session.coins if not coin.is_gold)
            others = [c for c in session._coins._coins if c is not coin]
            for other in others:
                other.hidden_for = 1e9
            session.player.teleport(coin.position + Vector2(0, 90), 0)
            self.assertEqual(session._coins.step(session.player, STEP), expected)


class PerkTest(unittest.TestCase):
    def session(self, model, mode=ArcadeMode(), opponents=0):
        config = RaceConfig("7", 3, opponents, mode=mode, player=CarSetup(car=CarBuild(model)))
        session = RaceSession(config, make_track("7", mode.has_pit_lane), AIController(0.9), EventBus(), Random(5),
                              wallet=Wallet())
        while session.phase is RacePhase.COUNTDOWN:
            session.step(STEP)
        return session

    def test_heavy_car_wins_a_shoving_match(self):
        session = self.session(CarModel.TITAN, opponents=1)
        rival, titan = session.cars
        for car in session.cars:
            car.statuses.clear()
        spot = Vector2(session.track.path.points[0])    # clear of trees and the edge of the world
        rival.teleport(spot, 0)
        titan.teleport(spot + Vector2(40, 0), math.pi)
        rival.velocity, titan.velocity = Vector2(300, 0), Vector2(-300, 0)
        session._collisions.resolve([rival, titan])
        self.assertLess(titan.velocity.x, 0)       # keeps going
        self.assertLess(rival.velocity.x, -200)    # is thrown back

    def test_midas_doubles_money(self):
        session = self.session(CarModel.MIDAS)
        session._bank(Money(3))
        self.assertEqual(session.wallet.balance, Money(6))

    def test_nomad_keeps_its_speed_off_the_road_and_lasts_longer(self):
        speeds, wear = [], []
        for model in (CarModel.ROOKIE, CarModel.NOMAD):
            session = self.session(model, EnduranceMode())
            car = session.player
            car.controller = HandsOff()
            car.teleport(session.track.pose_at(0, session.track.half_width + 60).position, car.heading)
            car.velocity = car.forward * 400
            for _ in range(60):
                car.step(STEP)
            speeds.append(car.speed)
            before = car.condition.bodywork.health
            car.condition.hit(300)
            wear.append(before - car.condition.bodywork.health)
        self.assertGreater(speeds[1], speeds[0] * 1.2)
        self.assertAlmostEqual(wear[1], wear[0] / 2)

    def test_lap_gifts_come_every_lap(self):
        for model, kind in ((CarModel.SPECTRE, Ghostly), (CarModel.BOLT, Nitro)):
            with self.subTest(model=model.label):
                session = self.session(model, TimeTrialMode())
                car, starts, had = session.player, 0, False
                while session.player_tracker.laps_completed < 2 and session.time < 80:
                    has = any(isinstance(status, kind) for status in car.statuses)
                    starts += has and not had
                    had = has
                    session.step(STEP)
                self.assertEqual(starts, 2)


class LandscapeTest(unittest.TestCase):
    def check(self, theme):
        factory = TrackFactory(TrackConfig(), CarSpec())
        for seed in ("1", "2", "3"):
            with self.subTest(theme=theme.name, seed=seed):
                track = factory.create(seed, True, theme)
                self.assertTrue(TrackValidator(track.config).is_valid(track.path))
                self.assertIsNotNone(track.pit_lane)
                self.assertTrue(all(track.distance_to_road(t.position) > t.radius for t in track.trees))
        config = RaceConfig("3", 1, 3, mode=ArcadeMode(), landscape=theme)
        session = RaceSession(config, track, AIController(0.95), EventBus(), Random(1))
        while session.phase is not RacePhase.FINISHED and session.time < 60:
            session.step(STEP)
        self.assertIs(session.phase, RacePhase.FINISHED)

    def test_choosing_the_landscape_of_the_seed_changes_nothing(self):
        plain = build_track("3")
        chosen = TrackFactory(TrackConfig(), CarSpec()).create("3", landscape=plain.theme)
        self.assertEqual((plain.title, plain.path.points), (chosen.title, chosen.path.points))
        other = TrackFactory(TrackConfig(), CarSpec()).create("3", landscape=THEMES[-1])
        self.assertEqual(other.title, "3 Volcano")

    def test_known_seeds_keep_their_tracks(self):
        """Players have records on them."""
        for seed, name, length in (("1", "Desert", 18373), ("3", "Meadow", 15644)):
            track = make_track(seed, True)
            self.assertEqual((track.theme.name, round(track.length)), (name, length))


for _theme in THEMES:
    setattr(LandscapeTest, f"test_{_theme.name.lower()}", lambda self, theme=_theme: self.check(theme))


class RulesTest(unittest.TestCase):
    def race(self, mode, limit=150, skill=0.95, records=None, **options):
        config = RaceConfig("7", mode=mode, **options)
        track = make_track("7", mode.has_pit_lane)
        session = RaceSession(config, track, AIController(skill), EventBus(), Random(5), records)
        while session.time < limit and session.phase is not RacePhase.FINISHED:
            session.step(STEP)
        self.assertIs(session.phase, RacePhase.FINISHED)
        return session

    def test_every_mode_can_be_finished(self):
        for mode in GAME_MODES:
            with self.subTest(mode=mode.label):
                session = self.race(mode, laps=1)
                self.assertTrue(session.rules.verdict(session))
                self.assertTrue(session.rules.headline(session))
                for standing in session.standings():
                    self.assertTrue(session.rules.result(standing))

    def test_elimination_ends_with_one_winner(self):
        session = self.race(EliminationMode(), opponents=3, skill=1.0)
        while session.time < 60:
            session.step(STEP)
        standings = session.standings()
        self.assertEqual([s.tracker.is_out for s in standings], [False, True, True, True])
        times = [s.tracker.out_time for s in standings[1:]]
        for expected, actual in zip((55, 40, 25), times):
            self.assertAlmostEqual(actual, expected, delta=0.1)

    def test_elimination_always_has_an_opponent(self):
        self.assertEqual(len(self.race(EliminationMode(), opponents=0).cars), 2)

    def test_time_trial_saves_only_improvements(self):
        records = RecordBook()
        rules = self.race(TimeTrialMode(), laps=1, skill=0.8, records=records).rules
        first = rules.record
        self.race(TimeTrialMode(), laps=1, skill=0.7, records=records)
        self.assertIs(rules.record, first)
        self.race(TimeTrialMode(), laps=1, skill=1.0, records=records)
        self.assertLess(rules.record.value, first.value)

    def test_ghost_repeats_the_recorded_lap(self):
        records = RecordBook()
        self.race(TimeTrialMode(), laps=1, records=records)
        session = RaceSession(RaceConfig("7", mode=TimeTrialMode()), make_track("7"), AIController(0.95),
                              EventBus(), records=records)
        while session.time < 10:
            session.step(STEP)
            if session.phase is RacePhase.RACING:
                position, _ = session.rules.ghost_pose(session)
                self.assertLess(position.distance_to(session.player.position), 12)

    def test_checkpoint_rush_rewards_better_driving(self):
        slow, fast = (self.race(CheckpointRushMode(), skill=skill).player_tracker.checkpoints_passed
                      for skill in (0.6, 1.0))
        self.assertGreater(slow, 3)
        self.assertGreater(fast, slow)

    def test_records_survive_a_restart_and_damage(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "records.json"
            RecordBook(path).save("a", Record(1.5, [[1, 2, 3]]))
            self.assertEqual(RecordBook(path).best("a"), Record(1.5, [[1, 2, 3]]))
            path.write_text("{broken")
            self.assertIsNone(RecordBook(path).best("a"))


class EnduranceTest(unittest.TestCase):
    def session(self, laps=8, opponents=0, controller=None):
        config = RaceConfig("7", laps, opponents, mode=EnduranceMode())
        session = RaceSession(config, make_track("7", True), controller or AIController(0.95), EventBus())
        session._field = None    # a lucky repair kit would make the stop unnecessary
        while session.time < 0.1:
            session.step(STEP)
        return session

    def test_pit_lane_is_clear_of_road_and_trees(self):
        for seed in range(8):
            with self.subTest(seed=seed):
                track = build_track(str(seed), True)
                lane = track.pit_lane
                self.assertIsNotNone(lane)
                for k in lane.shop_range:
                    self.assertGreater(track.distance_to_road(lane.point(k)), lane.HALF_WIDTH)
                    self.assertTrue(track.is_in_pit(track.sample(lane.point(k))))
                    for tree in track.tree_grid.near(lane.point(k), 200):
                        self.assertGreater(tree.position.distance_to(lane.point(k)), lane.HALF_WIDTH + tree.radius)

    def test_each_cause_wears_its_own_part(self):
        car = self.session().player
        condition = CarCondition(car.spec)
        condition.engine.temperature = 1.0
        car.velocity = car.forward * 600
        car.controls = CarControls(throttle=1.0)
        healths = []
        for tyre_distance in (0, condition.tyres.SERVICE_LIFE + 1):
            condition.tyres.distance = tyre_distance
            before = condition.tyres.health
            condition.step(car, 0.5)
            healths.append(before - condition.tyres.health)
        self.assertGreater(healths[1], healths[0] * 1.8)      # expired tyres go faster
        self.assertLess(condition.engine.health, 0.99)        # overheating
        self.assertEqual(condition.brakes.health, 1.0)
        car.controls = CarControls(brake=1.0)
        condition.step(car, 0.5)
        self.assertLess(condition.brakes.health, 1.0)
        self.assertEqual(condition.bodywork.health, 1.0)
        condition.hit(300)
        self.assertLess(condition.bodywork.health, 0.8)

    def test_damage_reduces_performance_and_repair_restores_it(self):
        condition = CarCondition(CarSpec())
        self.assertEqual(condition.spec, CarSpec())
        for part in condition.parts:
            part.health = 0.5
            self.assertIs(part.state, PartState.WORN)
            part.health = 0.1
            self.assertIs(part.state, PartState.DAMAGED)
        for name in ("max_speed", "acceleration", "grip", "braking", "turn_rate"):
            self.assertLess(getattr(condition.spec, name), getattr(CarSpec(), name))
        while condition.work_left > 0.001:
            condition.repair(0.1)
        self.assertEqual(condition.spec, CarSpec())

    def test_damaged_car_is_repaired_and_rejoins(self):
        session = self.session()
        car = session.player
        car.condition.tyres.health = 0.2
        repaired = False
        while session.player_tracker.laps_completed < 2 and session.time < 90:
            session.step(STEP)
            repaired |= any(isinstance(status, Repairing) for status in car.statuses)
        self.assertTrue(repaired)
        self.assertEqual(session.player_tracker.laps_completed, 2)    # laps count through the pit lane
        self.assertGreater(car.condition.tyres.health, 0.3)
        self.assertFalse(car.is_in_pit)

    def enter_lane(self, seed="7", speed=500.0, side_step=0.0, k=None):
        """The player, hands off the keys, has just steered into the lane."""
        track = make_track(seed, True)
        lane = track.pit_lane
        config = RaceConfig(seed, 8, 0, mode=EnduranceMode())
        session = RaceSession(config, track, HandsOff(), EventBus())
        while session.time < 0.1:
            session.step(STEP)
        car = session.player
        car.condition.tyres.health = 0.2
        if k is None:
            k = next(k for k in range(lane.count) if track.is_in_pit(track.sample(lane.point(k, side_step))))
        ahead = lane.point(k + 3) - lane.point(k)
        car.teleport(lane.point(k, side_step), math.atan2(ahead.y, ahead.x))
        car.velocity = car.forward * speed
        car._locate()
        return session, car

    def test_autopilot_does_the_whole_pit_stop(self):
        for seed in ("7", "5", "3"):
            for speed in (60.0, 300.0, 620.0):
                for side_step in (-35.0, 0.0, 35.0):
                    with self.subTest(seed=seed, speed=speed, side_step=side_step):
                        session, car = self.enter_lane(seed, speed, side_step)
                        start = session.time
                        session.step(STEP)
                        self.assertIsInstance(car.driver, PitAutopilot)
                        while car.driver is not car.controller and session.time < start + 25:
                            session.step(STEP)
                        self.assertIs(car.driver, car.controller)
                        self.assertEqual(session.rules.stops[car], 1)
                        self.assertGreater(car.condition.tyres.health, 0.95)
                        self.assertLess(abs(car.sample.lateral), session.track.half_width - car.spec.width)
                        self.assertGreater(car.forward.dot(session.track.path.tangents[car.sample.index]), 0.9)
                        self.assertGreater(car.speed, 150)

    def test_repairs_cost_money_until_it_runs_out(self):
        for silver, is_complete in ((100, True), (3, False), (0, False)):
            with self.subTest(silver=silver):
                session, car = self.enter_lane()
                session.wallet = Wallet(Money(silver))
                car.condition.engine.health = 0.1
                ended = []
                session.events.subscribe(RepairEndedEvent, ended.append)
                start = session.time
                session.step(STEP)
                while car.driver is not car.controller and session.time < start + 25:
                    session.step(STEP)
                self.assertIs(car.driver, car.controller)          # never stuck in the lane
                event, = ended
                self.assertEqual(event.is_complete, is_complete)
                self.assertEqual(session.wallet.balance, Money(silver) - event.cost)
                self.assertEqual(session.repair_costs, event.cost)
                self.assertGreaterEqual(event.cost.total, 16 if is_complete else silver)

    def test_reset_during_pit_stop_gives_control_back(self):
        session, car = self.enter_lane()
        lane = session.track.pit_lane
        session.step(STEP)
        self.assertIsInstance(car.driver, PitAutopilot)
        index = (lane.start + lane.count // 3) % len(session.track.path)
        car.place_on_track(session.track.pose_at(session.track.path.distances[index]))
        for _ in range(3):
            session.step(STEP)
        self.assertIs(car.driver, car.controller)

    def test_autopilot_replaces_dash_and_ignores_the_exit(self):
        session, car = self.enter_lane()
        car.add_status(Dashing(DashAutopilot()))
        session.step(STEP)
        self.assertIsInstance(car.driver, PitAutopilot)
        lane = session.track.pit_lane
        k = next(k for k in range(lane.count) if lane.is_past_boxes((lane.start + k) % len(session.track.path)))
        session, car = self.enter_lane(k=k + 2)
        session.step(STEP)
        self.assertTrue(car.is_in_pit)
        self.assertIs(car.driver, car.controller)

    def test_pit_lane_has_a_speed_limit(self):
        session = self.session()
        car, lane = session.player, session.track.pit_lane
        k = lane.shop_range[0]
        car.teleport(lane.point(k), session.track.pose_at(session.track.path.distances[lane.start + k
                     - len(session.track.path) * (lane.start + k >= len(session.track.path))]).heading)
        car.velocity = car.forward * 600
        for _ in range(60):
            session.step(STEP)
        self.assertLessEqual(car.speed, lane.SPEED_LIMIT + 5)



class MoneyTest(unittest.TestCase):
    def test_gold_and_silver(self):
        amount = Money.of(gold=3, silver=5)
        self.assertEqual((amount.total, amount.gold, amount.silver, str(amount)), (35, 3, 5, "3 gold 5 silver"))
        self.assertEqual(str(-Money(12)), "-1 gold 2 silver")

    def test_wallet_never_goes_below_zero(self):
        wallet = Wallet(Money(5))
        self.assertFalse(wallet.spend(Money(6)))
        self.assertTrue(wallet.spend(Money(5)))
        self.assertEqual(wallet.balance, Money())

    def test_garage_charges_for_cars_and_parts(self):
        garage, wallet = Garage(), Wallet(Money.of(gold=12))
        self.assertFalse(garage.buy_car(CarModel.PHANTOM, wallet))
        self.assertFalse(garage.buy_upgrade(CarModel.DART, Upgrade.TURBO, wallet))    # not owned
        self.assertTrue(garage.buy_car(CarModel.DART, wallet))
        self.assertFalse(garage.buy_car(CarModel.DART, wallet))                       # not twice
        self.assertTrue(garage.buy_upgrade(CarModel.DART, Upgrade.TURBO, wallet))
        self.assertEqual(wallet.balance, Money())
        self.assertEqual(garage.selected.stats, CarStats(7, 6, 4))

    def test_sold_car_can_be_bought_back_as_it_was(self):
        build = CarBuild(CarModel.HORNET, (1, 2, 0))
        garage, wallet = Garage((build,), CarModel.HORNET), Wallet(Money(5))
        garage.sell_car(CarModel.HORNET, wallet)
        self.assertEqual(garage.sold, (build,))
        self.assertEqual(wallet.balance, Money(5) + garage.price_of(CarModel.HORNET))
        self.assertFalse(garage.buy_upgrade(CarModel.HORNET, Upgrade.TYRES, wallet))    # no parts for a sold car
        self.assertTrue(garage.buy_car(CarModel.HORNET, wallet))
        self.assertEqual((garage.selected, garage.sold, wallet.balance), (build, (), Money(5)))
        garage.sell_car(CarModel.HORNET, wallet)
        wallet.spend(Money(6))
        self.assertFalse(garage.buy_car(CarModel.HORNET, wallet))                       # cannot afford it any more
        self.assertEqual(garage.sold, (build,))

    def test_every_build_is_valid_and_dearer_cars_are_better(self):
        for model in CarModel:
            build = CarBuild(model, (3, 3, 3))
            self.assertGreater(build.stats.total, model.stats.total)
            self.assertIsNone(build.next_price(Upgrade.ENGINE))
        for special in (False, True):
            models = [model for model in CarModel if bool(model.perk) == special]
            for cheap, dear in zip(models, models[1:]):
                self.assertLess(cheap.price, dear.price)
                self.assertLessEqual(cheap.stats.total, dear.stats.total)

    def test_selling_returns_half_and_never_leaves_nobody_a_car(self):
        garage, wallet = Garage((CarBuild(CarModel.HORNET, (1, 1, 0)), CarBuild(CarModel.DART)), CarModel.HORNET), Wallet()
        self.assertFalse(garage.sell_car(CarModel.ROOKIE, wallet))
        self.assertFalse(garage.sell_car(CarModel.TITAN, wallet))
        self.assertTrue(garage.sell_car(CarModel.HORNET, wallet))
        self.assertEqual(wallet.balance, Money.of(gold=14))
        self.assertFalse(garage.owns(CarModel.HORNET))
        self.assertIs(garage.selected.model, CarModel.DART)
        self.assertTrue(garage.sell_car(CarModel.DART, wallet))
        self.assertIs(garage.selected.model, CarModel.ROOKIE)

    def test_rivals_are_close_but_never_better(self):
        for levels in product(range(4), repeat=3):
            for model in CarModel:
                mine = CarBuild(model, levels)
                rival = CarBuild.rival_of(mine, Random(str((model, levels))))
                self.assertLessEqual(rival.stats.total, mine.stats.total)
                self.assertIsNone(rival.model.perk)
        self.assertEqual(CarBuild.rival_of(CarBuild(), Random(1)), CarBuild())

    def race(self, mode, wallet, skill=0.95, **options):
        options.setdefault("laps", 2)
        track = make_track("7", mode.has_pit_lane)
        session = RaceSession(RaceConfig("7", mode=mode, **options), track, AIController(skill), EventBus(),
                              Random(5), wallet=wallet)
        while session.phase is not RacePhase.FINISHED and session.time < 150:
            session.step(STEP)
        self.assertIs(session.phase, RacePhase.FINISHED)
        return session

    def test_every_mode_pays_and_the_books_balance(self):
        for mode in GAME_MODES:
            with self.subTest(mode=mode.label):
                profile = Profile("Test")
                before = profile.wallet.balance
                session = self.race(mode, profile.wallet)
                payout = profile.settle(session)
                self.assertGreater(payout.total, Money())
                self.assertEqual(profile.wallet.balance, before + payout.total)
                self.assertEqual(profile.career.races, 1)
                self.assertEqual(session.collected == Money(), not mode.has_coins)

    def test_better_places_pay_more(self):
        good, bad = (sum(amount.total for _, amount in session.rules.prizes(session)) for session in
                     (self.race(ClassicMode(), Wallet(), skill) for skill in (1.02, 0.7)))
        self.assertGreater(good, bad)

    def test_classic_ignores_the_garage(self):
        setup = CarSetup(car=CarBuild(CarModel.PHANTOM, (3, 3, 3)))
        session = RaceSession(RaceConfig("7", mode=ClassicMode(), player=setup), make_track("7"), AIController(1), EventBus())
        self.assertEqual({car.spec for car in session.cars}, {CarSpec()})

    def test_coins_come_back_but_not_under_the_car(self):
        session = RaceSession(RaceConfig("7", opponents=0, mode=ClassicMode()), make_track("7"), HandsOff(), EventBus())
        while session.phase is RacePhase.COUNTDOWN:
            session.step(STEP)
        coin = session.coins[0]
        session.player.teleport(coin.position, 0)
        session.step(STEP)
        self.assertEqual(session.collected, coin.value)
        for _ in range(int(coin.returns_after / STEP) + 200):
            session.step(STEP)
        self.assertNotIn(coin, session.coins)
        session.player.teleport(session.track.path.points[len(session.track.path) // 2], 0)
        for _ in range(5):
            session.step(STEP)
        self.assertIn(coin, session.coins)


class ProfileTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_everything_survives_a_restart(self):
        profile = Profile("Ana", 3, b"picture", Paint.TEAL, Wallet(Money(77)),
                          Garage((CarBuild(CarModel.FALCON, (1, 0, 2)),), CarModel.FALCON,
                                 (CarBuild(CarModel.DART, (0, 3, 1)),)))
        profile.records.save("time-trial/7/11700", Record(25.5, [[1, 2, 3]]))
        profile.career.wins = 4
        profile.sound.music = False
        ProfileStore(self.folder).add(profile)
        loaded, = ProfileStore(self.folder).profiles
        self.assertEqual(loaded.to_json(), profile.to_json())
        self.assertEqual(loaded.setup(), profile.setup())
        self.assertEqual(loaded.records.summaries, [("Time trial, track 7", "0:25.50")])

    def test_profile_from_before_cars_could_be_bought_back(self):
        raw = Profile("Ana").to_json()
        del raw["sold_cars"]
        self.assertEqual(Profile.from_json(raw).garage.sold, ())

    def test_damaged_file_is_skipped_and_kept(self):
        store = ProfileStore(self.folder)
        store.add(Profile("Ana"))
        broken = self.folder / "broken.json"
        broken.write_text('{"id": "broken", "name": 5')
        self.assertEqual([p.name for p in ProfileStore(self.folder).profiles], ["Ana"])
        self.assertTrue(broken.exists())

    def test_first_driver_inherits_old_records(self):
        old = self.folder / "records.json"
        RecordBook(old).save("time-trial/7/11700", Record(20.0))
        store = ProfileStore(self.folder / "profiles", old)
        first, second = Profile("Ana"), Profile("Ben")
        store.add(first)
        store.add(second)
        self.assertEqual(first.records.best("time-trial/7/11700"), Record(20.0))
        self.assertEqual(second.records.summaries, [])
        self.assertTrue(old.exists())

    def test_delete_removes_only_that_driver(self):
        store = ProfileStore(self.folder)
        profiles = [Profile("Ana"), Profile("Ben")]
        for profile in profiles:
            store.add(profile)
        store.delete(profiles[0])
        self.assertEqual([p.name for p in ProfileStore(self.folder).profiles], ["Ben"])

    def test_photo_is_made_small_and_square(self):
        pygame.image.save(pygame.Surface((900, 300)), str(self.folder / "wide.png"))
        photo = PhotoLoader.load(self.folder / "wide.png")
        self.assertEqual(pygame.image.load(io.BytesIO(photo), "x.png").get_size(), (256, 256))
        (self.folder / "text.png").write_text("not a picture")
        self.assertIsNone(PhotoLoader.load(self.folder / "text.png"))


class NameAndArtTest(unittest.TestCase):
    def finished(self, mode, skill, opponents=3, records=None):
        setup = Profile("Ana").setup()
        session = RaceSession(RaceConfig("7", 1, opponents, mode=mode, player=setup), make_track("7"),
                              AIController(skill), EventBus(), records=records)
        while session.phase is not RacePhase.FINISHED and session.time < 90:
            session.step(STEP)
        return session

    def test_results_use_the_name(self):
        for skill, opponents in ((1.02, 0), (0.6, 3)):
            session = self.finished(ClassicMode(), skill, opponents)
            place = session.player_place
            self.assertEqual(session.rules.verdict(session), "Ana wins!" if place == 1 else f"Ana finishes P{place}")
        session = self.finished(TimeTrialMode(), 0.9, 0, RecordBook())
        self.assertTrue(session.rules.is_record)
        self.assertTrue(session.rules.verdict(session).startswith("Ana sets a record"))

    def test_every_picture_can_be_painted(self):
        pygame.font.init()
        pygame.display.set_mode((1280, 720))
        helmet = avatar_helmet(0)
        pictures = [HomeArt(), *(PodiumArt([Finisher("Ana", (200, 40, 40), helmet)] * n) for n in (1, 2, 3))]
        for theme in THEMES:
            pictures += [FinishArt(theme, (200, 40, 40))]
        for picture in pictures:
            self.assertEqual(picture.paint().get_size(), (1280, 720))


class GamepadTest(unittest.TestCase):
    def setUp(self):
        pygame.display.quit()    # each test opens a window of its own
        self.app = Application(seed="7", profiles=ProfileStore())
        self.app.profiles.add(Profile("Ana"))
        self.pad = VirtualPad()
        self.addCleanup(self.pad.unplug)
        self.run_frames(2)

    def run_frames(self, count):
        for _ in range(count):
            self.app.tick(1 / 60)

    def press(self, *buttons):
        for button in buttons:
            for is_down in (True, False):
                self.pad.button(button, is_down)
                self.run_frames(2)

    def assertScene(self, name):
        self.assertEqual(type(self.app.scenes.current).__name__, name)

    def start_race(self):
        self.press(gamepad.A, gamepad.A, gamepad.A, gamepad.A, gamepad.START)
        self.assertScene("IntroScene")
        self.press(gamepad.A)
        self.assertScene("RaceScene")
        return self.app.scenes.current.session.player

    def test_menus_race_and_pause(self):
        self.press(gamepad.B)
        self.assertScene("TitleScene")    # B must not quit
        self.start_race()
        self.press(gamepad.START)
        self.assertScene("PauseScene")
        self.press(gamepad.Y)
        self.assertScene("PauseScene")    # Y rescues the car while driving, so it must not leave the race
        self.press(gamepad.A)
        self.assertScene("RaceScene")
        self.press(gamepad.START, gamepad.BACK)
        self.assertScene("MenuScene")

    def test_analog_driving(self):
        car = self.start_race()
        self.run_frames(200)    # the countdown
        steer = []
        for value in (0.1, 0.5, 1, -1):
            self.pad.axis(0, value)
            self.run_frames(2)
            steer.append(car.controls.steer)
        self.assertEqual((steer[0], *steer[2:]), (0, 1, -1))
        self.assertTrue(0.1 < steer[1] < 0.6)
        self.assertEqual((car.controls.throttle, car.controls.brake), (0, 0))
        self.pad.axis(5, 1)
        self.run_frames(2)
        self.assertEqual(car.controls.throttle, 1)

    def test_unplugging_pauses_only_if_in_use(self):
        self.start_race()
        self.pad.unplug()
        self.run_frames(2)
        self.assertScene("PauseScene")
        self.assertFalse(self.app.pads.in_use)

    def test_held_direction_repeats_until_released(self):
        self.press(gamepad.A, gamepad.A)
        self.assertScene("ModeSelectScene")
        moves = []
        with mock.patch.object(self.app.scenes.current, "handle", side_effect=lambda e: moves.append(e.type)):
            for value, frames in ((1, 40), (0, 40)):
                self.pad.axis(1, value)
                self.run_frames(frames)
                moves[:] = [move for move in moves if move == pygame.KEYDOWN]
                if value:
                    count = len(moves)
        self.assertTrue(3 <= count <= 5, count)
        self.assertEqual(len(moves), count)

    def test_hints_name_the_buttons(self):
        pads = self.app.pads
        self.assertEqual(pads.hint("Enter", "{A}"), "Enter")
        self.press(gamepad.UP)
        self.assertEqual(pads.hint("Enter", "{A}"), "A")
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP, unicode="", mod=0))
        self.run_frames(1)
        self.assertEqual(pads.hint("Enter", "{A}"), "Enter")

    def test_spelling(self):
        text = ""
        for key in (pygame.K_INSERT, pygame.K_PAGEDOWN, pygame.K_INSERT, pygame.K_PAGEUP):
            text = spell(text, key, 3, " ")
        self.assertEqual(text, "B ")
        self.assertEqual(spell(spell(text, pygame.K_INSERT, 3), pygame.K_INSERT, 3), "B A")


class SaveFolderTest(unittest.TestCase):
    def test_packaged_game_saves_beside_itself(self):
        self.assertEqual(save_folder(), PROJECT / "profiles")
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.object(sys, "executable", str(Path(folder) / "ChaseAndGlory.exe")):
            self.assertEqual(save_folder(), Path(folder).resolve() / SAVES)
            with mock.patch("racer.storage._is_writable", return_value=False), \
                    mock.patch.dict(os.environ, APPDATA=folder):
                self.assertEqual(save_folder(), Path(folder) / SAVES)


class SoundTest(unittest.TestCase):
    def test_songs_are_audible_loops(self):
        for song in Soundtrack.SONGS.values():
            samples = song(Synth(8000)).render()
            self.assertAlmostEqual(max(map(abs, samples)), 0.85, places=3)
            self.assertGreater(len(samples), 8000 * 15)

    def test_mixing_wraps_around_the_end(self):
        mix = [0.0] * 4
        Synth.add(mix, [1.0, 2.0, 3.0], 2, 0.5)
        self.assertEqual(mix, [1.5, 0.0, 0.5, 1.0])



class SlipstreamTest(unittest.TestCase):
    def follow(self, gap, sideways=0.0, seconds=0.5):
        """Two cars on the longest straight, one behind the other; returns the session."""
        track = make_track("7")
        session = RaceSession(RaceConfig("7", 3, 1), track, AIController(0.9), EventBus())
        while session.phase is RacePhase.COUNTDOWN:
            session.step(STEP)
        leader = next(car for car in session.cars if car is not session.player)
        for car, back, side in ((leader, 0, 0), (session.player, gap, sideways)):
            car.place_on_track(track.pose_at(300 - back, side))
            car.velocity = car.forward * 500
        session.step(STEP)
        return session

    def is_drafting(self, session):
        return any(isinstance(status, Drafting) for status in session.player.statuses)

    def test_only_close_behind(self):
        self.assertTrue(self.is_drafting(self.follow(120)))
        self.assertFalse(self.is_drafting(self.follow(280)))
        self.assertFalse(self.is_drafting(self.follow(120, 45)))
        self.assertFalse(self.is_drafting(self.follow(-120)))

    def test_it_goes_beyond_the_top_speed_but_not_far(self):
        car = self.follow(120).player
        car.controls = CarControls(throttle=1.0)
        car.velocity = car.forward * car.spec.max_speed
        for _ in range(600):
            Drafting().step(car, STEP)
        self.assertAlmostEqual(car.speed, car.spec.max_speed * Drafting.TOP_SPEED, delta=1)


class TakedownTest(unittest.TestCase):
    def setUp(self):
        self.events, self.taken = EventBus(), []
        self.events.subscribe(TakedownEvent, self.taken.append)
        config = RaceConfig("7", 3, 2, mode=next(m for m in GAME_MODES if isinstance(m, TakedownMode)))
        self.session = RaceSession(config, make_track("7"), AIController(0.9), self.events)
        self.player = self.session.player
        self.rival, self.other = (car for car in self.session.cars if car is not self.player)
        self.session.phase, self.session.time = RacePhase.RACING, 10.0
        self.rules = self.session.rules

    def ram(self, striker, victim, closing):
        track = self.session.track
        victim.place_on_track(track.pose_at(600))
        striker.place_on_track(track.pose_at(560))
        self.other.place_on_track(track.pose_at(3000))
        victim.velocity, striker.velocity = victim.forward * 400, striker.forward * (400 + closing)
        self.session._collisions.resolve(self.session.cars)

    def test_only_a_hard_hit_wrecks(self):
        self.ram(self.player, self.rival, self.rules.HARD_HIT - 10)
        self.assertEqual(self.taken, [])
        self.ram(self.player, self.rival, self.rules.HARD_HIT + 10)
        self.assertEqual([(e.striker, e.victim) for e in self.taken], [(self.player, self.rival)])
        self.assertEqual(self.rules.takedowns[self.player], 1)
        self.assertTrue(any(isinstance(status, Nitro) for status in self.player.statuses))

    def test_shield_truce_and_wrecks_protect(self):
        self.rival.add_status(Shielded())
        self.ram(self.player, self.rival, 150)
        self.session.time = 1.0
        self.ram(self.player, self.rival, 150)
        self.assertEqual(self.taken, [])
        self.session.time = 10.0
        self.ram(self.player, self.rival, 150)
        self.ram(self.player, self.rival, 150)
        self.assertEqual(len(self.taken), 1)

    def test_victim_comes_back_on_the_road(self):
        self.ram(self.rival, self.player, 200)
        self.assertTrue(self.player.is_frozen)
        self.assertEqual(self.player.opacity, 0)
        for _ in range(int((Wrecked.duration + 0.1) / STEP)):
            self.session.step(STEP)
        self.assertFalse(self.player.is_frozen)
        self.assertGreater(self.player.speed, 200)
        self.assertFalse(self.player.is_offroad)

    def test_pushing_somebody_into_a_tree_counts(self):
        self.ram(self.player, self.rival, 50)
        self.events.publish(CollisionEvent(Vector2(self.rival.position), 500, (self.rival,)))
        self.assertIs(self.taken[0].striker, self.player)
        self.session.time += 30
        self.events.publish(CollisionEvent(Vector2(self.other.position), 500, (self.other,)))
        self.assertIsNone(self.taken[1].striker)

    def test_points_decide_the_race(self):
        self.rules.takedowns[self.other] = 9
        self.session.finish(self.player)
        self.assertIs(self.session.standings()[0].car, self.other)
        self.assertIn("9 takedowns", self.rules.result(self.session.standings()[0]))

    def test_kits_are_complete(self):
        """Taking a model apart loses nothing, and every car has parts to lose."""
        for model in CarModel:
            with self.subTest(model=model.label):
                kit = CarKit.of(model)
                whole = len(CarBuilder(BODIES[model]).build().data) + len(CarKit._insides().data)
                self.assertEqual(sum(map(len, kit.values())), whole)
                for name in ("Hood", "Front bumper", "Rear bumper", "Left door", "Right door", "Windows"):
                    self.assertTrue(kit[name], name)

    def test_tumbling_box_comes_to_rest_on_the_ground(self):
        relief = Relief("7", "City")
        x, y, z = (pygame.Vector3(axis) for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
        body = RigidBody(relief.on(Vector2(500, 500), 60), (x, y, z), x * 200, pygame.Vector3(4, 1, 5), (22, 5, 10))
        for _ in range(240 * 14):
            body.step(1 / 240, relief)
        height = body.place.y - relief.height(body.place.x, body.place.z)
        self.assertTrue(body.is_resting)
        self.assertTrue(3 < height < 25, height)


class ReplayTest(unittest.TestCase):
    """The slow-motion scenes, from the crash to the return to the wheel."""

    def setUp(self):
        pygame.display.quit()
        self.app = Application(seed="7", profiles=ProfileStore())
        self.app.sign_in(Profile("Ana"))
        mode = next(m for m in GAME_MODES if isinstance(m, TakedownMode))
        config = RaceConfig("7", mode=mode, opponents=2, player=self.app.profile.setup())
        self.app.router.start_race(config, make_track("7"), with_intro=False)
        self.scene = self.app.scenes.current
        self.session = self.scene.session
        while self.session.time < 4.2:
            self.app.tick(1 / 30)

    def crash(self, victim, striker):
        self.session.events.publish(CollisionEvent(victim.position - victim.forward * 20, 160, (striker, victim), striker))

    def wait(self, seconds):
        for _ in range(int(seconds * 60)):
            self.app.tick(1 / 60)

    def test_player_watches_and_drives_on(self):
        player, rival = self.session.player, self.session.cars[0]
        self.crash(rival, player)
        before = self.session.time
        self.wait(1)
        self.assertTrue(self.scene._is_replaying)
        self.assertLess(self.session.time - before, 0.3)
        self.assertTrue(any(isinstance(status, Cruising) for status in player.statuses))
        self.wait(6.5)
        self.assertFalse(self.scene._is_replaying)
        self.assertFalse(any(isinstance(status, Cruising) for status in player.statuses))
        self.assertTrue(self.scene._world._yard.wrecks[0].lost)
        self.crash(self.session.cars[1], player)    # too soon for another one
        self.assertFalse(self.scene._is_replaying)

    def test_every_model_falls_apart_into_the_parts_it_has(self):
        yard, car = self.scene._world._yard, self.session.cars[0]
        event = TakedownEvent(car, None, car.position, Vector2(), Vector2(100, 0))
        for model in CarModel:
            with self.subTest(model=model), mock.patch.object(car, "setup", CarSetup(car=CarBuild(model))):
                wreck = yard.add(event)
                for place in PLACES.values():
                    wreck.damage(wreck.body.to_world(place - CENTRE), 1000)
                has_parts = {name for name in PANELS if CarKit.of(model)[name]} | set(WHEELS) | {WINDOWS}
                self.assertEqual({name for name, _ in wreck.lost}, has_parts)

    def test_scene_can_be_skipped(self):
        self.crash(self.session.cars[0], self.session.player)
        self.wait(0.5)
        self.app.scenes.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode=""))
        self.wait(0.1)
        self.assertFalse(self.scene._is_replaying)

    def test_skipping_ones_own_wreck_takes_no_longer(self):
        player = self.session.player
        self.crash(player, self.session.cars[0])
        for _ in range(12):    # impatient fingers
            self.wait(0.33)
            self.app.scenes.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode=""))
        self.assertFalse(player.is_frozen or self.scene._is_replaying)

    def test_own_wreck_ends_with_a_new_car(self):
        player = self.session.player
        self.crash(player, self.session.cars[0])
        self.wait(1)
        self.assertTrue(player.is_frozen)
        self.wait(11)
        self.assertFalse(player.is_frozen or self.scene._is_replaying)
        self.assertFalse(any(isinstance(status, Cruising) for status in player.statuses))


class ViewTest(unittest.TestCase):
    """The world as it is drawn. The simulation knows nothing about it."""

    def setUp(self):
        pygame.display.quit()
        self.app = Application(seed="7", profiles=ProfileStore())
        self.app.sign_in(Profile("Ana"))

    def race(self, landscape, mode=ArcadeMode):
        config = RaceConfig("7", mode=next(m for m in GAME_MODES if isinstance(m, mode)), landscape=landscape,
                            player=self.app.profile.setup())
        track = TrackFactory(config.track, config.car).create("7", config.mode.has_pit_lane, landscape)
        self.app.router.start_race(config, track, with_intro=False)
        for _ in range(3):
            self.app.tick(1 / 60)
        return self.app.scenes.current

    def test_ground_is_smooth_and_repeatable(self):
        a, b = Relief("7", "Mountain"), Relief("7", "Mountain")
        for x in range(0, 6000, 300):
            self.assertEqual(a.height(x, 900), b.height(x, 900))
            self.assertLess(abs(a.height(x + 10, 900) - a.height(x, 900)), 6)

    def test_camera_stays_behind_the_car_and_above_the_ground(self):
        relief = Relief("7", "Mountain")
        camera = ChaseCamera(relief)
        for heading in (0.0, 1.5, 3.0):
            for _ in range(300):
                camera.update(Vector2(900, 900), heading, Vector2(500, 0).rotate_rad(heading), 660, 1 / 60)
            eye = camera.eye()
            back = Vector2(eye.place.x - 900, eye.place.z - 900)
            self.assertLess(back.normalize().dot(Vector2(1, 0).rotate_rad(heading)), -0.98)
            self.assertGreater(eye.place.y, relief.height(eye.place.x, eye.place.z) + 10)
            self.assertGreater(camera.eye(True).forward.dot(-eye.forward), 0.5)

    def test_road_is_never_hidden_by_the_ground(self):
        """The colour in front of the car is asphalt, all around a circuit in the mountains."""
        scene = self.race(next(t for t in THEMES if t.name == "Mountain"), TimeTrialMode)
        player, track, stage = scene.session.player, scene.track, self.app.stage
        asphalt = Vector2(track.theme.asphalt[0], track.theme.asphalt[2])
        for i in range(24):
            player.place_on_track(track.pose_at(track.length * (i + 0.5) / 24, 40))
            scene._world.update(0.01, 1)
            stage.begin()
            scene._world.draw(1)
            stage.end()
            color = stage.snapshot().get_at((520, 640))
            with self.subTest(i=i):
                self.assertLess(Vector2(color.r, color.b).distance_to(asphalt), 26)

    def check(self, landscape):
        """Something else than sky and haze shows up, and the race goes on."""
        for mode in (ArcadeMode, EnduranceMode):
            self.race(landscape, mode)
            colors = {tuple(self.app.stage.snapshot().get_at((x, y)))[:3] for x in range(300, 980, 20) for y in range(200, 700, 20)}
            self.assertGreater(len(colors), 40)


for _theme in THEMES:
    setattr(ViewTest, f"test_{_theme.name.lower()}", lambda self, theme=_theme: self.check(theme))


if __name__ == "__main__":
    unittest.main()
