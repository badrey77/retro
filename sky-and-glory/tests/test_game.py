import json
import math
import os
import tempfile
import unittest
from pathlib import Path
from random import Random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from pygame import Vector3

from sky.app import Application
from sky.announcer import Announcer, opening, reward_line, spoken_name
from sky.flight import HANDICAPS, AmmoEvent, Aircraft, Battle, Controls, PlayerPilot, Result, State, lead, steer_towards
from sky.flight.school import SCHOOLS, School, TrainingBattle, lessons_of
from sky.history import CAMPAIGNS, FIRST_PLANES, MISSIONS, PLANES, Side
from sky.log import PilotLog
from sky.scenes import CampaignScene, FlyScene, GraduationScene, LessonScene, SchoolScene, LoadingScene, MapScene, PauseScene, ResultScene, TitleScene
from sky.view.chart import ground_of
from sky.scenes.school import controls
from sky.view.cockpit import Cockpit
from sky.view.map import LargeMap, MiniMap, Sheet, course, wind
from sky.view.planes import plane_parts

STEP = 1 / 60
BY_KEY = {mission.key: mission for mission in MISSIONS}


def craft(key: str, height: float = 3000, speed: float | None = None) -> Aircraft:
    plane = Aircraft(PLANES[key], "test", Vector3(0, height, 0), Vector3(1, 0, 0), Random(1))
    plane.speed = speed or plane.speed
    return plane


