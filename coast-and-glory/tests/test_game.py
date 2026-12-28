import json
import math
import os
import tempfile
import threading
import time
import unittest
import unittest.mock
from pathlib import Path
from functools import lru_cache
from random import Random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from pygame import Vector3

from coast.app import Application
from coast.drive import MODELS, MODES, STELLA, Arcade, Autopilot, Controls, Driver, Phase, Run, Survival, TimeAttack, Vehicle
from coast.drive.actors import Actor
from coast.drive.garage import model_of
from coast.drive.rival import CHARACTERS
from coast.drive.stories import STORIES
from coast.drive.car import Car
from coast.drive.flow import FlowMeter
from coast.drive.passenger import Avoid, Collect, Passenger, Photo
from coast.drive.rival import Challenges
from coast.drive.traffic import LANE, Traffic, TrafficCar
from coast.events import CheckpointEvent, CrashEvent, EventBus, FlowEvent, LandingEvent, NearMissEvent, NewsEvent, PassengerEvent, PhotoEvent, RivalEvent, SkillEvent, SmashEvent, SoundEvent
from coast.radio import STATIONS, Broadcast, Receiver
from coast.radio.studio import Track, chord, pitch_of, tune
from coast.road import Chapter, Journey, PlantKind, Road, Solid, Spot
from coast.road.stages import ENDINGS, MAP, beyond
from coast.scenes import AlbumScene, DriveScene, FinaleScene, GameOverScene, GarageScene, LoadingScene, NameScene, PauseScene, ResultsScene, TitleScene
from coast.scores import ScoreBook
from coast.synth import Synth
from coast.view.canvas import Canvas
from coast.view.cars import vehicle_shape
from coast.ui import fitting_size, text_width
from coast.view.comic import ANGRY, CRIES, DARE, FACES, LAUGH, SULK, ComicBook, Quote, Strip, lettering
from coast.view.figures import FIGURES
from coast.view.finales import FINALES
from coast.view.gameovers import out_of_time, towed_away
from coast.view.mesh import MeshBuilder
from coast.view.landmarks import LANDMARKS
from coast.view.postcards import Postcards
from coast.view.shower import Shower
from coast.view.wreck import CarKit

STEP = 1 / 120
JOURNEY = Journey()


def road_to(row: int, column: int, journey: Journey = JOURNEY) -> Road:
    """One of the ways to a place on the map."""
    if row == 0:
        return journey.first
    before = next(place for place in ((row - 1, c) for c in range(len(MAP[row - 1]))) if (row, column) in beyond(*place))
    return next(branch for branch in road_to(*before, journey).branches if Journey.place_of(branch) == (row, column))


ROADS = [road_to(row, column) for row in range(len(MAP)) for column in range(len(MAP[row]))]


@lru_cache
def chapter(row: int, column: int) -> Chapter:
    made = Chapter(road_to(row, column))
    for _ in made.build():
        pass
    return made


class Fixed(Driver):
    def __init__(self, **controls) -> None:
        self.controls = Controls(**controls)

    def decide(self, run) -> Controls:
        return self.controls


def quiet_run(driver, events=None) -> Run:
    """A run that has started, without traffic."""
    run = Run(JOURNEY, events or EventBus(), driver, "test")
    run.phase = Phase.DRIVING
    run.traffic._filled_to = math.inf
    return run


def drive(run: Run, seconds: float) -> None:
    for _ in range(int(seconds / STEP)):
        run.step(STEP)


class RoadTest(unittest.TestCase):
    def test_points_are_evenly_spaced(self):
        for road in ROADS:
            for a, b in zip(road.points, road.points[1:]):
                self.assertAlmostEqual(math.hypot(b.x - a.x, b.z - a.z), road.SPACING, places=3)

    def test_bends_leave_room_for_the_ground_beside_the_road(self):
        """The strip beside the road is 300 wide."""
        for road in ROADS:
            self.assertGreater(1 / max(map(abs, road.curvatures)), 440)

    def test_roads_never_meet_again(self):
        """Neither the two behind a fork, nor a road and the one before it, nor a road and itself."""
        for road in ROADS:
            if road.forks:
                left, right = road.branches
                self.assertGreater(min(a.distance_to(b) for a in left.points[60:900:10] for b in right.points[60:900:10]), 600, road)
                for branch in road.branches:
                    self.assertGreater(min(a.distance_to(b) for a in branch.points[60::12] for b in road.points[-450:-60:12]), 600, road)
            points = road.points[::12]
            self.assertGreater(min(a.distance_to(b) for i, a in enumerate(points) for b in points[i + 8:]), 900, road)

    def test_every_way_leads_to_an_ending(self):
        ends = set()
        for way in range(2 ** (len(MAP) - 1)):
            road, names = JOURNEY.first, []
            while road:
                names.append(road.stage.name)
                road = road.branches[way >> len(names) - 1 & 1] if road.forks else None
            self.assertEqual(len(names), 6)
            ends.add(names[-1])
        self.assertEqual(ends, set(ENDINGS))
        self.assertEqual(len(ends), 10)
        self.assertEqual(len({stage.name for row in MAP for stage in row}), 25)

    def test_place_on_the_map(self):
        for road in ROADS:
            row, column = Journey.place_of(road)
            self.assertIs(MAP[row][column], road.stage)

    def test_same_stage_on_two_ways_is_the_same_road(self):
        a, b = JOURNEY.first.branches[0].branches[1], JOURNEY.first.branches[1].branches[0]
        self.assertIs(a.stage, b.stage)
        self.assertAlmostEqual(a.length, b.length)

    def test_plain_lies_below_the_roads(self):
        for road in ROADS:
            self.assertLess(road.low, min(point.y for point in road.points) - 20, road)

    def test_branches_continue_the_first_road(self):
        first = JOURNEY.first
        self.assertAlmostEqual(first.half_width(first.length), 2 * Road.HALF)
        for side, branch in zip((-1, 1), first.branches):
            self.assertLess(branch.place(0).distance_to(first.place(first.length, side * Road.HALF)), 0.01)

    def test_side_decides_at_the_fork_and_the_way_back_is_known(self):
        first = JOURNEY.first
        for side, branch in zip((-1, 1), first.branches):
            before = Spot(first, first.length - 50, side * 100)
            after = before.moved(120)
            self.assertIs(after.road, branch)
            self.assertAlmostEqual(before.to(after)[0], 120)
            back = after.moved(-120)
            self.assertIs(back.road, first)
            self.assertAlmostEqual(back.lateral, side * 100)

    def test_other_branch_is_out_of_reach(self):
        left, right = JOURNEY.first.branches
        self.assertIsNone(Spot(left, 100).to(Spot(right, 100)))


