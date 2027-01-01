"""Draws everything once. Needs OpenGL 3.3, but no window on the screen."""
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"

import numpy as np
import pygame

import gallery
from art import Pen, Rig
from engine.level import ANIMALS, LEGEND, THEMES, keys
from main import Game


class PicturesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.game = Game()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def _look(self) -> np.ndarray:
        return pygame.surfarray.array3d(self.game.screen.snapshot()).astype(int)

    def test_all_drawings_can_be_baked(self):
        for name, make in gallery.DRAWINGS.items():
            with self.subTest(name):
                made = make()
                if isinstance(made, Pen):
                    self.assertGreater(made.bake(0.5).body[..., 3].max(), 0.1)

    def test_figures_have_their_clips(self):
        for name, make in gallery.RIGS.items():
            with self.subTest(name):
                rig = make()
                self.assertIsInstance(rig, Rig)
                wanted = {"stand", "run", "jump", "fall", "climb", "spin", "hurt", "cheer"} if name == "monkey" else {"calm", "angry", "tired"}
                self.assertLessEqual(wanted, set(rig.clips))

    def test_every_animal_has_a_figure(self):
        for letter in ANIMALS:
            self.assertIn(letter, LEGEND)
            self.assertIn(gallery.LETTERS[letter], gallery.RIGS)

    def test_every_theme_is_there(self):
        self.assertEqual(set(THEMES), set(gallery.THEMES))

    def test_levels_can_be_played(self):
        game = self.game
        for i, key in enumerate(keys()):
            with self.subTest(key):
                game.at = i
                game.start()
                game.is_paused = False
                for _ in range(5):
                    game.tick(1 / 60)
                first = self._look()
                self.assertGreater(first.std(), 20)
                game.held.add(pygame.KSCAN_RIGHT)
                for _ in range(40):
                    game.tick(1 / 60)
                game.held.clear()
                self.assertGreater(game.world.runner.x, game.world.level.start[0] + 2)
                self.assertGreater(abs(self._look() - first).mean(), 0.5)


if __name__ == "__main__":
    unittest.main()
