"""Every screen, without a window or a sound card."""
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from monkey.app import Application
from monkey.game import KEYS, Bot
from monkey.scenes import DOWN, ENTER, ESCAPE, LEFT, RIGHT, UP, HelpScene, MapScene, PauseScene, PlayScene, ResultScene, TitleScene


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
        level = self.app.scores.level
        self.key(ENTER)
        self.assertNotEqual(self.app.scores.level, level)
        self.key(DOWN)
        self.key(ENTER)
        self.assertIsInstance(self.app.scene, HelpScene)
        self.key(ESCAPE)
        self.key(ENTER)
        self.assertIsInstance(self.app.scene, MapScene)
        self.key(DOWN)
        self.key(ENTER)                 # still locked
        self.assertIsInstance(self.app.scene, MapScene)
        self.key(UP)
        self.key(RIGHT)
        self.key(LEFT)
        self.key(ENTER)
        self.assertIsInstance(self.app.scene, PlayScene)
        self.assertEqual(self.app.scene.key, "jungle-1")
        self.key(ESCAPE)
        self.assertIsInstance(self.app.scene, PauseScene)
        self.key(ESCAPE)
        self.assertIsInstance(self.app.scene, PlayScene)

    def test_keys_move_the_monkey(self):
        self.app.go(PlayScene(self.app, "jungle-1"))
        self.tick(20)
        p = self.app.scene.world.player
        z = p.z
        self.key(pygame.K_z, pygame.KSCAN_W)          # a French keyboard
        self.tick(20)
        self.assertLess(p.z, z - 1)
        self.key(pygame.K_z, pygame.KSCAN_W, is_down=False)
        self.tick(20)
        self.assertEqual(p.vz, 0)
        self.key(pygame.K_SPACE, pygame.KSCAN_SPACE)
        self.assertGreater(p.vy, 0)
        self.assertIsNone(p.ground)

    def test_losing_the_window_pauses(self):
        self.app.go(PlayScene(self.app, "jungle-1"))
        self.app.held.add(pygame.KSCAN_W)
        pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        self.tick()
        self.assertIsInstance(self.app.scene, PauseScene)
        self.assertFalse(self.app.held)

    def test_from_the_goal_to_the_next_stage(self):
        self.app.go(PlayScene(self.app, "cave-1"))
        play = self.app.scene
        x, y, z = play.world.stage.goal
        play.world.player.x, play.world.player.y, play.world.player.z = x, y, z
        self.tick(240)
        self.assertIsInstance(self.app.scene, ResultScene)
        self.assertIn("cave-1", self.app.scores.best)
        self.key(ENTER)
        self.assertEqual(self.app.scene.key, "cave-2")

    def test_every_stage_can_be_drawn(self):
        for key in KEYS:
            with self.subTest(key):
                self.app.go(PlayScene(self.app, key))
                world = self.app.scene.world
                for z in range(0, int(world.stage.goal[2]), -45):
                    x, y = world.stage.way_at(z)
                    world.player.x, world.player.y, world.player.z = x, y, float(z)
                    self.tick(2)


if __name__ == "__main__":
    unittest.main()