class ChapterTest(unittest.TestCase):
    PLACES = ((0, 0), (1, 1), (2, 2), (3, 0), (4, 3), (5, 6))

    def test_land_meets_the_road(self):
        for place in self.PLACES:
            road, terrain = chapter(*place).road, chapter(*place).terrain
            for distance in range(1000, int(road.length) - 500, 1700):
                spot = road.place(distance, road.half_width(distance) + 40)
                self.assertLess(abs(terrain.probe(spot.x, spot.z).height - spot.y), 14)

    def test_chapters_fit_together_at_a_fork(self):
        """The land where a chapter ends has the same shape in the next one."""
        before, after = chapter(0, 0), chapter(1, 1)
        for aside in (-1500, -600, 300, 900, 1800):
            for along in (-900, -200, 200, 900):
                spot = before.road.place(before.road.length + along if along < 0 else before.road.length, aside)
                self.assertAlmostEqual(before.terrain.probe(spot.x, spot.z).height, after.terrain.probe(spot.x, spot.z).height, places=3)

    def test_sea_is_on_the_left(self):
        for place in ((0, 0), (2, 2)):
            road, terrain = chapter(*place).road, chapter(*place).terrain
            left, right = (road.place(12000, side * 900) for side in (-1, 1))
            self.assertLess(terrain.probe(left.x, left.z).height, road.low)
            self.assertGreater(terrain.probe(right.x, right.z).height, road.low)

    def test_only_lamps_stand_close_to_the_road(self):
        for place in self.PLACES:
            made = chapter(*place)
            for plant in made.plants:
                self.assertGreater(made.terrain.probe(plant.place.x, plant.place.z).edge, 11 if plant.kind is PlantKind.LAMP else 22)

    def test_building_twice_does_not_double_the_obstacles(self):
        made = Chapter(road_to(1, 0))
        counts = []
        for _ in range(2):
            made.plants.clear()
            made.billboards.clear()
            for _ in made.build():
                pass
            counts.append(sum(len(made.road.solids_near(d)) for d in range(0, 30000, 200)))
        self.assertEqual(*counts)

    def test_sight_of_an_ending_stands_free(self):
        for road in ROADS:
            if road.goal:
                made = Chapter(road)
                for _ in made.build():
                    pass
                self.assertGreater(made.landmark.distance_to(road.place(road.goal + made.LANDMARK_AFTER)), Road.HALF + 150)
                self.assertFalse([plant for plant in made.plants if plant.place.distance_to(made.landmark) < 150 and plant.road is road and plant.size > 20], road)

    def test_nothing_hides_the_board_of_the_outing(self):
        for road in (road for road in ROADS if not road.goal):
            chapter = Chapter(road)
            for _ in chapter.build():
                pass
            side = chapter.open_side(road.stop)
            hiding = [plant for plant in chapter.plants if plant.side == side and not plant.kind.is_flat and road.stop - 800 < plant.distance < road.stop
                      and abs(plant.place.distance_to(road.place(plant.distance, 0))) < road.half_width(plant.distance) + 200]
            self.assertEqual(hiding, [], road.stage.name)
            self.assertLess(road.stop, road.length - 7400)    # before the next wish


class CarTest(unittest.TestCase):
    def test_top_speed(self):
        run = quiet_run(Fixed(throttle=1))
        car = run.car
        best = 0
        for _ in range(int(9 / STEP)):
            car.step(Controls(throttle=1), STEP)
            best = max(best, car.speed)
        self.assertTrue(600 < best < Car.TOP_SPEED + 30, best)

    def test_sharp_bend_pushes_a_fast_car_off_the_road(self):
        road = JOURNEY.first.branches[1]
        sharpest = max(range(len(road.curvatures)), key=lambda i: abs(road.curvatures[i])) * road.SPACING
        side = math.copysign(1, road.curvature_at(sharpest))
        car = Car(road)
        car.spot, car.speed = Spot(road, sharpest), Car.TOP_SPEED
        self.assertGreater(abs(car.push), car.agility())        # steering alone is not enough
        self.assertLess(abs(car.push) * Car.DRIFT_PUSH / Car.PUSH, car.agility())    # a drift is
        self.assertLess(car.push * side, 0)

    def test_drift_starts_with_a_tap_and_ends_with_countersteering(self):
        car = Car(JOURNEY.first)
        car.speed = 600
        car.step(Controls(1, 0, 1, True), STEP)
        self.assertIsNotNone(car.drift)
        for _ in range(60):
            car.step(Controls(1, 0, 1), STEP)
        self.assertGreater(car.drift.angle, 0.3)
        self.assertGreater(car.speed, 540)
        for _ in range(90):
            car.step(Controls(1, 0, -1), STEP)
        self.assertIsNone(car.drift)

    def test_no_drift_without_speed_or_steering(self):
        car = Car(JOURNEY.first)
        car.speed = 200
        car.step(Controls(1, 0, 1, True), STEP)
        self.assertIsNone(car.drift)
        car.speed = 600
        car.step(Controls(1, 0, 0), STEP)
        car.step(Controls(1, 0, 0, True), STEP)
        self.assertIsNone(car.drift)

    def test_crest_lifts_a_fast_car_and_it_lands_again(self):
        events, landings = EventBus(), []
        events.subscribe(LandingEvent, landings.append)
        run = quiet_run(Autopilot(1.0), events)
        run.time_left = 999
        was_flying = False
        while run.car.spot.road is JOURNEY.first:
            run.step(STEP)
            was_flying |= run.car.jump > 3
            self.assertLess(run.car.jump, 60)
        self.assertTrue(was_flying)
        self.assertFalse(run.car.is_flying)

    def test_rough_ground_slows_down(self):
        car = Car(JOURNEY.first)
        car.spot, car.speed = Spot(JOURNEY.first, 1000, 260), 650
        for _ in range(240):
            car.step(Controls(1), STEP)
        self.assertLess(car.speed, 420)


class RunTest(unittest.TestCase):
    def test_countdown_holds_the_car(self):
        run = Run(JOURNEY, EventBus(), Fixed(throttle=1), "a")
        drive(run, 2.9)
        self.assertEqual(run.car.speed, 0)
        drive(run, 1)
        self.assertGreater(run.car.speed, 100)

    def test_clock_ends_the_run(self):
        run = quiet_run(Fixed(throttle=1))
        run.time_left = 1.0
        drive(run, 1.2)
        self.assertIs(run.phase, Phase.TIME_UP)
        before = run.car.speed
        drive(run, 1)
        self.assertLess(run.car.speed, before)

    def test_outer_routes_reach_their_finish(self):
        for side, ending in ((-1, "Neon City"), (1, "Cloud Summit")):
            events, checkpoints = EventBus(), []
            events.subscribe(CheckpointEvent, checkpoints.append)
            run = quiet_run(Autopilot(0.9, side), events)
            while not run.is_over:
                run.step(1 / 60)
            self.assertIs(run.phase, Phase.ARRIVED)
            self.assertEqual((len(run.route), run.route[-1]), (6, ending))
            self.assertEqual([event.stage for event in checkpoints], run.route[1:])
            self.assertGreater(run.time_left, 10)

    def test_side_can_differ_at_each_fork(self):
        run = quiet_run(Autopilot(1.0, (1, -1, 1, -1, 1)))
        while not run.is_over:
            run.time_left = 99
            run.step(1 / 60)
        self.assertEqual(run.route, ["Azure Coast", "Silver Pass", "Lavender Hills", "Cherry Valley", "Emerald Highlands", "Starlight Castle"])

    def put_ahead(self, run, ahead, aside, speed=300.0, vehicle=Vehicle.SALOON):
        spot = run.car.spot
        other = TrafficCar(vehicle, (0, 0, 0), spot.moved(ahead, aside), 0, -1, speed)
        other.lane = round((spot.lateral + aside) / LANE)
        run.traffic.cars.append(other)
        return other

    def fast(self, events, lateral=0.0):
        run = quiet_run(Fixed(throttle=1), events)
        run.car.spot, run.car.speed = Spot(JOURNEY.first, 1200, lateral), 650
        return run

    def test_hard_hit_wrecks_and_the_car_comes_back(self):
        events, crashes = EventBus(), []
        events.subscribe(CrashEvent, crashes.append)
        run = self.fast(events)
        run.flow.level = 0.8
        self.put_ahead(run, 120, 0)
        drive(run, 0.6)
        self.assertEqual(len(crashes), 1)
        self.assertTrue(run.is_wrecked)
        self.assertEqual(run.flow.level, 0)
        run.traffic.cars.clear()
        drive(run, Run.CRASH_TIME)
        self.assertFalse(run.is_wrecked)
        self.assertGreater(run.car.speed, 200)
        self.assertLess(run.car.spot.edge, 0)

    def test_near_misses_count_in_a_row(self):
        events, misses = EventBus(), []
        events.subscribe(NearMissEvent, misses.append)
        run = self.fast(events, -42)
        for ahead in (150, 500):
            self.put_ahead(run, ahead, 38)
        for other in run.traffic.cars:
            other.lane = other.spot.lateral / LANE
        drive(run, 2.0)
        self.assertEqual([(event.points, event.in_a_row) for event in misses], [(500, 1), (1000, 2)])
        self.assertGreater(run.flow.level, 0.2)

    def test_wide_pass_is_no_near_miss(self):
        events, misses = EventBus(), []
        events.subscribe(NearMissEvent, misses.append)
        run = self.fast(events, -84)
        self.put_ahead(run, 150, 168)
        drive(run, 1)
        self.assertEqual(misses, [])

    def test_tree_wrecks(self):
        run = self.fast(EventBus())
        road = Road(JOURNEY.first.sections, Vector3(), 0.0, JOURNEY.first.stage)
        road.add_solid(Solid(1300, 200, 10, 60))
        run.car.spot = Spot(road, 1200, 200)
        drive(run, 0.3)
        self.assertTrue(run.is_wrecked)

    def test_traffic_leaves_a_way_through(self):
        """A wall of three cars may form for a moment, but not last."""
        walls = looks = 0
        for seed in "ab":
            run = Run(JOURNEY, EventBus(), Autopilot(0.9), seed)
            run.time_left = 999
            for _ in range(40):
                drive(run, 1)
                near = [(gap[0], other.lane) for other in run.traffic.cars if (gap := run.car.spot.to(other.spot)) and 0 < gap[0] < 1500]
                looks += 1
                walls += any({lane for ahead, lane in near if abs(ahead - x) < 110} == {-1, 0, 1} for x, _ in near)
        self.assertLess(walls / looks, 0.03)

    def test_slow_driving_does_not_cause_a_jam(self):
        run = Run(JOURNEY, EventBus(), Fixed(throttle=0), "jam")
        run.phase = Phase.DRIVING
        for _ in range(60 * 60):
            run.time_left, run.car.speed = 99, 280.0
            run.car.spot = Spot(run.car.spot.road, run.car.spot.distance, 0.0)
            run.traffic.step(run.car.spot, 1 / 60)
            run.car.spot = run.car.spot.moved(280 / 60)
        near = [car for car in run.traffic.cars if (gap := run.car.spot.to(car.spot)) and 0 < gap[0] < 3000]
        self.assertLess(len(near), 16)


