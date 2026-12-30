import math
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from random import Random

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from pygame import Vector3

from dust.game import FOES, CHAPTERS, REDWATER, SKILLS, Act, Duel, EnemyShotEvent, HitEvent, Person, Phase, Role, Shootout, State, Versus, begin
from dust.game.places import PLACES
from dust.game.ride import Ride
from dust.game.script import SCENES
from dust.scores import ScoreBook, rank_of

DT = 1 / 60


JOURNEYS = [begin(m.key, Random(5)) for m in CHAPTERS if m.key != "duels"]


def at_scene(index: int, wave: int = 0, skill: int = 1, chapter=REDWATER) -> Shootout:
    """The camera has arrived and a wave begins."""
    game = Shootout(skill, chapter)
    game.scene_at = index - 1
    game._next_scene()
    game._enter(Phase.FIGHT)
    game.wave_at = wave - 1
    game._next_wave()
    game.events.clear()
    return game


def shoot_at(game: Shootout, person: Person, spot: Vector3) -> None:
    start = game.view.place
    game.gun.wait = 0
    game.fire(start, (spot - start).normalize())


def visible_spots(game: Shootout, person: Person) -> list[Vector3]:
    joints, start, found = person.body.joints, game.view.place, []
    for a, b in (("head", "neck"), ("neck", "hip"), ("hip", "left knee"), ("hip", "right knee")):
        for k in range(5):
            spot = joints[a].lerp(joints[b], k / 4)
            met = game._meets(start, (spot - start).normalize())
            if met and met[1] is person:
                found.append(spot)
    return found


def play(skill: int, reaction: float, miss: float, seed: int, chapter=REDWATER) -> Shootout:
    """A player who needs some time and does not always hit."""
    game, random, wait, seen = Shootout(skill, chapter), Random(seed), 0.0, {}
    while game.phase not in (Phase.DONE, Phase.OVER) and game.time < 300:
        game.update(DT)
        game.events.clear()
        wait -= DT
        if game.phase is not Phase.FIGHT:
            continue
        if not game.gun.bullets:
            game.reload()
        foes = [p for p in game.people if not p.is_friend and p.state in (State.AIMS, State.SHOT)]
        for p in foes:
            seen.setdefault((id(p), p.shots), game.time)
        foes = sorted((p for p in foes if game.time - seen[id(p), p.shots] > reaction), key=lambda p: -p.share)
        if game.needs_blast and not any(p.is_danger for p in game.people) and wait <= 0:
            box = min((p for p in game.props if p.key == "tnt" and not p.is_broken), key=lambda p: p.place.z, default=None)
            if box:
                game.fire(game.view.place, (box.middle - game.view.place).normalize())
            wait = reaction
        elif foes and wait <= 0:
            joints = foes[0].body.joints
            spots = visible_spots(game, foes[0]) or [joints["neck"]]
            spot = (joints["neck"].lerp(joints["hip"], 0.35) if random.random() > 0.2 else joints["head"])
            spot = min(spots, key=spot.distance_to) + Vector3(random.gauss(0, miss), random.gauss(0, miss), 0)
            game.fire(game.view.place, (spot - game.view.place).normalize())
            wait = reaction
    return game


