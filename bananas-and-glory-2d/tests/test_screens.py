"""Every screen, without a window or a sound card."""
import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from engine.level import THEMES, load
from engine.world import World
from game.app import Application
from game.music import TUNES
from game.scenes import DOWN, ENTER, ESCAPE, LEFT, RIGHT, UP, WORLDS, HelpScene, MapScene, PauseScene, PlayScene, ResultScene, TitleScene, tune_of
from game.scores import ScoreBook
from ide.link import report


class ScreenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Application()

    @classmethod
    def tearDownClass(cls):
        cls.app.audio.close()

    def setUp(self):
        self.app.scores.best.clear()
        self.app.held.clear()
        self.app.go(TitleScene(self.app))

    def tick(self, frames: int = 2) -> None:
        for _ in range(frames):
            self.app.tick(1 / 60)

    def key(self, key: int, scancode: int = 0, is_down: bool = True) -> None:
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN if is_down else pygame.KEYUP, key=key, scancode=scancode, mod=0, unicode=""))
        self.tick()

    def test_the_way_through_the_menus(self):
        self.key(DOWN)
        self.key(ENTER)
        self.assertEqual(self.app.scores.hearts, 5)
        self.key(RIGHT)
        self.assertEqual(self.app.scores.hearts, 3)
        self.key(DOWN)
        self.key(ENTER)
        self.assertTrue(self.app.audio.is_muted)
        self.key(pygame.K_m)
        self.assertFalse(self.app.audio.is_muted)
        self.key(DOWN)
        self.key(ENTER)
        self.assertIsInstance(self.app.scene, HelpScene)
        self.key(ESCAPE)
        self.key(ENTER)
        self.assertIsInstance(self.app.scene, MapScene)
        self.assertEqual(self.app.scene.key, "jungle-1")
        self.key(DOWN)
        self.key(ENTER)                 # still locked
        self.assertIsInstance(self.app.scene, MapScene)
        self.key(UP)
        self.key(RIGHT)
        self.assertEqual(self.app.scene.key, "cave-1")
        self.key(LEFT)
        self.key(ENTER)
        self.assertIsInstance(self.app.scene, PlayScene)
        self.key(ESCAPE)
        self.assertIsInstance(self.app.scene, PauseScene)
        self.key(ESCAPE)
        self.assertIsInstance(self.app.scene, PlayScene)

    def test_keys_move_the_monkey(self):
        self.app.go(PlayScene(self.app, "jungle-1"))
        self.tick(20)
        r = self.app.scene.world.runner
        x = r.x
        self.key(pygame.K_d, pygame.KSCAN_D)
        self.tick(20)
        self.assertGreater(r.x, x + 1)
        self.key(pygame.K_d, pygame.KSCAN_D, is_down=False)
        self.tick(20)
        self.assertEqual(r.vx, 0)
        self.key(pygame.K_SPACE, pygame.KSCAN_SPACE)
        self.assertGreater(r.vy, 0)
        self.assertFalse(r.ground)

    def test_a_gamepad_moves_the_monkey(self):
        self.app.go(PlayScene(self.app, "jungle-1"))
        self.tick(20)
        self.app.pads.stick = lambda: (1.0, 0.0)
        try:
            self.tick(20)
        finally:
            del self.app.pads.stick
        self.assertGreater(self.app.scene.world.runner.x, 3.5)
        self.app.scene.push(pygame.CONTROLLER_BUTTON_A)
        self.tick()
        self.assertGreater(self.app.scene.world.runner.vy, 0)
        self.app.scene.push(pygame.CONTROLLER_BUTTON_START)
        self.assertIsInstance(self.app.scene, PauseScene)

    def test_losing_the_window_pauses(self):
        self.app.go(PlayScene(self.app, "jungle-1"))
        self.app.held.add(pygame.KSCAN_D)
        pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        self.tick()
        self.assertIsInstance(self.app.scene, PauseScene)
        self.assertFalse(self.app.held)

    def test_from_the_goal_to_the_next_level(self):
        for key, after in (("jungle-1", "jungle-2"), ("jungle-2", "cave-1"), ("cave-3", "")):
            self.app.go(PlayScene(self.app, key))
            world = self.app.scene.world
            goal = world.level.of("F")[0]
            world.runner.put(goal.x, goal.y)
            self.tick(250)
            self.assertIsInstance(self.app.scene, ResultScene)
            self.assertIn(key, self.app.scores.best)
            self.assertEqual(self.app.scene.next, after)
            self.key(ENTER)
            self.assertEqual(self.app.scene.key, after or key)

    def test_every_world_has_a_name_and_a_tune(self):
        self.assertEqual(set(WORLDS), set(THEMES))
        for level in self.app.levels.values():
            self.assertIn(tune_of(level), TUNES)

    def test_the_ide_hears_about_every_screen(self):
        title = self.app.scene
        play = PlayScene(self.app, "cave-3")
        for scene in (title, HelpScene(self.app, title.demo), MapScene(self.app, title.demo), play, PauseScene(self.app, play), ResultScene(self.app, play)):
            self.app.scene = scene
            news = json.loads(json.dumps(report(self.app)))
            level = self.app.levels[news["level"]]
            self.assertEqual(len(news["taken"]), sum(t.kind in "bGh" for t in level.things))
            self.assertEqual((len(news["rafts"]), len(news["reached"])), (len(level.tracks), len(level.of("C"))))

    def test_signs_know_the_buttons(self):
        for level in self.app.levels.values():
            for text in level.pad_signs.values():
                self.assertNotIn("{", text.format(**self.app.pads.names))


class ScoreTest(unittest.TestCase):
    def test_results_are_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            book = ScoreBook(path)
            for clock, gold in ((80, 0), (40, 2)):
                world = World(load("jungle-1"))
                world.clock = clock
                [p for p in world.pickups if p.kind == "G"][gold].is_taken = True
                book.submit(world)
            book.is_relaxed = True
            book.save()
            again = ScoreBook(path)
            self.assertEqual(again.best["jungle-1"], {"bananas": 0, "golds": [0, 2], "time": 40})
            self.assertEqual((again.hearts, again.stars(load("jungle-1"))), (5, 2))
            self.assertTrue(again.is_open("jungle-2") and again.is_open("cave-1") and not again.is_open("cave-2"))

    def test_a_strange_file_is_not_thrown_away(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            path.write_text("bananas!", "utf8")
            ScoreBook(path).save()
            self.assertEqual((Path(folder) / "scores-old.json").read_text("utf8"), "bananas!")


if __name__ == "__main__":
    unittest.main()