class PassengerTest(unittest.TestCase):
    def setUp(self):
        self.events, self.said, self.photos = EventBus(), [], []
        self.events.subscribe(PassengerEvent, self.said.append)
        self.events.subscribe(PhotoEvent, self.photos.append)
        self.run_ = quiet_run(Fixed(throttle=1), self.events)
        self.passenger = self.run_.passenger

    def at(self, road, distance, seconds=0.0):
        self.run_.car.spot = Spot(road, distance)
        self.passenger.step(self.run_, seconds)

    def dare(self, request):
        self.passenger._dares_at = 0.0
        self.passenger.request = request

    def test_first_wish_comes_true_at_its_place(self):
        first = JOURNEY.first
        self.at(first, 1000)
        self.assertIsNone(self.passenger.wish)
        self.at(first, 2100)
        self.assertEqual((self.passenger.wish.stage.name, self.passenger.wish.side), ("Azure Coast", 0))
        self.assertIn("ice cream", self.said[-1].text)
        self.at(first, first.stop + 1)
        self.assertIn(self.said[-1].text, Passenger.CHEESE)
        self.assertEqual([(event.stage, event.is_golden) for event in self.photos], [("Azure Coast", False)])
        self.assertEqual(self.run_.score, Passenger.POINTS)
        self.at(first, first.stop + 50)
        self.assertEqual(len(self.photos), 1)

    def wish_at_fork(self):
        first = JOURNEY.first
        self.at(first, 2100)
        self.at(first, first.stop + 1)
        self.at(first, first.length - 6900)
        return self.passenger.wish

    def test_arrow_points_to_the_wanted_road(self):
        for _ in range(4):
            self.setUp()
            wish = self.wish_at_fork()
            self.assertIs(wish.road, JOURNEY.first.branches[wish.side > 0])
            self.assertIs(wish.road.stage, wish.stage)

    def test_right_road_leads_to_a_photo(self):
        road = self.wish_at_fork().road
        self.at(road, 10)
        self.assertTrue(self.said[-1].is_happy)
        self.assertEqual(self.passenger.wish.side, 0)
        self.at(road, road.stop + 1)
        self.assertEqual(self.photos[-1].stage, road.stage.name)

    def test_wrong_road_can_be_made_up_for(self):
        for is_granted in (False, True):
            self.setUp()
            road = self.wish_at_fork().road.sibling
            self.at(road, 10)
            self.assertIs(self.said[-1].is_happy, False)
            self.assertIsNone(self.passenger.wish)
            self.at(road, road.length * 0.12)
            self.assertEqual(self.passenger.request.reason, Passenger.PEACE)
            self.passenger.request.granted = is_granted
            self.passenger._judge(self.run_, self.passenger.request)
            self.at(road, road.stop + 1)
            self.assertEqual(len(self.photos), 1 + is_granted)

    def test_dare_makes_the_photo_golden(self):
        first = JOURNEY.first
        self.at(first, 2100)
        self.dare(Collect("Overtake!", 10, self.run_, "overtaken", 3))
        self.run_.overtaken += 2
        self.at(first, 2200, 1)
        self.assertIsNotNone(self.passenger.request)
        self.run_.overtaken += 1
        self.at(first, 2300, 1)
        self.assertTrue(self.said[-1].is_happy)
        self.at(first, first.stop + 1)
        self.assertTrue(self.photos[0].is_golden)
        self.assertEqual(self.run_.score, Passenger.POINTS + Passenger.GOLD)

    def test_time_for_a_dare_runs_out(self):
        self.at(JOURNEY.first, 2100)
        self.dare(Collect("Overtake!", 10, self.run_, "overtaken", 3))
        self.at(JOURNEY.first, 2200, 11)
        self.assertIsNone(self.passenger.request)
        self.assertIs(self.said[-1].is_happy, False)

    def test_smooth_ride(self):
        self.at(JOURNEY.first, 2100)
        for bumps, is_happy in ((0, True), (1, False)):
            self.dare(Avoid("No bumps!", 5, self.run_, ("bumps", "crashes")))
            self.run_.bumps += bumps
            self.at(JOURNEY.first, 2200, 6)
            self.assertIs(self.said[-1].is_happy, is_happy)

    def test_every_dare_can_come_up_and_has_a_reason(self):
        self.run_.car.spot = Spot(road_to(1, 1), 3000)
        dares = [self.passenger._think_of_something(self.run_) for _ in range(200)]
        self.assertEqual({dare.text for dare in dares}, {text for _, text in Passenger.DARES.values()})
        self.assertTrue(all(dare.reason for dare in dares))

    def test_every_stage_has_an_outing_with_pictures(self):
        cards = Postcards()
        for road in ROADS:
            name = road.stage.name
            self.assertTrue(road.stage.outing.caption)
            place, photo = cards.place(name), cards.photo(name)
            self.assertEqual(place.get_size(), Canvas.SIZE)
            self.assertNotEqual(pygame.image.tobytes(place, "RGB"), pygame.image.tobytes(photo, "RGB"))
            self.assertIs(cards.photo(name), photo)

    def test_every_ending_is_special(self):
        self.assertEqual(set(FINALES), set(ENDINGS))
        self.assertEqual(set(LANDMARKS), set(ENDINGS))
        for stage in MAP[-1]:
            Shower(stage.ending.shower, stage.ending.colors, (320, 180)).draw(pygame.Surface((320, 180)), 2.5)
            pictures = []
            for time in (0.5, 1.9, 3.3):
                canvas = Canvas(time)
                FINALES[stage.name](canvas, True)
                pictures.append(pygame.image.tobytes(canvas.finish(), "RGB"))
            self.assertEqual(len(set(pictures)), 3, stage.name)    # it moves

    def test_any_ending_makes_the_friend_happy(self):
        before = road_to(4, 2)
        self.at(before, 100)
        self.at(before, before.length - 6900)
        wanted = self.passenger.wish
        for road in before.branches:
            self.passenger.wish, self.passenger._road = wanted, before
            self.at(road, 10)
            self.assertTrue(self.said[-1].is_happy)
            self.assertIs(self.passenger.wish.stage, road.stage)
            score = self.run_.score
            self.at(road, road.goal)
            self.assertEqual(self.photos[-1].stage, road.stage.name)
            self.assertTrue(self.passenger.photos[-1].is_grand)
            self.assertEqual(self.run_.score - score, Passenger.GRAND)