class StageTest(unittest.TestCase):
    def test_camera_stays_outside_of_walls(self):
        for scene in (s for m in JOURNEYS for s in m.scenes):
            place, ride = PLACES[scene.place], Ride(scene.ride)
            large = [p.box for p in place.furnish() if p.kind.size[1] > 0.5]
            solids = place.solids
            for i in range(int(ride.seconds * 60) + 1):
                place = ride.view(i / 60).place
                for box in (*solids, *large):
                    inside = all(low - 0.12 < v < high + 0.12 for v, low, high in zip(place, box.low, box.high))
                    self.assertFalse(inside, f"{scene.title} at {i / 60:.2f} s: {place}")

    def test_rides_are_smooth_and_joined(self):
        for chapter in JOURNEYS:
            for before, after in zip(chapter.scenes, chapter.scenes[1:]):
                if before.place == after.place and not chapter.posters:     # between two bounties there is a cut
                    a, b = before.ride[-1], after.ride[0]
                    self.assertEqual((a.place, a.at, a.fov), (b.place, b.at, b.fov))
        for scene in (s for m in JOURNEYS for s in m.scenes):
            ride = Ride(scene.ride)
            ways = [ride.view(i / 60).way for i in range(int(ride.seconds * 60))]
            self.assertLess(max(a.angle_to(b) for a, b in zip(ways, ways[1:])), 4.0, scene.title)

    def check_wave(self, chapter, s, w):
        scene = chapter.scenes[s]
        for i, role in enumerate(scene.waves[w]):
            if role.is_friend:
                continue
            game = at_scene(s, w, chapter=chapter)
            person = game.people[i] if game.people[i].role is role else next(p for p in game.people if p.role is role)
            game.people = [p for p in game.people if p is person or p.role.how == "stand"]
            best, inside = 0, False
            for _ in range(int(14 / DT)):
                for p in game.people:
                    p.update(DT, game.view.place)
                if person.state is State.AIMS and person.time > 0.4:
                    best = max(best, len(visible_spots(game, person)))
                    view = game.view
                    way = person.body.joints["neck"] - view.place
                    right = view.way.cross(Vector3(0, 1, 0)).normalize()
                    up, deep, high = right.cross(view.way), way.dot(view.way), math.tan(math.radians(view.fov / 2))
                    inside = deep > 0 and abs(way.dot(right) / deep / high * 9 / 16) < 0.92 and abs(way.dot(up) / deep / high) < 0.86
                    if best >= 5 and inside:
                        break
            self.assertGreaterEqual(best, 5, f"{chapter.key}, {scene.title}, wave {w}: {role}")
            self.assertTrue(inside, f"{chapter.key}, {scene.title}, wave {w}: {role}")

    def test_every_bandit_can_be_seen_and_hit(self):
        for chapter in JOURNEYS:
            for s, scene in enumerate(chapter.scenes):
                for w in range(len(scene.waves)):
                    self.check_wave(chapter, s, w)


class ShootoutTest(unittest.TestCase):
    def ready(self, scene=0, wave=0):
        game = at_scene(scene, wave)
        while not (game.people[0].state is State.AIMS and game.people[0].time > 0.4):
            game.update(DT)
        return game, game.people[0]

    def test_shot_bandit_falls_and_brings_points(self):
        game, foe = self.ready()
        shoot_at(game, foe, foe.body.joints["head"])
        self.assertIs(foe.state, State.FALLS)
        self.assertGreater(game.points, 0)
        self.assertEqual(game.tally.heads, 1)

    def test_shoulder_is_no_head(self):
        game, foe = self.ready()
        self.assertEqual(foe.touched(game.view.place, (foe.body.joints["neck"].lerp(foe.body.joints["hip"], 0.2) - game.view.place).normalize())[1], Person.BODY)

    def test_gun_out_of_the_hand(self):
        game, foe = self.ready()
        shoot_at(game, foe, foe.body.joints["right hand"] + foe.way * 0.2)
        self.assertIs(foe.state, State.GIVES_UP)
        self.assertFalse(foe.has_gun or foe.is_danger)

    def test_waiting_too_long_costs_a_life(self):
        game, foe = self.ready()
        while not any(isinstance(e, EnemyShotEvent) for e in game.events):
            game.update(DT)
        self.assertEqual(game.lives, game.skill.lives - 1)

    def test_friend_costs_life_and_points(self):
        game = at_scene(1, 0)
        friend = next(p for p in game.people if p.is_friend)
        while friend.state is not State.AIMS:
            game.update(DT)
        game.points = 5000
        shoot_at(game, friend, friend.body.joints["neck"].lerp(friend.body.joints["hip"], 0.5))
        self.assertEqual((game.points, game.lives), (4000, game.skill.lives - 1))

    def test_six_shots_then_reload(self):
        game = at_scene(0)
        for i in range(7):
            game.gun.wait = 0
            game.fire(game.view.place, Vector3(0, 1, 0))
        self.assertEqual((game.gun.bullets, game.tally.shots), (0, 6))
        game.reload()
        self.assertIsNone(game.gun.fire())
        for _ in range(50):
            game.update(DT)
        self.assertEqual(game.gun.bullets, 6)

    def test_explosion_takes_whoever_is_near(self):
        game = at_scene(1, 0)
        box = next(p for p in game.props if p.key == "tnt" and p.place.z > 5)
        foe = next(p for p in game.people if not p.is_friend)
        foe.place, foe.state = box.place + Vector3(1.5, 0, 0), State.AIMS
        shoot = box.middle - game.view.place
        game.fire(game.view.place, shoot.normalize())
        self.assertTrue(box.is_broken)
        self.assertIs(foe.state, State.FALLS)

    def test_continue_halves_points(self):
        game = at_scene(2, 1)
        game.points, game.lives, game.phase = 9000, 0, Phase.OVER
        game.go_on()
        self.assertEqual((game.points, game.lives, game.scene_at, game.wave_at, game.phase), (4500, 5, 2, 1, Phase.FIGHT))

    def test_last_one_falls_slowly(self):
        game = at_scene(0, len(SCENES[0].waves) - 1)
        for p in game.people:
            p.enter(State.GONE) if p.is_friend else p.fall(Vector3(0, 0, -1))
        game.update(DT)
        self.assertIs(game.phase, Phase.LAST)
        self.assertLess(game.pace, 0.5)
        for _ in range(200):
            game.update(DT)
        self.assertEqual(game.scene_at, 1)


