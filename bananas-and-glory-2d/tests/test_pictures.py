"""Draws everything once. Needs OpenGL 3.3, but no window on the screen."""
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"

import numpy as np
import pygame

import gallery
from art import Pen, Rig
from engine.level import ANIMALS, LEGEND, THEMES, keys, load
from engine.runner import Controls
from engine.screen import Screen
from engine.view import View
from engine.world import World


class PicturesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        cls.screen = Screen()
        cls.views = {name: View(cls.screen, gallery.make_theme(name), gallery.make_cast()) for name in THEMES}

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def _look(self) -> np.ndarray:
        return pygame.surfarray.array3d(self.screen.snapshot()).astype(int)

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

    def test_levels_can_be_drawn(self):
        for key in keys():
            with self.subTest(key):
                world, looks = World(load(key), is_god=True), []
                view = self.views[world.level.theme]
                view.begin(world)
                for frame in range(46):
                    share = world.update(1 / 60, Controls(x=1))
                    view.update(1 / 60, share)
                    if frame in (4, 45):
                        self.screen.begin()
                        view.draw()
                        self.screen.end()
                        looks.append(self._look())
                self.assertGreater(looks[0].std(), 10)
                self.assertGreater(abs(looks[1] - looks[0]).mean(), 0.5)


if __name__ == "__main__":
    unittest.main()