class RivalTest(unittest.TestCase):
    def race(self, driver, seed="r"):
        events, seen = EventBus(), []
        events.subscribe(RivalEvent, seen.append)
        run = Run(JOURNEY, events, driver, seed)
        run.phase, run.time_left = Phase.DRIVING, 99
        road = road_to(1, 0)
        run.car.spot, run.car.speed = Spot(road, road.length * Challenges.COMES_AT - 100), 600
        run.traffic._filled_to = run.car.spot.travelled + 800
        run.stories.step = lambda *_: None    # nobody else interferes
        return run, seen

    def test_none_in_the_first_stage(self):
        run, seen = self.race(Fixed(throttle=1))
        run.car.spot = Spot(JOURNEY.first, 20000)
        run.challenges.step(run, STEP)
        self.assertIsNone(run.challenges.rival)

    def test_race_to_the_fork(self):
        run, seen = self.race(Autopilot(0.95))
        was_ahead = False
        while len(seen) < 2:
            run.time_left = 50
            run.step(1 / 60)
            if run.challenges.rival:
                was_ahead |= run.challenges.rival.spot.travelled > run.car.spot.travelled
        self.assertTrue(was_ahead)
        self.assertEqual((seen[0].name, seen[0].is_beaten, seen[1].name), ("Vega", None, "Vega"))
        self.assertEqual((run.challenges.met, run.challenges.beaten), (1, int(seen[1].is_beaten)))
        self.assertIsNone(run.challenges.rival)

    def test_who_is_first_wins(self):
        for lead, is_beaten in ((300, True), (-300, False)):
            run, seen = self.race(Fixed())
            while not run.challenges.rival:
                run.step(STEP)
            road, finish = run.car.spot.road, run.challenges.finish
            run.car.spot = Spot(road, finish - road.begins_at + min(0, lead) + 1)
            run.challenges.rival.spot = Spot(road, finish - road.begins_at - max(0, lead) + 1)
            score, left = run.score, run.time_left
            run.challenges.step(run, STEP)
            self.assertIs(seen[-1].is_beaten, is_beaten)
            self.assertEqual((run.score - score, run.time_left - left), (Challenges.POINTS, Challenges.SECONDS) if is_beaten else (0, 0))

    def test_rival_is_never_cleared_away(self):
        run, _ = self.race(Autopilot(0.9))
        while not run.challenges.rival:
            run.step(STEP)
        run.traffic.clear(run.car.spot, 9000, 9000)
        self.assertEqual(run.traffic.cars, [run.challenges.rival])

    def test_race_on_the_last_road_ends_at_the_finish(self):
        run, _ = self.race(Fixed())
        road = road_to(5, 0)
        run.car.spot = Spot(road, road.length * 0.5)
        run.challenges.step(run, STEP)
        self.assertEqual(run.challenges.finish, road.begins_at + road.goal)


class TextTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_fitting_size_is_the_largest_that_fits(self):
        for text in ("Old Baron was faster", "Choose your road", "You beat Nightjar!", "I want to have a coffee at the harbour in Pine Fjord!"):
            for size, width in ((76, 440), (76, 540), (24, 520), (30, 200)):
                fitting = fitting_size(text, size, width, True)
                self.assertTrue(12 <= fitting <= size)
                if fitting > 12:
                    self.assertLessEqual(text_width(text, fitting, True), width)
                if fitting < size:
                    self.assertGreater(text_width(text, fitting + 2, True), width)


class ComicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_everybody_has_a_face_and_something_to_say(self):
        self.assertEqual({who.name for who in CHARACTERS}, set(FACES))
        lines = [line for who in CHARACTERS for quarrel in who.quarrels for line in (quarrel.dare, quarrel.beaten, quarrel.winning)]
        self.assertEqual(len({line.text for line in lines}), len(lines))
        for line in lines:
            self.assertTrue(line.text and line.answer)
        for mood in (ANGRY, LAUGH):
            self.assertEqual(set(CRIES[mood]), set(FACES))

    def test_moods_look_different_and_move(self):
        book, seen = ComicBook(), set()
        for who in CHARACTERS:
            for mood in (DARE, ANGRY, LAUGH):
                seen.add(pygame.image.tobytes(book._picture(who.name, mood, 0), "RGB"))
            for mood in (ANGRY, LAUGH):
                seen.add(pygame.image.tobytes(book._picture(who.name, mood, 1), "RGB"))
        self.assertEqual(len(seen), 5 * len(CHARACTERS))

    def test_every_line_fits_into_its_panel(self):
        for who in CHARACTERS:
            for quarrel in who.quarrels:
                for line in (quarrel.dare, quarrel.beaten, quarrel.winning):
                    for text in (line.text, line.answer):
                        rows = ComicBook._rows(text.upper(), 14, 152)
                        self.assertLessEqual(len(rows), 5, text)
                        self.assertLessEqual(max(lettering(14).size(row)[0] for row in rows), 156, text)

    def test_strip_shows_one_after_the_other_and_goes(self):
        strip = Strip(ComicBook(), Quote("Vega", "Slow!", LAUGH), Quote("friend", "Grr.", SULK))
        areas = []
        for age in (0.5, 0.6, 0.7, Strip.ANSWER_AFTER + 1, Strip.LASTS + 1):
            target = pygame.Surface((1280, 720), pygame.SRCALPHA)
            strip.age = age
            strip.draw(target)
            areas.append(target.get_bounding_rect())
        self.assertTrue(0 < areas[0].h < 190 < areas[3].h)
        self.assertGreater(areas[3].x, 860)     # the road stays free
        self.assertTrue(strip.is_over)

    def test_the_end_of_a_quarrel_fits_its_beginning(self):
        for lead in (300, -300):
            for seed in "abcdef":
                events, seen = EventBus(), []
                events.subscribe(RivalEvent, seen.append)
                run = Run(JOURNEY, events, Fixed(), seed)
                run.phase, road = Phase.DRIVING, road_to(1, 0)
                run.stories.step = lambda *_: None
                run.car.spot = Spot(road, road.length * 0.5)
                run.challenges.step(run, STEP)
                there = run.challenges.finish - road.begins_at
                run.car.spot, run.challenges.rival.spot = Spot(road, there + lead), Spot(road, there + 1 if lead < 0 else there - 200)
                run.challenges.step(run, STEP)
                quarrel = next(q for q in CHARACTERS[0].quarrels if q.dare.text == seen[0].text)
                self.assertEqual(seen[1].text, (quarrel.beaten if lead > 0 else quarrel.winning).text)


class FlowTest(unittest.TestCase):
    def test_full_meter_gives_a_boost_that_ends(self):
        flow = FlowMeter()
        self.assertFalse(flow.add(0.6))
        self.assertTrue(flow.add(0.5))
        self.assertFalse(flow.add(0.5))    # nothing more while it runs
        for _ in range(int((flow.BOOST + 0.1) / STEP)):
            flow.step(STEP)
        self.assertFalse(flow.is_active)
        self.assertEqual(flow.level, 0)

    def test_flow_is_faster(self):
        speeds = []
        for in_flow in (False, True):
            car = Car(JOURNEY.first)
            car.speed = 680
            for _ in range(300):
                car.step(Controls(1), STEP, in_flow)
            speeds.append(car.speed)
        self.assertGreater(speeds[1], speeds[0] + 60)