class LevelTest(unittest.TestCase):
    def test_levels_differ(self):
        done = {}
        for skill in range(3):
            for name, reaction, miss in (("average", 0.6, 0.12), ("slow", 0.95, 0.2)):
                done[skill, name] = sum(play(skill, reaction, miss, seed).phase is Phase.DONE for seed in range(6))
        self.assertEqual(done[0, "slow"], 6)
        self.assertGreaterEqual(done[1, "average"], 5)
        self.assertGreaterEqual(done[2, "average"], 2)
        self.assertLessEqual(done[2, "slow"], 2)


class ChapterTest(unittest.TestCase):
    def test_a_good_player_gets_through_all(self):
        for key in ("train", "prison", "bounty"):
            for seed in range(3):
                game = play(1, 0.6, 0.12, seed, begin(key, Random(seed)))
                self.assertIs(game.phase, Phase.DONE, f"{key} {seed}: {game.scene_at}, {game.wave_at}")

    def test_only_one_in_the_crowd_fits_the_poster(self):
        for seed in range(60):
            chapter = begin("bounty", Random(seed))
            for scene, poster in zip(chapter.scenes, chapter.posters):
                crowd = [r for r in scene.waves[0] if r.outfit.startswith("look:")]
                self.assertEqual([r.wanted for r in crowd if r.outfit == poster.look.key], [True])
                self.assertGreater(len(crowd), 4)

    def wanted(self):
        game = at_scene(0, 0, chapter=begin("bounty", Random(5)))
        while not (game.wanted and game.wanted.shows_gun):
            game.update(DT)
        return game, game.wanted

    def test_alive_pays_more(self):
        game, person = self.wanted()
        shoot_at(game, person, person.body.joints["right hand"] + person.point * 0.12)
        alive = game.points
        self.assertEqual((person.state, game.tally.caught), (State.GIVES_UP, 1))
        game, person = self.wanted()
        shoot_at(game, person, person.body.joints["neck"].lerp(person.body.joints["hip"], 0.95))
        self.assertEqual(game.tally.caught, 0)
        self.assertGreater(alive, 2 * game.points)

    def test_boss_needs_several_shots(self):
        chapter = begin("train")
        game = at_scene(3, len(chapter.scenes[3].waves) - 1, chapter=chapter)
        while not game.boss or game.boss.state is not State.AIMS:
            game.update(DT)
        boss, shots = game.boss, 0
        while boss.is_danger and shots < 20:
            while boss.state is not State.AIMS or boss.time < 0.4:
                game.update(DT)
            shots += 1
            game.gun.bullets, game.lives = 6, 5
            shoot_at(game, boss, boss.body.joints["head"])
            for _ in range(10):
                game.update(DT)
        self.assertGreater(shots, 2)
        self.assertLess(shots, 20)

    def test_only_dynamite_opens_the_gate(self):
        game = at_scene(2, 0, chapter=begin("prison"))
        gate = next(p for p in game.props if p.key == "gate")
        game.fire(game.view.place, (gate.middle - game.view.place).normalize())
        self.assertFalse(gate.is_broken)
        box = min((p for p in game.props if p.key == "tnt"), key=lambda p: p.place.z)
        game.people = []
        game.gun.wait = 0
        game.fire(game.view.place, (box.middle - game.view.place).normalize())
        for _ in range(30):
            game.update(DT)
        self.assertTrue(gate.is_broken)

    def test_two_players(self):
        game = Versus(3)
        game.update(1.0)
        game.fire(0)                      # too early: the other one gets the star
        self.assertEqual((game.wins, game.is_foul), ([0, 1], True))
        while not game.is_over:
            game.update(DT)
            if game.state == "draw":
                game.fire(1)
        self.assertEqual(game.wins, [0, 3])