class FlightTest(unittest.TestCase):
    def top_speed(self, key):
        plane = craft(key, PLANES[key].best_height)
        for _ in range(60 * 240):
            plane.step(STEP, Controls())
        return plane.speed

    def test_level_speed_matches_the_data(self):
        for key in ("spitfire", "hurricane", "bf109"):
            self.assertAlmostEqual(self.top_speed(key), PLANES[key].top_speed, delta=PLANES[key].top_speed * 0.04)

    def turn_time(self, key):
        """Seconds for a full circle, keeping the speed as well as possible."""
        plane, angle, best = craft(key, 3000, 105), 0.0, 99
        plane.tilt(0, math.radians(75), 0)
        time = 0.0
        while angle < math.tau * 2:
            before = Vector3(plane.forward)
            plane.step(STEP, Controls(pitch=0.55 if plane.speed > 80 else 0.25))
            angle += before.angle_to(plane.forward) * math.pi / 180
            time += STEP
        return time / 2

    def test_british_fighters_turn_tighter(self):
        self.assertLess(self.turn_time("spitfire"), self.turn_time("bf109"))
        self.assertLess(self.turn_time("hurricane"), self.turn_time("bf109"))

    def test_diving_gains_and_climbing_costs_speed(self):
        plane = craft("bf109")
        speeds = []
        for way in (Vector3(1, -1, 0), Vector3(1, 1, 0)):
            start = plane.speed
            for _ in range(60 * 7):
                controls = Controls()
                steer_towards(plane, way.normalize(), controls)
                plane.step(STEP, controls)
            speeds.append(plane.speed - start)
        self.assertGreater(speeds[0], 15)
        self.assertLess(speeds[1], -15)

    def test_only_the_merlin_starves(self):
        for key, starves in (("spitfire", True), ("hurricane", True), ("bf109", False)):
            plane = craft(key)
            for _ in range(20):
                plane.step(STEP, Controls(pitch=-1))
            self.assertEqual(plane.starved > 0, starves, key)

    def test_following_a_point_keeps_the_merlin_running(self):
        plane = craft("spitfire")
        for i in range(60 * 12):
            controls = Controls()
            steer_towards(plane, Vector3(1, -0.5 if i < 360 else -0.05, 0.2).normalize(), controls)
            plane.step(STEP, controls)
            self.assertEqual(plane.starved, 0)

    def test_nose_comes_to_every_direction(self):
        rng = Random(3)
        for key in ("spitfire", "bf109", "bf110"):
            for _ in range(12):
                plane = craft(key, 6000)
                way = Vector3(rng.uniform(-1, 1), rng.uniform(-0.6, 0.25), rng.uniform(-1, 1)).normalize()
                for _ in range(60 * 14):
                    controls = Controls()
                    left = steer_towards(plane, way, controls)
                    plane.step(STEP, controls)
                self.assertLess(left, 0.05, (key, way))
                self.assertLess(abs(plane.right.y), 0.2)    # wings level

    def test_slow_aircraft_drops_its_nose(self):
        plane = craft("hurricane", 3000, 28)
        plane.throttle = 0.0
        for _ in range(60):
            plane.step(STEP, Controls(throttle=0))
        self.assertLess(plane.forward.y, -0.05)

    def test_axes_stay_square(self):
        plane, rng = craft("spitfire", 8000), Random(2)
        for _ in range(4000):
            plane.step(STEP, Controls(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        self.assertAlmostEqual(plane.forward.dot(plane.up), 0, places=6)
        self.assertAlmostEqual(plane.right.length(), 1, places=6)


class MapTest(unittest.TestCase):
    def setUp(self):
        pygame.font.init()

    def test_directions(self):
        ways = {"N": (1, 0), "E": (0, 1), "S": (-1, 0), "W": (0, -1), "NE": (1, 1), "SW": (-1, -1)}
        for name, (north, east) in ways.items():
            self.assertEqual(wind(course(Vector3(north, 0, east))), name)

    def test_north_is_at_the_top(self):
        chart = Battle(BY_KEY["raf-1"], seed=1).chart
        sheet = Sheet(chart, 0, 0, 90_000, 450)
        london, dover, calais = (sheet.at(*chart.at(*p)) for p in ((51.51, -0.11), (51.13, 1.305), (50.95, 1.855)))
        self.assertLess(london[0], dover[0])
        self.assertLess(dover[1], calais[1])
        self.assertLess(dover[0], calais[0])

    def test_map_agrees_with_the_ground(self):
        for mission in (BY_KEY["raf-1"], BY_KEY["raf-2"], BY_KEY["raf-3"], BY_KEY["lw-7"]):
            ground = ground_of(*mission.target)
            sheet = Sheet(ground.chart, 0, 0, 80_000, 400)
            rng, same, count = Random(4), 0, 1500
            for _ in range(count):
                north, east = rng.uniform(-39e3, 39e3), rng.uniform(-39e3, 39e3)
                r, _, b, _ = sheet.image.get_at([int(v) for v in sheet.at(north, east)])
                same += (r > b) == ground.is_land(north, east)
            self.assertGreater(same / count, 0.95, mission.key)

    def test_way_to_the_target(self):
        battle = Battle(BY_KEY["raf-6"], seed=1)
        player = battle.player
        player.place, player.forward = Vector3(-10_000, 1500, 0), Vector3(0, 0, 1)      # south of it, flying east
        large = LargeMap(battle, 7000)
        distance, way = large.to_goal
        self.assertAlmostEqual(distance, 10_000, delta=1)
        self.assertAlmostEqual((way + 1) % 360, 1, delta=0.1)
        self.assertAlmostEqual(large.turn, -90, delta=0.1)
        you, goal = (large.sheet.at(p.x, p.z) for p in (player.place, battle.target))
        self.assertGreater(you[1], goal[1])
        north, east = battle.chart.at(51.130, 1.305)
        player.place = Vector3(north, 1500, east)
        self.assertEqual(large.whereabouts, "over Dover")

    def test_small_map_keeps_the_target_at_its_edge(self):
        battle = Battle(BY_KEY["raf-6"], seed=1)
        small, player = MiniMap(battle), battle.player
        player.place = Vector3(0, 1500, -20_000)
        dx, dy, is_inside = small._spot(battle.target)
        self.assertFalse(is_inside)
        self.assertAlmostEqual(dx, small.RADIUS - 9, places=3)     # east is on the right
        self.assertAlmostEqual(dy, 0, places=3)
        self.assertEqual(small._spot(player.place + Vector3(800, 0, 0)), (0, -10, True))    # north is up


class SchoolTest(unittest.TestCase):
    KEYS = [lesson.key for lesson in lessons_of(Side.RAF)]

    def school(self, key, side=Side.RAF):
        school = School(TrainingBattle(SCHOOLS[side], seed=2), self.KEYS.index(key))
        return school, school.battle, school.player

    def fly(self, school, seconds, does=lambda: None):
        for _ in range(int(seconds * 60)):
            if school.is_between:
                return True
            does()
            school.battle.update(STEP)
            school.update(STEP)
        return school.is_between

    def test_turning_the_right_way(self):
        school, _, player = self.school("turn")
        player.pilot.turn = -1
        self.fly(school, 8)
        self.assertEqual((school.step_index, school.progress), (0, 0))     # to the left does not count
        def turn():
            player.pilot.turn = 0 if school._rest else 1 if school.step_index == 0 else -1
        self.assertTrue(self.fly(school, 40, turn))
        self.assertEqual(school.done, ["turn"])

    def test_nothing_is_learnt_by_waiting(self):
        for side in Side:
            for key in self.KEYS:
                school, _, _ = self.school(key, side)
                self.assertFalse(self.fly(school, 15), (side, key))

    def test_getting_away(self):
        for side, climb in ((Side.RAF, 0), (Side.LUFTWAFFE, 0.4)):
            school, _, player = self.school("shake", side)
            player.pilot.turn, player.pilot.climb = 1, climb
            self.assertTrue(self.fly(school, 40), side)

    def test_nobody_dies_at_school(self):
        school, battle, player = self.school("shake")
        self.fly(school, 60)
        self.assertEqual((battle.falls, player.is_flying, battle.has_been_down), (0, True, False))
        self.assertGreater(player.condition, 0.65)
        school, battle, player = self.school("rings")
        player.place.y, player.forward = 60, Vector3(0.6, -0.8, 0)
        self.fly(school, 6)
        self.assertEqual(battle.falls, 1)
        self.assertTrue(player.is_flying)
        self.assertGreater(player.place.y, 1000)
        self.assertGreater((battle.rings[0].place - player.place).dot(battle.ahead), 0)    # the rings are ahead again
        self.assertIsNone(battle.result)

    def test_a_missed_ring_comes_back(self):
        school, battle, player = self.school("rings")
        player.place += battle.ahead.cross(Vector3(0, 1, 0)) * 300
        self.fly(school, 11)
        self.assertEqual((len(battle.rings), school.progress), (5, 0))
        self.fly(school, 12)
        self.assertEqual((len(battle.rings), school.cheers), (4, 1))

    def test_ammunition_never_ends(self):
        school, battle, player = self.school("throttle")
        player.pilot.controls.fire = True
        self.fly(school, 40)
        self.assertGreater(player.rounds[0], 0)
        self.assertGreater(battle.shots * battle.BUNDLE, player.plane.guns[0].rounds * player.plane.guns[0].count)

    def test_texts_name_the_controls(self):
        class Pads:
            in_use, names = False, dict(LB="LB", RB="RB", RT="RT", LT="LT", X="X", Y="Y", B="B", BACK="View")
        class App:
            pads, log = Pads(), PilotLog()
        for Pads.in_use in (False, True):
            for App.log.is_inverted in (False, True):
                words = controls(App)
                for side in Side:
                    for lesson in lessons_of(side):
                        for step in lesson.steps:
                            for text in (step.text, step.hint, step.full):
                                self.assertNotIn("{", text.format(**words))
                self.assertEqual("own" in words["climb"], App.log.is_inverted)


class BattleTest(unittest.TestCase):
    def test_everybody_flies_the_right_aircraft(self):
        for mission in MISSIONS:
            battle = Battle(mission, seed=1)
            self.assertEqual((battle.player.side, battle.player.plane.key, battle.player.unit), (mission.side, mission.plane, mission.unit))
            self.assertEqual(battle.player.load_left, mission.load[1])
            self.assertEqual(Battle(mission, PLANES[mission.reward], 1).player.plane.key, mission.reward)

    def test_good_aim_brings_down_a_bomber(self):
        battle = Battle(BY_KEY['raf-1'], seed=1)
        target, player = battle.protected[0], battle.player
        player.pilot.is_easy = False
        battle.aircraft = [target, player]
        for _ in range(60 * 14):
            if target.is_down:
                break
            player.place, player.speed = target.place - target.forward * 220, target.speed
            player.forward = (lead(player, target, 745) - player.place).normalize()
            player.right = player.forward.cross(Vector3(0, 1, 0)).normalize()
            player.up = player.right.cross(player.forward)
            player.health = 50
            player.pilot.controls.fire = True
            battle.update(STEP)
        self.assertTrue(target.is_down)
        self.assertEqual(battle.kills, ["do17"])
        self.assertLess(player.rounds[0], 300)

    def test_guns_run_dry(self):
        battle = Battle(BY_KEY['lw-1'], seed=1)
        player = battle.player
        battle.aircraft = [player] + battle.protected
        player.pilot.controls.fire = True
        for _ in range(60 * 9):
            battle.update(STEP)
        self.assertEqual(player.rounds[1], 0)       # 60 rounds for each cannon last about seven seconds
        self.assertGreater(player.rounds[0], 700)

    def test_raid_without_defence_gets_through(self):
        for key, result in (("raf-1", Result.LOST), ("raf-2", Result.LOST), ("lw-1", Result.WON), ("raf-5", Result.WON), ("lw-6", Result.LOST)):
            battle = Battle(BY_KEY[key], seed=1)
            raiders = battle.protected[0].side
            battle._late.clear()
            battle.aircraft = [a for a in battle.aircraft if a.side is raiders or a.is_player]
            battle.player.health = 1e6
            battle.sites = [s for s in battle.sites if s.side is raiders]
            while not battle.is_over and battle.time < 400:
                battle.player.place = Vector3(-30000, 5000, 0)
                battle.update(1 / 30)
            self.assertIs(battle.result, result, key)

    def test_won_when_the_bombers_are_gone(self):
        battle = Battle(BY_KEY["raf-2"], seed=1)
        for bomber in battle.protected:
            bomber.hurt(999, battle.player)
        battle.update(STEP)
        self.assertIs(battle.result, Result.WON)

    def test_escort_fails_when_too_few_are_left(self):
        battle = Battle(BY_KEY["lw-1"], seed=1)
        for bomber in battle.protected[:4]:
            battle._lose(bomber, None)
            bomber.health = 0
        battle.update(STEP)
        battle.update(STEP)
        self.assertIs(battle.main.state, State.FAILED)

    def test_reaching_the_coast_is_an_escape(self):
        battle = Battle(BY_KEY["lw-4"], seed=1)
        battle.player.place = Vector3(0, 900, 0) + battle.raid_way * 5
        battle.update(STEP)
        self.assertIs(battle.result, Result.WON)
        self.assertIs(battle.objectives[1].state, State.DONE)    # with fuel left

    def test_engine_stops_without_fuel(self):
        battle = Battle(BY_KEY["lw-4"], seed=1)
        battle.fuel = 0.05
        for _ in range(180):
            battle.update(STEP)
        self.assertEqual((battle.fuel, battle.player.throttle), (0, 0))

    def test_bombs_and_rockets_land_where_the_marker_is(self):
        for key in ("lw-2", "lw-7", "raf-6"):
            battle = Battle(BY_KEY[key], seed=1)
            site = next(s for s in battle.sites if s.side is not battle.side and s.kind_name in ("hut", "landing", "dish"))
            site.velocity = Vector3()
            battle.sites, battle.aircraft, player = [site], [battle.player], battle.player
            player.place, player.speed = Vector3(-900, 700, site.place.z), 130
            player.forward = Vector3(1, -0.55, 0).normalize()
            player.right, player.up = Vector3(0, 0, 1), Vector3(0, 0, 1).cross(player.forward)
            marker = battle.impact(player)
            site.place = Vector3(marker)
            left = player.load_left
            battle.launch(player)
            self.assertEqual(player.load_left, left - 1)
            health = site.health
            for _ in range(60 * 8):
                battle._move_bombs(STEP)
            self.assertLess(site.health, health - 20, key)

    def test_a_flying_bomb_is_dangerous_up_close(self):
        battle = Battle(BY_KEY["raf-7"], seed=1)
        bomb, player = battle.protected[0], battle.player
        player.place = bomb.place - bomb.forward * 40
        before = player.health
        battle._lose(bomb, player)
        self.assertLess(player.health, before)
        self.assertEqual(battle.kills, ["v1"])

    def shoot_until(self, battle, seconds):
        battle.aircraft = [battle.player] + battle.protected
        battle._late.clear()
        for craft in battle.protected:
            craft.plane = PLANES["do17"]
            craft.gunner_wait = 1e9
        battle.player.place = Vector3(0, 9000, 0)
        heard = []
        battle.events.subscribe(AmmoEvent, lambda event: heard.append(event.what))
        battle.player.pilot.controls.fire = True
        for _ in range(int(seconds * 60)):
            battle.update(STEP)
        return heard

    def test_handicaps_change_the_ammunition(self):
        ace, veteran, pilot, cadet = (Battle(BY_KEY["raf-1"], seed=1, handicap=h) for h in HANDICAPS)
        self.assertEqual([b.player.rounds[0] for b in (ace, veteran, pilot, cadet)], [300, 300, 900, 300])
        self.assertEqual([b.can_go_home for b in (ace, veteran, pilot, cadet)], [False, True, True, True])
        self.assertEqual(self.shoot_until(ace, 18), ["low", "out"])
        self.assertEqual(ace.player.rounds[0], 0)
        self.assertEqual(self.shoot_until(pilot, 18), [])
        self.assertEqual(self.shoot_until(cadet, 18), [])
        self.assertEqual(cadet.player.rounds[0], 300)
        self.assertEqual(Battle(BY_KEY["raf-6"], seed=1, handicap=HANDICAPS[2]).player.load_left, 24)

    def test_flying_home_to_rearm(self):
        battle = Battle(BY_KEY["raf-1"], seed=1, handicap=HANDICAPS[1])
        player = battle.player
        player.rounds, player.health = [0.0], 5.0
        self.assertTrue(battle.go_home())
        while player.is_away:
            self.assertFalse(player.is_flying)
            battle.update(1 / 30)
        self.assertAlmostEqual(battle.time, battle.TURNAROUND, delta=0.1)
        self.assertEqual((battle.lives, player.rounds, player.condition), (3, [300], 1.0))
        self.assertIs(battle.player, player)
        self.assertGreater(player.forward.dot((battle.raid_place - player.place).normalize()), 0.9)    # towards the fight
        self.assertFalse(battle.has_been_down)
        self.assertFalse(Battle(BY_KEY["raf-1"], seed=1).go_home())
        self.assertFalse(Battle(BY_KEY["raf-4"], seed=1, handicap=HANDICAPS[1]).go_home())

    def test_optional_objectives_get_extra_time(self):
        battle = Battle(BY_KEY["raf-3"], seed=1)
        battle.team_kills = ["bf109"] * 7
        battle.update(STEP)
        self.assertIs(battle.result, Result.WON)
        self.assertTrue(battle.has_extra_time)
        battle.leave()
        battle.update(STEP)
        self.assertTrue(battle.is_finished)
        self.assertNotIn(State.OPEN, [o.state for o in battle.objectives])

    def test_player_goes_on_with_the_next_aircraft(self):
        battle = Battle(BY_KEY['raf-1'], seed=1)
        first = battle.player
        first.hurt(999, None)
        for _ in range(60 * 6):
            battle.update(STEP)
        self.assertIsNot(battle.player, first)
        self.assertTrue(battle.player.is_flying)
        self.assertIsInstance(battle.player.pilot, PlayerPilot)
        self.assertEqual(battle.lives, 2)

    def battles_end(self, missions):
        for index, mission in enumerate(missions):
            for is_demo in (False, True):
                battle = Battle(mission, seed=index, is_demo=is_demo)
                while not battle.is_finished and battle.time < 620:
                    battle.update(1 / 20)
                self.assertTrue(battle.is_finished, mission.key)
                if not is_demo:
                    self.assertNotIn(State.OPEN, [o.state for o in battle.objectives], mission.key)

    def test_british_battles_end(self):
        self.battles_end(CAMPAIGNS[Side.RAF])

    def test_german_battles_end(self):
        self.battles_end(CAMPAIGNS[Side.LUFTWAFFE])


class HistoryTest(unittest.TestCase):
    def test_places_are_on_land_or_water(self):
        for key, land, water in (("raf-1", ((51.15, 1.25), (51.0, 0.9), (50.9, 1.8)), ((51.0, 1.3), (51.1, 1.6))),
                                   ("raf-2", ((50.8165, -0.923), (50.85, -0.75), (50.68, -1.3)), ((50.70, -0.95), (50.77, -1.2))),
                                   ("raf-3", ((51.52, -0.1), (51.45, 0.05), (51.503, -0.018)), ((51.4535, 0.35), (51.506, 0.02)))):
            ground = ground_of(*BY_KEY[key].target)
            for spots, expected in ((land, True), (water, False)):
                for spot in spots:
                    self.assertEqual(ground.is_land(*ground.chart.at(*spot)), expected, spot)

    def test_targets_stand_on_land_and_ships_swim(self):
        for mission in MISSIONS:
            ground = ground_of(*mission.target)
            for site in Battle(mission, seed=1).sites:
                self.assertEqual(ground.is_land(site.place.x, site.place.z), not site.kind.is_ship, (mission.key, site.name, site.place))

    def test_issued_aircraft_were_in_service(self):
        for mission in MISSIONS:
            for key in [mission.plane] + [wave.plane for wave in mission.waves]:
                self.assertLessEqual(PLANES[key].since, mission.year, (mission.key, key))

    def test_campaigns_are_varied(self):
        for side, missions in CAMPAIGNS.items():
            self.assertEqual([m.number for m in missions], list(range(1, 8)))
            self.assertGreaterEqual(len({m.kind for m in missions}), 7)
            rewards = [m.reward for m in missions]
            self.assertEqual(len(set(rewards + [FIRST_PLANES[side]])), 8)
            self.assertTrue(all(PLANES[key].side is side for key in rewards))

    def test_models_have_the_right_size(self):
        for key, plane in PLANES.items():
            points = []
            for shape in plane_parts(key).values():
                points += [shape.data[i:i + 3] for i in range(0, len(shape.data), shape.FLOATS)]
            span = max(p[2] for p in points) - min(p[2] for p in points)
            length = max(p[0] for p in points) - min(p[0] for p in points)
            self.assertAlmostEqual(span, plane.span, delta=0.4, msg=key)
            self.assertAlmostEqual(length, plane.length, delta=plane.length * 0.06, msg=key)


class LogTest(unittest.TestCase):
    def test_log_is_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "log.json"
            log = PilotLog(path)
            first, second = CAMPAIGNS[Side.RAF][:2]
            self.assertFalse(log.is_open(second))
            self.assertFalse(log.note(first, 0, ["bf109"]))
            self.assertTrue(log.note(first, 2, ["do17", "do17"]))
            self.assertFalse(log.note(first, 1, []))
            again = PilotLog(path)
            self.assertEqual((again.total, again.sorties, again.stars), (3, 3, {"raf-1": 2}))
            self.assertTrue(again.is_open(second))
            self.assertEqual(again.planes(Side.RAF), ["hurricane", "spitfire"])
            self.assertEqual(again.planes(Side.LUFTWAFFE), ["bf109"])

    def test_log_remembers_the_handicap(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "log.json"
            log = PilotLog(path)
            log.handicap = 3
            log.note_lesson(Side.LUFTWAFFE, "turn")
            log.note(MISSIONS[0], 1, [], 3)
            log.note(MISSIONS[0], 1, [], 1)
            log.note(MISSIONS[0], 1, [], 2)
            again = PilotLog(path)
            self.assertEqual((again.handicap, again.best), (3, {"raf-1": 1}))
            self.assertEqual((again.lessons_of(Side.LUFTWAFFE), again.lessons_of(Side.RAF)), ({"turn"}, set()))

    def test_log_from_before_the_campaigns(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "log.json"
            path.write_text(json.dumps(dict(kills={"do17": 4}, sorties=6, won=["bread RAF", "london RAF"], is_easy=False, is_inverted=True)))
            log = PilotLog(path)
            self.assertEqual((log.total, log.sorties, log.stars, log.is_easy, log.is_inverted), (4, 6, {"raf-1": 1, "raf-3": 1}, False, True))

    def test_broken_log_is_put_aside(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "log.json"
            for text in ("{", "[]", json.dumps({"kills": 3})):
                path.write_text(text)
                self.assertEqual(PilotLog(path).total, 0)
                self.assertEqual((Path(folder) / "log-old.json").read_text(), text)


class ScreenTest(unittest.TestCase):
    def setUp(self):
        self.app = Application(PilotLog())
        while isinstance(self.app.scenes.current, LoadingScene):
            self.app.tick(STEP)

    def press(self, *keys):
        for key in keys:
            self.app.act(pygame.event.Event(pygame.KEYDOWN, key=key, unicode="", mod=0))
            self.app.tick(STEP)

    def test_way_through_the_screens(self):
        self.assertIsInstance(self.app.scenes.current, TitleScene)
        self.press(pygame.K_RIGHT, pygame.K_RETURN)
        campaign = self.app.scenes.current
        self.assertIsInstance(campaign, CampaignScene)
        self.assertIs(campaign.side, Side.LUFTWAFFE)
        self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.scenes.current, TitleScene)
        self.press(pygame.K_LEFT, pygame.K_RETURN, pygame.K_DOWN, pygame.K_RETURN)
        self.assertIsInstance(self.app.scenes.current, CampaignScene)    # the second mission is still locked
        self.press(pygame.K_UP, pygame.K_RETURN)
        flight = self.app.scenes.current
        self.assertIsInstance(flight, FlyScene)
        self.assertEqual(flight.mission.key, "raf-1")
        self.press(pygame.K_v, pygame.K_t, pygame.K_f, pygame.K_i, pygame.K_o, pygame.K_ESCAPE)
        self.assertFalse(self.app.log.shows_goals)
        self.assertIsInstance(self.app.scenes.current, PauseScene)
        time = flight.battle.time
        self.press(pygame.K_m)
        self.assertEqual(flight.battle.time, time)
        self.press(pygame.K_RETURN)
        self.assertIs(self.app.scenes.current, flight)
        for bomber in flight.battle.protected:
            bomber.hurt(999, None)
        for _ in range(60):
            self.app.tick(STEP)
        self.press(pygame.K_RETURN)    # home, without waiting for the optional objectives
        result = self.app.scenes.current
        self.assertIsInstance(result, ResultScene)
        self.assertTrue(result.is_new)
        self.assertEqual(self.app.log.planes(Side.RAF), ["hurricane", "spitfire"])
        self.app.tick(1.0)
        self.press(pygame.K_RETURN)
        self.assertEqual(self.app.scenes.current.mission.key, "raf-2")
        self.press(pygame.K_RIGHT)
        self.assertEqual(self.app.scenes.current.planes[self.app.scenes.current.plane], "spitfire")
        self.press(pygame.K_RETURN)
        self.assertEqual(self.app.scenes.current.battle.player.plane.key, "spitfire")

    def test_way_through_the_school(self):
        self.press(pygame.K_DOWN, pygame.K_RETURN)
        school = self.app.scenes.current
        self.assertIsInstance(school, SchoolScene)
        self.press(pygame.K_RIGHT, pygame.K_LEFT, pygame.K_DOWN, pygame.K_RETURN)
        flight = self.app.scenes.current
        self.assertIsInstance(flight, LessonScene)
        self.assertEqual(flight.school.lesson.key, "climb")
        self.press(pygame.K_n, pygame.K_n, pygame.K_g, pygame.K_ESCAPE, pygame.K_DOWN, pygame.K_RETURN)      # start again
        flight = self.app.scenes.current
        self.assertEqual(flight.school.lesson.key, "climb")
        while flight.school.lesson.key != "bomb":
            self.press(pygame.K_RETURN)
        battle = flight.battle
        battle.player.place.y = 100     # falls for 4.5 seconds
        battle.player.place += battle.target - battle.impact(battle.player)
        battle.player.load_left = 1
        battle.launch(battle.player)     # the last one
        for _ in range(300):
            self.app.tick(STEP)
        self.assertEqual(self.app.log.lessons, {"RAF bomb"})
        self.press(pygame.K_RETURN)
        self.press(pygame.K_RETURN)
        self.assertEqual(flight.school.lesson.key, "full")
        self.press(pygame.K_f)
        self.assertFalse(self.app.log.is_easy)
        self.press(pygame.K_RETURN)
        self.assertTrue(self.app.log.is_easy)       # left as it was
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.scenes.current, GraduationScene)
        self.app.tick(1.0)
        self.press(pygame.K_ESCAPE, pygame.K_ESCAPE)
        self.assertIsInstance(self.app.scenes.current, TitleScene)
        self.assertEqual((self.app.log.sorties, self.app.log.total), (0, 0))      # training does not count

    def test_opening_the_map(self):
        for mission in MISSIONS:
            flight = FlyScene(self.app, mission)
            self.app.scenes.reset(flight)
            self.app.tick(STEP)
            self.press(pygame.K_n)
            self.assertIsInstance(self.app.scenes.current, MapScene)
            time = flight.battle.time
            self.app.tick(STEP)
            self.assertEqual(flight.battle.time, time)       # the battle waits
            self.press(pygame.K_n)
            self.assertIs(self.app.scenes.current, flight)
        self.press(pygame.K_n, pygame.K_h, pygame.K_ESCAPE)
        self.assertFalse(self.app.log.shows_map)
        self.assertFalse(flight._hud.map.is_open)

    def test_choosing_the_handicap_and_rearming(self):
        self.press(pygame.K_RETURN, pygame.K_h)
        self.assertEqual(self.app.log.handicap, 2)
        self.press(pygame.K_RETURN)
        flight = self.app.scenes.current
        self.assertIs(flight.battle.handicap, HANDICAPS[2])
        self.press(pygame.K_v)
        self.assertEqual(flight._hud._messages, [])      # not across the banner
        self.press(pygame.K_g)
        ticks = 0
        while flight.battle.player.is_away:
            self.app.tick(STEP)
            ticks += 1
        self.assertAlmostEqual(ticks * STEP, 5, delta=0.2)
        self.assertEqual(flight._camera.view, "cockpit")

    def test_every_mission_and_every_screen_is_drawn(self):
        for mission in MISSIONS:
            for index in range(7):
                self.app.scenes.reset(CampaignScene(self.app, mission.side, index + 1))
                self.app.tick(STEP)
            flight = FlyScene(self.app, mission)
            self.app.scenes.reset(flight)
            for _ in range(30):
                self.app.tick(1 / 20)
            self.app.scenes.reset(ResultScene(self.app, flight.battle, mission.plane, 0, False))
            self.app.tick(STEP)

    def test_cockpit_of_every_aircraft(self):
        for side, missions in CAMPAIGNS.items():
            for key in [FIRST_PLANES[side]] + [m.reward for m in missions]:
                self.app.log.view = "cockpit"
                flight = FlyScene(self.app, missions[0], key)
                self.app.scenes.reset(flight)
                empty = bytes(self.app.stage.snapshot().get_view("2"))
                self.app.tick(STEP)
                self.assertTrue(flight._camera.is_in_cockpit)
                player, eye = flight.battle.player, flight._camera.eye
                self.assertLess(eye.place.distance_to(player.place), player.plane.length / 2)
                self.assertNotEqual(bytes(self.app.stage.snapshot().get_view("2")), empty)

    def test_head_turns_and_comes_back(self):
        self.app.log.view = "cockpit"
        flight = FlyScene(self.app, MISSIONS[0])
        self.app.scenes.reset(flight)
        camera, player = flight._camera, flight.battle.player
        start = Vector3(player.forward)
        def look(across, upwards, seconds=1.5):
            camera.turn_head(across, upwards)
            for _ in range(int(seconds * 60)):
                camera.update(STEP, None)
            return camera.eye.forward
        self.assertGreater(look(0, 0).dot(player.forward), 0.99)
        self.assertGreater(look(0.58, 0).dot(player.right), 0.99)
        self.assertLess(look(-1, 0).dot(player.forward), -0.85)     # over the shoulder
        self.assertGreater(look(0, 1).dot(player.up), 0.9)
        self.assertLess(look(0, -1).dot(player.up), -0.7)
        self.assertGreater(look(0, 0).dot(player.forward), 0.99)
        self.assertGreater(player.forward.dot(start), 0.9999)    # only the head has turned
        views = [camera.next_view() for _ in range(3)]
        self.assertEqual(views, ["nose", "behind", "cockpit"])

    def test_dials_show_what_happens(self):
        flight = FlyScene(self.app, BY_KEY["lw-4"])
        battle, player = flight.battle, flight.battle.player
        dials = lambda: {(name, size): angle for name, angle, _, size in Cockpit(self.app.stage, "bf109", False).readings(player, battle)}
        before = dials()
        player.place.y += 100
        player.speed += 20
        battle.fuel *= 0.5
        player.health *= 0.5
        after = dials()
        self.assertAlmostEqual(after["height", 1.0] - before["height", 1.0], math.tau / 100, places=4)    # 100 of 10000 metres
        self.assertGreater(after["speed", 1.0], before["speed", 1.0])
        self.assertLess(after["fuel", 0.95], before["fuel", 0.95])
        self.assertLess(after["damage", 0.95], before["damage", 0.95])

    def test_lines_of_the_announcer(self):
        self.assertEqual(opening(BY_KEY["raf-1"]), "Mission one. Convoy Bread. Start!")
        self.assertEqual(spoken_name("spitfire14"), "Spitfire mark 14")
        self.assertEqual(spoken_name("fw190"), "Focke Wulf one-ninety A")
        for mission in MISSIONS:
            self.assertNotIn("Mk", reward_line(mission))
        silent = Announcer(False)    # no sound card: nothing happens
        silent.say("Hello")
        silent.update(STEP)
        silent.close()

    def test_screens_ignore_the_mouse(self):
        flight = FlyScene(self.app, MISSIONS[0])
        self.app.scenes.reset(flight)
        before = Vector3(flight.battle.player.forward)
        for _ in range(60):
            self.app.act(pygame.event.Event(pygame.MOUSEMOTION, rel=(90, 50), pos=(300, 500), buttons=(1, 0, 0)))
            self.app.act(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(300, 500)))
            self.app.tick(STEP)
        self.assertLess(before.angle_to(flight.battle.player.forward), 1)
        self.assertEqual(flight.battle.shots, 0)


class EasyFlyingTest(unittest.TestCase):
    def fly(self, key, seconds, turn, climb, height=3000):
        plane = craft(key, height)
        self.pilot = plane.pilot = PlayerPilot()
        self.lean = 0.0
        self.go(plane, seconds, turn, climb)
        return plane

    def go(self, plane, seconds, turn, climb):
        for _ in range(int(seconds * 60)):
            self.pilot.turn, self.pilot.climb = turn, climb
            plane.step(STEP, self.pilot.fly(plane, None, STEP))
            self.lean = max(self.lean, abs(math.degrees(plane.bank)))
            self.assertEqual(plane.starved, 0)

    def test_never_turns_upside_down(self):
        rng = Random(4)
        for key in ("spitfire", "hurricane", "bf109"):
            plane = self.fly(key, 0.1, 0, 0, 9000)
            for _ in range(120):
                self.go(plane, rng.uniform(0.05, 1.5), rng.choice((-1, 0, 1)), rng.choice((-1, 0, 1)))
            self.assertLess(self.lean, 80, key)

    def test_left_and_right_turn_and_keep_the_height(self):
        for key in ("spitfire", "bf109"):
            for turn in (-1, 1):
                plane = self.fly(key, 4, turn, 0)
                east = plane.forward.z    # it started towards the north
                self.assertGreater(east * turn, 0.5)
                self.assertLess(abs(plane.place.y - 3000), 60)
                self.go(plane, 2, 0, 0)
                self.assertLess(abs(math.degrees(plane.bank)), 3)

    def test_up_and_down_move_the_nose_and_stay(self):
        for climb in (-1, 1):
            plane = self.fly("spitfire", 0.8, 0, climb)
            self.go(plane, 0.6, 0, 0)
            rise = plane.rise
            self.assertGreater(rise * climb, 0.12)
            self.go(plane, 2, 0, 0)
            self.assertAlmostEqual(plane.rise, rise, delta=0.02)
            self.assertLess(abs(math.degrees(plane.bank)), 2)

    def test_a_tap_is_a_small_change(self):
        plane = self.fly("spitfire", 0.1, 1, 0)
        self.go(plane, 2, 0, 0)
        self.assertLess(Vector3(1, 0, 0).angle_to(plane.forward), 3)
        self.assertLess(self.lean, 25)


if __name__ == "__main__":
    unittest.main()