class GarageTest(unittest.TestCase):
    def drive_in(self, name, ahead=(), speed=600, lateral=0, vehicle=Vehicle.SALOON, seconds=0.5, **controls):
        run = Run(JOURNEY, EventBus(), Fixed(**({"throttle": 1} | controls)), "test", None, model_of(name))
        run.phase, run.traffic._filled_to = Phase.DRIVING, math.inf
        run.stories.step = lambda *_: None
        run.car.spot, run.car.speed = Spot(JOURNEY.first, 3000, lateral), speed
        run.traffic.cars += [TrafficCar(vehicle, (0, 0, 0), Spot(JOURNEY.first, 3000 + gap, lateral), 0, 0, 300) for gap in ahead]
        drive(run, seconds)
        return run

    def test_stella_drives_as_ever(self):
        car = Car(JOURNEY.first)
        for name in ("TOP_SPEED", "FLOW_SPEED", "ACCELERATION", "SIDEWAYS", "PUSH", "ROUGH_SPEED"):
            self.assertEqual(getattr(car, name), getattr(Car, name))
        self.assertIsNone(car.skill)

    def test_every_model_is_its_own(self):
        for field in ("name", "vehicle", "paint", "ability"):
            self.assertEqual(len({getattr(model, field) for model in MODELS}), len(MODELS))
        for model in MODELS:
            for name, value in model.stats:
                self.assertTrue(0.1 <= value <= 1, (model.name, name, value))
            others = [other for other in MODELS if other is not model]
            self.assertFalse(any(all(a[1] >= b[1] for a, b in zip(other.stats, model.stats)) and not model.skill and model is not STELLA
                                 and other.ability == model.ability for other in others))
        self.assertIs(model_of("nonsense"), STELLA)

    def test_every_model_can_take_every_road(self):
        """Along each road's sharpest bend a drift must be enough to stay on it."""
        sharpest = max(abs(k) for row in range(len(MAP)) for column in range(len(MAP[row])) for k in road_to(row, column).curvatures)
        for model in MODELS:
            car = Car(JOURNEY.first, model)
            self.assertLess(sharpest * car.TOP_SPEED ** 2 * car.DRIFT_PUSH, car.SIDEWAYS * 1.1, model.name)

    def test_bull_bar_pushes_cars_but_not_buses(self):
        run = self.drive_in("Bison", (100,))
        self.assertEqual((run.crashes, run.bumps), (0, 1))
        self.assertGreater(run.car.speed, 480)
        self.assertEqual(self.drive_in("Bison", (130,), vehicle=Vehicle.BUS).crashes, 1)
        self.assertEqual(self.drive_in("Stella", (100,)).crashes, 1)

    def test_leap_clears_what_is_ahead(self):
        for vehicle in (Vehicle.SALOON, Vehicle.BUS, Vehicle.HAULER):
            run = self.drive_in("Hopper", (210,), vehicle=vehicle, seconds=1.3, skill=True)
            self.assertEqual((run.crashes, run.bumps), (0, 0), vehicle)
            self.assertGreater(run.car.spot.distance, 3400)
        drive(run, 1.5)
        self.assertFalse(run.car.is_flying)

    def test_dash_is_faster_than_flow_and_ends(self):
        run = self.drive_in("Bolt", seconds=1.2, skill=True)
        self.assertGreater(run.car.speed, run.car.FLOW_SPEED + 40)
        self.assertTrue(run.car.is_dashing)
        drive(run, 1)
        self.assertFalse(run.car.is_dashing)
        self.assertLess(run.car.skill.level, 0.3)    # holding the button does not help

    def test_slow_motion_slows_the_world(self):
        usual, slow = self.drive_in("Chrono", seconds=1), self.drive_in("Chrono", seconds=1, skill=True)
        self.assertLess(slow.car.spot.distance - 3000, 0.5 * (usual.car.spot.distance - 3000))
        self.assertLess(slow.time_driven, 0.5)

    def test_slipstream_pulls_the_spear(self):
        towed, usual = Car(JOURNEY.first, model_of("Spear")), Car(JOURNEY.first, model_of("Spear"))
        towed.is_towed, towed.speed, usual.speed = True, 745, 745
        for _ in range(180):
            towed.step(Controls(1), STEP)
            usual.step(Controls(1), STEP)
        self.assertGreater(towed.speed, usual.speed + 40)

    def test_sidewinder_keeps_its_speed_in_drifts(self):
        speeds = {}
        for name in ("Stella", "Sidewinder"):
            car = Car(JOURNEY.first, model_of(name))
            car.speed = 600
            car.step(Controls(0, 0, 1, slide=True), STEP)
            for _ in range(60):
                car.step(Controls(0, 0, 1), STEP)
            self.assertIsNotNone(car.drift)
            speeds[name] = car.speed
        self.assertGreater(speeds["Sidewinder"], speeds["Stella"] + 15)

    def test_scarab_is_fast_beside_the_road_and_ignores_slime(self):
        speeds = {}
        for name in ("Stella", "Scarab"):
            car = Car(JOURNEY.first, model_of(name))
            car.spot, car.speed = Spot(JOURNEY.first, 1000, 260), 600
            for _ in range(240):
                car.step(Controls(1), STEP)
            speeds[name] = car.speed
            run = self.drive_in(name, seconds=0)
            run.stories.actors.append(Actor("slime", Spot(JOURNEY.first, 3100), effect="slick", half=(20, 20), tall=2))
            drive(run, 0.4)
            self.assertEqual(run.slips_for > 0, name == "Stella")
        self.assertGreater(speeds["Scarab"], speeds["Stella"] + 150)

    def test_skill_waits_until_it_is_charged(self):
        run = self.drive_in("Bolt", seconds=1.7, skill=True)
        used = []
        run.events.subscribe(SkillEvent, used.append)
        run.time_left = 99
        drive(run, 7)
        self.assertFalse(used)
        drive(run, 1.5)
        self.assertEqual(len(used), 1)

    def test_table_remembers_the_car(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            path.write_text(json.dumps({"name": "BAD", "tables": {"Arcade": [["BAD", 281852, "Neon City"]]}}))    # from before there were cars
            book = ScoreBook(path)
            self.assertEqual((book.car, book.table()[0].car, book.name), (STELLA.name, STELLA.name, "BAD"))
            book.car = "Bison"
            book.submit("Neon City", 300000)
            again = ScoreBook(path)
            self.assertEqual(([entry.car for entry in again.table()], again.car), (["Bison", STELLA.name], "Bison"))


class ModeTest(unittest.TestCase):
    def run_in(self, mode, events=None, **controls):
        run = Run(JOURNEY, events or EventBus(), Fixed(**(controls or {"throttle": 1})), "test", mode())
        run.phase, run.traffic._filled_to = Phase.DRIVING, math.inf
        return run

    def test_only_the_arcade_clock_ends_a_run(self):
        for mode in MODES:
            run = self.run_in(mode)
            run.time_left = 1.0
            drive(run, 2)
            self.assertEqual(run.phase, Phase.TIME_UP if mode is Arcade else Phase.DRIVING)

    def test_time_attack_counts_up_and_gives_seconds_back(self):
        run = self.run_in(TimeAttack)
        drive(run, 5)
        self.assertAlmostEqual(run.mode.time(run), 5, delta=0.05)
        run.mode.beat(run, 3)
        run.mode.photo(run, True)
        self.assertEqual(run.mode.time(run), 0)
        self.assertEqual(TimeAttack.text(12345), "2:03.45")

    def test_survival_ends_with_the_third_crash(self):
        run = self.run_in(Survival)
        for lives in (2, 1, 0):
            self.assertIs(run.phase, Phase.DRIVING)
            run.car.speed = 600
            run._crash(Vector3(100, 0, 0))
            self.assertEqual(run.mode.lives, lives)
            drive(run, run.CRASH_TIME + 0.1)
        self.assertIs(run.phase, Phase.WRECKED)
        self.assertTrue(run.is_over and run.is_wrecked)

    def test_survival_rewards_fast_driving_without_a_scratch(self):
        run = self.run_in(Survival)
        run.car.speed = 600
        self.assertEqual(run.mode.factor(run, 100), 1)
        run.mode.factor(run, 25000)
        self.assertEqual(run.mode.multiplier, 3)
        run.mode.factor(run, 90000)
        self.assertEqual(run.mode.multiplier, 5)
        run.mode.bump(run)
        self.assertEqual(run.mode.multiplier, 1)
        run.car.speed = 300
        self.assertEqual(run.mode.factor(run, 100), 0)

    def test_stage_without_a_crash_gives_a_life_back(self):
        run = self.run_in(Survival)
        run.crashes, run.mode.lives = 1, 2
        run.mode.enter(run, 60)
        self.assertEqual(run.mode.lives, 2)
        run.mode.enter(run, 60)
        run.mode.enter(run, 60)
        self.assertEqual(run.mode.lives, 3)


class StoryTest(unittest.TestCase):
    ENDS = {"The visitors": (1, -1, 1, -1, 1), "The gang war": (-1, 1, -1, 1, 1), "The lost load": (1, 1, -1, -1, -1), "The Dino Park": (-1, -1, 1, 1, -1)}

    def test_every_story_runs_through_and_each_act_is_seen_once(self):
        for name, sides in self.ENDS.items():
            events, news, sounds = EventBus(), [], []
            events.subscribe(NewsEvent, news.append)
            events.subscribe(SoundEvent, sounds.append)
            run = Run(JOURNEY, events, Autopilot(0.92, sides), name)
            run.stories.chosen = (name, name)
            run.phase, kinds = Phase.DRIVING, set()
            while len(run.route) < 4:
                run.time_left = 60
                run.step(1 / 60)
                kinds |= {actor.kind for actor in run.stories.actors}
                self.assertLess(len(run.stories.actors), 140)
            self.assertEqual(run.stories.seen, 3, name)
            self.assertEqual(len({item.text for item in news[:3]}), 3)
            self.assertTrue(sounds)
            self.assertLessEqual(kinds - {""}, set(FIGURES))

    def test_two_different_stories_on_every_journey(self):
        for seed in range(20):
            self.assertEqual(len(set(Run(JOURNEY, EventBus(), Fixed(), f"{seed}").stories.chosen)), 2)

    def meet(self, effect, speed=600, throttle=1, **more):
        events, smashed = EventBus(), []
        events.subscribe(SmashEvent, smashed.append)
        run = quiet_run(Fixed(throttle=throttle), events)
        road = JOURNEY.first
        run.car.spot, run.car.speed = Spot(road, 3000), speed
        run.stories.step(run, 0)
        run.stories.actors.append(Actor("barrel", Spot(road, 3100), effect=effect, half=(10, 10), **more))
        drive(run, 0.4 if speed > 300 else 0.6)
        return run, smashed

    def test_light_things_fly_away(self):
        run, smashed = self.meet("bump", is_light=True)
        self.assertEqual((len(smashed), run.bumps, run.crashes), (1, 1, 0))
        self.assertLess(run.car.speed, 590)
        self.assertGreater(run.car.speed, 400)

    def test_slime_makes_the_car_slide(self):
        run, smashed = self.meet("slick", tall=2)
        self.assertGreater(run.slips_for, 0)
        self.assertEqual((len(smashed), run.bumps), (1, 0))

    def test_heavy_things_wreck_a_fast_car_and_stop_a_slow_one(self):
        self.assertEqual(self.meet("crash")[0].crashes, 1)
        run, _ = self.meet("crash", 220, 0)
        self.assertEqual(run.crashes, 0)
        self.assertGreater(run.bumps, 0)

    def test_flying_things_do_not_hurt(self):
        self.assertFalse(self.meet("bump", above=60)[1])

    def test_traffic_goes_round_a_roadblock(self):
        run = quiet_run(Fixed())
        road = JOURNEY.first
        run.car.spot = Spot(road, 3000)
        run.stories.step(run, 0)
        run.stories.actors.append(Actor("police_car", Spot(road, 4200, LANE), effect="crash", half=(15, 24)))
        other = TrafficCar(Vehicle.SALOON, (0, 0, 0), Spot(road, 3300, LANE), 1, -1, 300)
        run.traffic.cars.append(other)
        while other.spot.distance < 4200:
            run.step(STEP)
        self.assertLess(other.spot.lateral, LANE - 36)


class ScoreTest(unittest.TestCase):
    OLD = {"Silver Pass": 28228, "Neon City": 96265, "Lost Temple": 260871}

    def test_best_is_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            book = ScoreBook(path)
            entry = book.submit("Red Canyon", 900)
            book.sign(entry, "MIA")
            again = ScoreBook(path)
            self.assertEqual((again.best("Red Canyon"), again.table()[0].name, again.name), (900, "MIA", "MIA"))

    def test_scores_from_before_there_were_names_stay(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            path.write_text(json.dumps(self.OLD))
            book = ScoreBook(path)
            self.assertEqual(json.loads(path.read_text()), self.OLD)    # reading changes nothing
            self.assertEqual([entry.value for entry in book.table()], [260871, 96265, 28228])
            book.submit("Neon City", 100000)
            self.assertEqual(json.loads((Path(folder) / "scores-old.json").read_text()), self.OLD)
            again = ScoreBook(path)
            self.assertEqual({name: again.best(name) for name in self.OLD}, {**self.OLD, "Neon City": 100000})
            again.submit("Neon City", 110000)
            self.assertEqual(json.loads((Path(folder) / "scores-old.json").read_text()), self.OLD)

    def test_table_keeps_ten_and_the_best_of_every_ending(self):
        book = ScoreBook()
        self.assertTrue(book.submit("Sunset Beach", 5))
        for i in range(12):
            self.assertTrue(book.submit("Neon City", 100 + i))
        self.assertIsNone(book.submit("Neon City", 50))
        self.assertIsNone(book.submit("Neon City", 0))
        self.assertEqual([entry.value for entry in book.table()], list(range(111, 101, -1)))
        self.assertEqual(book.best("Sunset Beach"), 5)

    def test_shorter_times_are_better(self):
        book = ScoreBook()
        slow, fast = book.submit("Neon City", 36000, "Time Attack"), book.submit("Neon City", 33000, "Time Attack")
        self.assertEqual(book.table("Time Attack"), [fast, slow])
        self.assertTrue(book.is_best(fast, "Time Attack") and not book.is_best(slow, "Time Attack"))
        self.assertFalse(book.table("Arcade"))

    def test_endings_found(self):
        book = ScoreBook()
        book.submit("Unfinished", 100)
        book.submit("Neon City", 100)
        book.submit("Lost Temple", 100, "Survival")
        self.assertEqual(book.found(ENDINGS), ["Neon City", "Lost Temple"])

    def test_broken_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            for content in ("nonsense", "[1, 2]", json.dumps({"a": None}), json.dumps({"tables": {"Arcade": 3}, "name": "A"})):
                path.write_text(content)
                self.assertEqual(ScoreBook(path).best(), 0)


class SoundTest(unittest.TestCase):
    def test_every_song_has_three_layers_that_fit_together(self):
        for station in STATIONS:
            for song in station.songs:
                layers = song.score(Synth(3000)).layers()
                self.assertEqual((len(layers), len({len(layer) for layer in layers})), (3, 1), song.title)
                self.assertLessEqual(max(map(abs, map(sum, zip(*layers)))), 0.91, song.title)
                self.assertGreater(len(layers[0]) / 3000, 15)
                for layer in layers:
                    self.assertGreater(max(layer), 0.05, song.title)

    def test_melodies_fill_their_bars(self):
        for station in STATIONS:
            for song in station.songs:
                track = song.score
                if issubclass(track, Track) and hasattr(track, "MELODY"):
                    bars = math.ceil(max(at + length for at, _, length in track.MELODY) / track.BAR)
                    self.assertIn(bars, (len(track.CHORDS.split()), len(track.CHORDS.split()) - 1, 4), song.title)

    def test_notes_and_chords(self):
        self.assertEqual([pitch_of(name) for name in ("C4", "A4", "Bb3", "F#5")], [60, 69, 58, 78])
        self.assertEqual(tune("C4/4 -/2 | E4/2"), ((0, 60, 4), (6, 64, 2)))
        bass, tones = chord("Am7")
        self.assertEqual((bass % 12, {tone % 12 for tone in tones}), (9, {9, 0, 4, 7}))

    def test_stations_are_different(self):
        for field in ("name", "frequency", "style", "color", "jingle"):
            self.assertEqual(len({getattr(station, field) for station in STATIONS}), len(STATIONS))
        self.assertEqual(len({song.key for station in STATIONS for song in station.songs}), 2 * len(STATIONS))
        self.assertEqual([station.frequency for station in STATIONS], sorted(station.frequency for station in STATIONS))

    def test_receiver_goes_round_and_comes_on_again(self):
        radio = Receiver("Thunder")
        radio.tune(1), radio.tune(1)
        self.assertEqual(radio.station.name, STATIONS[0].name)
        radio.next_song()
        self.assertIs(radio.song, STATIONS[0].songs[1])
        radio.switch()
        self.assertFalse(radio.is_on)
        radio.tune(-1)    # only switches it on
        self.assertEqual((radio.is_on, radio.station.name), (True, STATIONS[0].name))
        radio.tune(-1)
        self.assertIs(radio.station, STATIONS[-1])
        for _ in range(240):
            radio.step(1 / 60)
        self.assertEqual(radio.shown_for, 0)
        self.assertAlmostEqual(radio.needle, STATIONS[-1].frequency, 2)
        self.assertEqual(Receiver("nonsense").station.name, "Radio Mistral")

    def wait_for(self, broadcast, count):
        until = time.perf_counter() + 40
        while len(broadcast.songs) < count and time.perf_counter() < until:
            time.sleep(0.02)
        self.assertEqual(len(broadcast.songs), count)

    def test_helpers_deliver_everything(self):
        first = STATIONS[5]
        broadcast = Broadcast(2000, 1, first)
        self.wait_for(broadcast, 14)
        self.assertEqual(broadcast._keys[0], first.songs[0].key)
        self.assertEqual(set(broadcast._keys[:7]), {station.songs[0].key for station in STATIONS})
        self.assertEqual([helper.wait(5) for helper in broadcast._helpers], [0] * Broadcast.HELPERS)
        for song in first.songs:
            self.assertEqual(broadcast.songs[song.key], [Synth.pack(layer) for layer in song.score(Synth(2000)).layers()])

    def test_songs_come_without_the_helper_too(self):
        with unittest.mock.patch("coast.radio.broadcast.subprocess.Popen", side_effect=OSError):
            broadcast = Broadcast(2000, 1, STATIONS[0])
            self.wait_for(broadcast, 14)

    def test_helpers_go_when_the_game_is_closed(self):
        broadcast = Broadcast(22050, 1, STATIONS[0])
        while len(broadcast._helpers) < Broadcast.HELPERS:
            time.sleep(0.01)
        broadcast.close()
        self.assertNotIn(None, [helper.poll() for helper in broadcast._helpers])
        self.assertFalse(broadcast._folder.exists())

    def test_station_is_remembered(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            book = ScoreBook(path)
            book.station = "Pulse"
            book.remember()
            self.assertFalse(path.exists())    # nothing to remember it with yet
            book.submit("Neon City", 100)
            book.station = "Thunder"
            book.remember()
            again = ScoreBook(path)
            self.assertEqual((again.station, again.best()), ("Thunder", 100))
            for content in ("nonsense", json.dumps({"Neon City": 5})):    # broken or old files stay as they are
                path.write_text(content)
                ScoreBook(path).remember()
                self.assertEqual(path.read_text(), content)


class ShapeTest(unittest.TestCase):
    def test_every_vehicle_can_be_built(self):
        for vehicle in Vehicle:
            data = vehicle_shape(vehicle).data
            xs = data[0::11]
            self.assertAlmostEqual(max(xs) - min(xs), vehicle.length, delta=8)

    def test_every_figure_can_be_built(self):
        for name, (paint, rate) in FIGURES.items():
            poses = [MeshBuilder(), MeshBuilder()]
            for pose, builder in enumerate(poses):
                paint(builder, pose)
                self.assertGreater(builder.count, 5, name)
            self.assertEqual(bool(rate), poses[0].data != poses[1].data, name)

    def test_kit_is_complete(self):
        kit = CarKit.of(Vehicle.ROADSTER)
        self.assertEqual(sum(map(len, kit.values())), len(vehicle_shape(Vehicle.ROADSTER).data) + len(CarKit._insides().data))
        for part in ("Hood", "Front bumper", "Rear bumper", "Left door", "Right door", "Windows"):
            self.assertTrue(kit[part], part)


class AppTest(unittest.TestCase):
    """The whole game, from the loading screen to the results."""

    @classmethod
    def setUpClass(cls):
        pygame.display.quit()
        cls.app = Application(ScoreBook())
        while isinstance(cls.app.scenes.current, LoadingScene):
            cls.app.tick(1 / 60)

    def press(self, key):
        self.app.act(pygame.event.Event(pygame.KEYDOWN, key=key, unicode="", mod=0))

    def wait(self, seconds):
        for _ in range(int(seconds * 30)):
            self.app.tick(1 / 30)

    def setUp(self):
        self.app.scenes.reset(TitleScene(self.app))
        self.wait(0.3)

    def start(self):
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.scenes.current, GarageScene)
        self.press(pygame.K_RETURN)

    def test_every_car_can_be_chosen_driven_and_wrecked(self):
        self.app.scores.car = STELLA.name
        for number, model in enumerate(MODELS):
            self.app.scenes.reset(TitleScene(self.app))
            self.press(pygame.K_RETURN)
            self.assertIs(self.app.scenes.current.model, MODELS[max(0, number - 1)])    # the last one
            if number:
                self.press(pygame.K_RIGHT)
            self.wait(0.1)
            self.press(pygame.K_RETURN)
            scene = self.app.scenes.current
            run = scene.run
            self.assertIs(run.car.model, model)
            run.phase, run.car.speed = Phase.DRIVING, 600
            run.driver = Fixed(throttle=1, skill=True)
            self.wait(0.4)
            self.assertEqual(bool(model.skill), bool(run.car.skill and run.car.skill.is_active))
            run._crash(Vector3(400, 0, 120))
            self.wait(1.5)
            self.assertTrue(scene._world.crash_site.wreck.lost)
        self.press(pygame.K_ESCAPE)
        self.press(pygame.K_r)
        self.assertIs(self.app.scenes.current.run.car.model, MODELS[-1])    # the same car again
        self.app.scores.car = STELLA.name

    def test_quarrel_is_shown_while_driving(self):
        self.start()
        scene = self.app.scenes.current
        run, road = scene.run, road_to(1, 0, self.app.journey)
        run.phase, run.driver, run.car.spot = Phase.DRIVING, Autopilot(0.9), Spot(road, road.length * 0.5)
        self.wait(0.5)
        self.assertFalse(scene._hud._strip.is_over)
        there = run.challenges.finish - road.begins_at
        run.traffic.cars[:] = [run.challenges.rival]
        run.car.spot, run.challenges.rival.spot = Spot(road, there - 5), Spot(road, there - 900)
        run.car.speed = 600
        dare = scene._hud._strip
        self.wait(0.5)
        self.assertIsNot(scene._hud._strip, dare)
        run.time_left = 60
        self.wait(Strip.LASTS + 0.2)
        self.assertIsNone(scene._hud._strip)

    def test_radio_can_be_tuned_everywhere(self):
        radio = self.app.radio
        self.press(pygame.K_t)
        name = radio.station.name
        self.assertEqual(self.app.scores.station, name)
        self.start()
        self.press(pygame.K_PAGEUP), self.press(pygame.K_PAGEDOWN)
        self.assertEqual(radio.station.name, name)
        self.wait(0.2)
        self.assertGreater(radio.shown_for, 0)
        self.press(pygame.K_F9)
        self.assertFalse(radio.is_on)
        self.wait(0.2)
        self.press(pygame.K_t)
        self.assertEqual((radio.is_on, radio.station.name), (True, name))

    def test_every_station_can_be_heard(self):
        audio, radio = self.app.audio, self.app.radio
        for station in STATIONS:
            self.press(pygame.K_t)
            until = time.perf_counter() + 40
            while audio._playing != radio.song.key and time.perf_counter() < until:
                self.app.tick(1 / 60)
                time.sleep(0.005)
            self.assertEqual(audio._playing, radio.song.key)
            self.wait(0.5)
            self.assertGreater(audio._music_channels[0].get_volume(), 0.1)
        before = radio.song
        audio._since -= 200    # long enough for one song
        self.wait(0.1)
        self.assertIsNot(radio.song, before)
        self.assertEqual(len(radio.station.songs), 2)

    def test_garage_goes_round_and_back(self):
        self.app.scores.car = STELLA.name
        self.press(pygame.K_RETURN)
        self.press(pygame.K_LEFT)
        self.assertIs(self.app.scenes.current.model, MODELS[-1])
        self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.scenes.current, TitleScene)
        self.assertEqual(self.app.scores.car, STELLA.name)

    def test_drive_pause_and_leave(self):
        self.start()
        self.assertIsInstance(self.app.scenes.current, DriveScene)
        self.wait(1)
        run = self.app.scenes.current.run
        self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.scenes.current, PauseScene)
        before = run.clock
        self.wait(0.5)
        self.assertEqual(run.clock, before)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.scenes.current, DriveScene)
        self.press(pygame.K_ESCAPE)
        self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.scenes.current, TitleScene)

    def test_crash_is_shown_and_cleared(self):
        self.start()
        scene = self.app.scenes.current
        scene.run.phase = Phase.DRIVING
        scene.run.car.speed = 650
        scene.run._crash(Vector3(400, 0, 120))
        site = scene._world.crash_site
        self.wait(1.5)
        self.assertTrue(site.wreck.lost)
        self.assertGreater(site.wreck.body.turned, 2)
        spot = site.wreck.body.place
        self.assertLess(abs(spot.y - site.wreck.ground.height(spot.x, spot.z)), 90)
        self.wait(9)
        self.assertIsNone(site.wreck)

    def test_finish_shows_results_and_keeps_the_score(self):
        self.start()
        run = self.app.scenes.current.run
        road = road_to(5, ENDINGS.index("Northern Lights"), self.app.journey)
        run.phase, run.car.spot, run.car.speed = Phase.DRIVING, Spot(road, road.goal - 200), 600
        run.traffic.cars.clear()
        run.traffic._filled_to = math.inf    # nobody in the way
        run.route.append("Northern Lights")
        self.wait(6)
        self.assertLess(run.car.speed, 5)    # stands where the sight can be seen
        self.assertLess(run.car.spot.distance, road.goal + 1100)
        self.wait(1.5)
        for scene in (FinaleScene, AlbumScene, NameScene):
            self.assertIsInstance(self.app.scenes.current, scene)
            self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.scenes.current, ResultsScene)
        self.assertGreater(self.app.scores.best("Northern Lights"), 1000)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.scenes.current, DriveScene)

    def test_album_comes_before_the_results(self):
        self.start()
        run = self.app.scenes.current.run
        road = road_to(5, 0, self.app.journey)
        run.phase, run.car.spot, run.car.speed = Phase.DRIVING, Spot(road, road.goal - 200), 600
        run.traffic.cars.clear()
        run.traffic._filled_to = math.inf    # nobody in the way
        run.passenger.photos += [Photo(JOURNEY.first.stage, True), Photo(road.stage, False)]
        self.wait(7.5)
        self.assertIsInstance(self.app.scenes.current, FinaleScene)
        self.wait(FinaleScene.LENGTH)
        album = self.app.scenes.current
        self.assertIsInstance(album, AlbumScene)
        self.assertEqual(len(run.passenger.photos), 3)    # the one from the ending comes by itself
        for _ in range(2):
            self.press(pygame.K_RETURN)
            self.assertFalse(album.is_complete)
        self.press(pygame.K_RETURN)
        self.assertTrue(album.is_complete)
        self.wait(album.ALL + 0.5)    # goes on by itself
        if isinstance(self.app.scenes.current, NameScene):
            self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.scenes.current, ResultsScene)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.scenes.current, DriveScene)

    def test_title_shows_the_best_when_nobody_plays(self):
        title = self.app.scenes.current
        self.assertIsNone(title.page)
        title._idle_for = title.IDLE + 0.1
        shown = []
        for _ in range(4):
            shown.append(title.page)
            self.wait(title.PAGE)
        self.assertEqual(shown, [*MODES, None])
        title._idle_for = title.IDLE + 1
        self.press(pygame.K_RETURN)    # only back to the menu
        self.assertIs(self.app.scenes.current, title)
        self.assertIsNone(title.page)

    def test_game_over_name_and_table_in_every_mode(self):
        for number, mode in enumerate(MODES):
            self.app.scenes.reset(TitleScene(self.app))
            TitleScene._chosen = 0
            for _ in range(number):
                self.press(pygame.K_RIGHT)
            self.start()
            run = self.app.scenes.current.run
            self.assertIsInstance(run.mode, mode)
            self.wait(0.3)
            if mode is TimeAttack:
                continue    # it cannot be lost
            run.phase, run.score, run.time_left = Phase.DRIVING, 1e6 + number, 0.01
            if mode is Survival:
                run.mode.lives = 1
                run._crash(Vector3(300, 60, 90))
            self.wait(4.6)
            self.assertIsInstance(self.app.scenes.current, GameOverScene)
            self.press(pygame.K_RETURN)
            self.assertIsInstance(self.app.scenes.current, NameScene)
            for key, letter in ((pygame.K_m, "m"), (pygame.K_a, "a"), (pygame.K_x, "x")):
                self.app.act(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=letter, mod=0))
            self.press(pygame.K_UP)
            self.wait(0.1)
            self.press(pygame.K_RETURN)
            self.assertIsInstance(self.app.scenes.current, ResultsScene)
            self.wait(1.2)
            self.assertEqual(self.app.scores.table(mode.name)[0].name, "MAY")
            self.press(pygame.K_RETURN)
            self.assertIsInstance(self.app.scenes.current.run.mode, mode)    # the same again
        TitleScene._chosen = 0

    def test_game_over_pictures_move(self):
        for paint in (out_of_time, towed_away):
            pictures = []
            for time in (0.5, 1.9):
                canvas = Canvas(time)
                paint(canvas)
                pictures.append(pygame.image.tobytes(canvas.finish(), "RGB"))
            self.assertNotEqual(*pictures)

    def test_every_act_can_be_drawn(self):
        for name in STORIES:
            road = self.app.journey.first
            for row in range(3):
                scene = DriveScene(self.app)
                self.app.scenes.reset(scene)
                run = scene.run
                run.driver, run.phase, run.stories.chosen, run.route = Autopilot(0.8), Phase.DRIVING, (name, name), ["x"] * (row + 1)
                run.car.spot = Spot(road, 1000)
                self.app.tick(1 / 60)
                run.car.spot, run.car.speed = Spot(road, run.stories.act.at - 60), 560
                run.traffic.cars.clear()
                run.traffic._filled_to = math.inf    # nobody in the way
                self.wait(1.2)
                self.assertTrue(run.stories.actors or any(not car.wanders for car in run.traffic.cars), (name, row))
                road = road.branches[0]

    def test_next_stages_are_ready_in_time(self):
        """They get built while the car is still far from the fork, in small steps."""
        self.start()
        for thread in threading.enumerate():
            if thread.name == "radio":
                thread.join()    # composing would disturb the measurement
        run, scenery = self.app.scenes.current.run, self.app.scenery
        road = road_to(1, 0, self.app.journey)
        run.car.spot = Spot(road, 1000)
        self.app.tick(1 / 60)
        frames = 0
        while not all(branch in scenery._sites and scenery._sites[branch].is_ready for branch in road.branches):
            scenery.follow(run.car.spot)
            frames += 1
        self.assertGreater(frames, 100)
        self.assertLess(frames * scenery.BUDGET * 60, 200)
        run.car.spot = Spot(road.branches[0], scenery.PARTING + 100)
        scenery.follow(run.car.spot)
        self.assertNotIn(road.branches[1], scenery._sites)    # out of sight
        self.assertIn(self.app.journey.first, scenery._sites)    # kept for the next run

    def test_every_stage_can_be_drawn(self):
        self.start()
        run = self.app.scenes.current.run
        for row in range(1, len(MAP)):
            for column in range(len(MAP[row])):
                road = road_to(row, column, self.app.journey)
                for distance in (100, road.length / 2, road.length - 900):
                    run.car.spot = Spot(road, distance)
                    self.app.tick(1 / 60)
                    picture = self.app.stage.snapshot()
                    self.assertGreater(len({tuple(picture.get_at((x, y))) for x in range(0, 1280, 40) for y in range(0, 720, 40)}), 20)


if __name__ == "__main__":
    unittest.main()