class DuelTest(unittest.TestCase):
    def test_every_gunslinger_can_be_beaten(self):
        for key, foe in FOES.items():
            for seed in range(4):
                duel = Duel(seed=seed, foe=foe)
                duel.skip()
                while duel.act is not Act.DRAW:
                    duel.update(DT, True)
                for person in duel.foes:
                    for _ in range(24):
                        duel.update(DT, False)
                    self.shoot(duel, "neck")
                self.assertIs(duel.act, Act.WON, f"{key} {seed}")

    def drawn(self, seed=1):
        duel = Duel(seed=seed)
        duel.skip()
        while duel.act is not Act.DRAW:
            duel.update(DT, True)
        return duel

    def shoot(self, duel, joint):
        start = duel.view.place
        duel.fire(start, (duel.foe.body.joints[joint] - start).normalize())

    def test_camera_shots_lead_to_the_duel(self):
        duel, seen = Duel(seed=1), []
        while duel.act is Act.SHOTS:
            if duel.shot not in seen:
                seen.append(duel.shot)
            duel.update(DT, True)
        self.assertEqual(seen, ["clock", "boots", "his eyes", "my eyes", "his hand", "wide"])

    def test_fast_shot_wins(self):
        duel = self.drawn()
        for _ in range(30):
            duel.update(DT, False)
        self.shoot(duel, "neck")
        self.assertIs(duel.act, Act.WON)
        self.assertGreater(duel.points, Duel.POINTS)

    def test_slow_one_is_hit(self):
        duel = self.drawn()
        while duel.act is Act.DRAW:
            duel.update(DT, False)
        self.assertIs(duel.act, Act.LOST)
        while duel.act is Act.LOST:
            duel.update(DT, True)
        self.assertIs(duel.act, Act.HOLD)

    def test_too_early_is_a_foul(self):
        duel = Duel(seed=1)
        duel.skip()
        while duel.act is not Act.WAIT:
            duel.update(DT, True)
        duel.update(DT, False)
        self.assertIs(duel.act, Act.FOUL)


class ScoreTest(unittest.TestCase):
    def test_kept_and_sorted(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            book = ScoreBook(path)
            for points in (300, 900, 600):
                book.sign(book.submit(points, 50, 1), "BOB")
            self.assertEqual([e.points for e in ScoreBook(path).entries], [900, 600, 300])
            for i in range(12):
                book.submit(1000 + i, 50, 1)
            self.assertEqual((len(book.best), len(book.entries)), (10, 15))     # nothing is thrown away early
            self.assertIsNone(book.submit(5, 50, 1))

    def test_files_of_older_versions(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            path.write_text('{"name":"TOM","entries":[{"name":"TOM","points":12000,"accuracy":95,"skill":1},{"name":"TOM","points":7000,"accuracy":88,"skill":1,"mission":"train"}]}', "utf8")
            book = ScoreBook(path)
            self.assertEqual([(e.points, e.chapter) for e in book.best], [(12000, "redwater"), (7000, "train")])
            self.assertEqual(book.reached, 2)
            book.reach(4)
            book.reach(3)
            book.submit(90000, 50, 1, "end")
            book = ScoreBook(path)
            self.assertEqual((book.reached, len(book.entries)), (5, 3))

    def test_strange_file_is_not_lost(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            path.write_text("what is this", "utf8")
            book = ScoreBook(path)
            book.submit(100, 50, 1)
            self.assertEqual((Path(folder) / "scores-old.json").read_text("utf8"), "what is this")

    def test_ranks(self):
        self.assertEqual([rank_of(n) for n in (0, 30000, 10 ** 6)], ["Greenhorn", "Deputy", "Legend"])


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from dust.app import Application
        cls.app = Application()

    @classmethod
    def tearDownClass(cls):
        cls.app.audio.close()

    def key(self, key, text=""):
        self.app.act(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=text, mod=0))

    def click(self, x, y, button=1):
        self.app.act(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=(x, y)))

    def run_for(self, seconds, dt=1 / 30):
        for _ in range(round(seconds / dt)):
            self.app.scenes.update(dt)
        self.app.tick(dt)

    def test_title_with_the_mouse(self):
        from dust.scenes import ChaptersScene, HelpScene, PlayScene, StoryScene, TitleScene
        self.app.scenes.reset(TitleScene(self.app))
        title = self.app.scenes.current
        self.app.tick(DT)
        self.click(*title.menu.rect(5).center)
        self.app.tick(DT)
        self.assertIsInstance(self.app.scenes.current, HelpScene)
        self.click(640, 300)
        self.click(title.menu.rect(1).right - 20, title.menu.rect(1).centery)
        self.assertEqual(title.skill, 2)
        self.click(*title.menu.rect(0).center)
        self.assertIsInstance(self.app.scenes.current, StoryScene)
        self.run_for(1)
        self.click(640, 300)
        self.run_for(1)
        self.assertIsInstance(self.app.scenes.current, PlayScene)
        self.assertEqual(self.app.scenes.current.game.chapter.key, "redwater")
        chapters = ChaptersScene(self.app)
        self.app.scenes.reset(chapters)
        self.app.scores.reached = 3
        self.click(*chapters.rect(3).center)                # not reached yet
        self.assertIs(self.app.scenes.current, chapters)
        self.click(*chapters.rect(2).center)
        self.assertEqual(self.app.scenes.current.chapter.key, "bounty")
        self.app.scenes.reset(PlayScene(self.app, 2))
        self.assertEqual(self.app.scenes.current.game.skill, SKILLS[2])

    def test_cross_and_bullet_agree(self):
        from dust.scenes import PlayScene
        self.app.scenes.reset(PlayScene(self.app))
        scene = self.app.scenes.current
        scene.skip()
        while not any(p.state is State.AIMS and p.time > 0.4 for p in scene.game.people):
            self.app.scenes.update(DT)
        foe = next(p for p in scene.game.people if p.state is State.AIMS)
        self.app.mouse = 100, 100
        self.app.scenes.update(DT)
        x, y, _ = scene.world.eye.project(foe.body.joints["head"], (1280, 720))
        self.click(x, y)
        self.assertIs(foe.state, State.FALLS)
        self.app.tick(DT)
        self.click(100, 100, 3)
        self.assertGreater(scene.game.gun.loading, 0)
        self.key(pygame.K_ESCAPE)
        time = scene.game.time
        self.run_for(0.5)
        self.assertEqual(scene.game.time, time)
        self.key(pygame.K_ESCAPE)
        self.assertIs(self.app.scenes.current, scene)

    def test_stick_moves_the_cross_and_trigger_fires(self):
        from dust.scenes import PlayScene
        self.app.scenes.reset(PlayScene(self.app))
        scene, pads = self.app.scenes.current, self.app.pads
        scene.skip()
        self.run_for(2)
        self.app.mouse, axes = (640, 360), {pygame.CONTROLLER_AXIS_LEFTX: 1.0, pygame.CONTROLLER_AXIS_TRIGGERRIGHT: 1.0}
        pads.axis = lambda axis: axes.get(axis, 0.0)
        try:
            self.run_for(0.3)
        finally:
            del pads.axis
        self.assertGreater(self.app.mouse[0], 800)
        self.assertEqual(scene.game.gun.bullets, 5)       # one shot for each pull

    def test_continue_and_game_over(self):
        from dust.scenes import ContinueScene, PlayScene, ResultScene
        self.app.scenes.reset(PlayScene(self.app))
        scene = self.app.scenes.current
        scene.skip()
        while not isinstance(self.app.scenes.current, ContinueScene):
            self.app.scenes.update(1 / 30)
        self.run_for(1)
        self.key(pygame.K_RETURN)
        self.assertIs(self.app.scenes.current, scene)
        self.assertEqual(scene.game.lives, scene.game.skill.lives)
        while not isinstance(self.app.scenes.current, ResultScene):
            self.app.scenes.update(1 / 30)
        self.app.tick(DT)

    def test_duel_to_the_best_list(self):
        from dust.scenes import DuelScene, NameScene, ResultScene, TitleScene
        game = Shootout(1, replace(begin("duels"), foes=("crow",)))
        game.points = 50000
        self.app.scenes.reset(DuelScene(self.app, game, 1, seed=2))
        scene = self.app.scenes.current
        self.run_for(0.5)
        self.click(640, 650)
        while scene.duel.act is not Act.DRAW:
            self.app.scenes.update(DT)
        self.run_for(0.3)
        x, y, _ = scene.world.eye.project(scene.duel.foe.body.joints["neck"], (1280, 720))
        self.click(x, y)
        self.assertIs(scene.duel.act, Act.WON)
        while not isinstance(self.app.scenes.current, ResultScene):
            self.app.scenes.update(1 / 30)
        self.assertGreater(game.points, 53000)
        self.run_for(1)
        self.key(pygame.K_RETURN)
        self.assertIsInstance(self.app.scenes.current, NameScene)
        for letter in "ZOE":
            self.key(ord(letter.lower()), letter.lower())
        self.key(pygame.K_RETURN)
        self.app.tick(DT)
        self.assertEqual(self.app.scores.entries[0].name, "ZOE")
        self.key(pygame.K_RETURN)
        self.assertIsInstance(self.app.scenes.current, TitleScene)

    def test_the_whole_story(self):
        """From the first page to the last duel, through every change of place."""
        from dust.scenes import DuelScene, PlayScene, ResultScene, StoryScene
        self.app.scenes.reset(StoryScene(self.app, 1, 1))
        told, places, duels, points, n = [], set(), [], 0, 0
        while not isinstance(self.app.scenes.current, ResultScene):
            scene, n = self.app.scenes.current, n + 1
            self.assertLess(n, 60000)
            if isinstance(scene, StoryScene):
                if scene.number not in told:
                    told.append(scene.number)
                    self.app.tick(DT)
                    self.assertEqual(scene.before.points if scene.before else 0, points)
                self.click(640, 300)
                self.app.scenes.update(1 / 30)
                continue
            game = scene.game
            game.lives = 5
            if isinstance(scene, PlayScene):
                if game.phase is Phase.FIGHT and n % 20 == 0:
                    for p in game.people:
                        if p.is_danger and p.state is State.AIMS:
                            p.fall(Vector3(0, 0, -1))
                    for p in game.props:
                        if p.key == "gate" and game.needs_blast:
                            p.is_broken = True
                self.app.scenes.update(1 / 30)
                places.add(scene.world.place)
                if n % 60 == 0:
                    self.app.tick(0)
            elif isinstance(scene, DuelScene):
                duel = scene.duel
                if scene not in duels:
                    duels.append(scene)
                    self.app.tick(DT)
                    duel.skip()
                self.app.mouse = 640, 650
                self.app.scenes.update(DT)
                if duel.act is Act.DRAW and duel.act_time > 0.3:
                    for foe in duel.foes:
                        self.app.scenes.update(0.26)
                        x, y, _ = scene.world.eye.project(foe.body.joints["neck"], (1280, 720))
                        self.click(x, y)
            points = game.points
        result = self.app.scenes.current
        self.app.tick(DT)
        self.assertEqual((told, len(duels), result.is_won), ([1, 2, 3, 4, 5], 6, True))
        self.assertEqual(places, {"town", "train", "prison", "desert"})
        self.assertEqual((result.entry.chapter, result.entry.points), ("end", points))
        self.assertAlmostEqual(result.game.tally.par, sum(c.par for c in CHAPTERS))
        self.assertEqual(self.app.scores.reached, 5)

    def test_two_players_with_keys(self):
        from dust.scenes import VersusScene
        self.app.scenes.reset(VersusScene(self.app, 3))
        scene = self.app.scenes.current
        while scene.game.state != "draw":
            self.app.scenes.update(DT)
        self.key(pygame.K_l, "l")
        self.assertEqual(scene.game.wins, [0, 1])
        self.app.tick(DT)

    def test_camera_for_the_last_one_is_free(self):
        from dust.view.director import is_clear, last_view
        for s, scene in enumerate(SCENES):
            for w, wave in enumerate(scene.waves):
                game = at_scene(s, w)
                for person in game.people:
                    person.place = Vector3(person.role.place)
                    person.fall(Vector3(0, 0, -1))
                    view = last_view(person, game)
                    if view:
                        self.assertTrue(is_clear(view.place, person.place + Vector3(0, 1.1, 0), game) or person.role.on_roof)


class SoundTest(unittest.TestCase):
    def test_music_loops_without_clipping(self):
        from dust.music import crickets, hooves, night, ride, showdown, train
        from dust.synth import Synth
        for tune in (ride, showdown, night, train, hooves, crickets):
            samples = tune(Synth(22050))
            self.assertLess(max(map(abs, samples)), 0.95)
            self.assertGreater(max(map(abs, samples)), 0.10)
            self.assertLess(abs(samples[0] - samples[-1]), 0.2)


if __name__ == "__main__":
    unittest.main()
