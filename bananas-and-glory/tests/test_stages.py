"""Every stage can be finished, and every golden banana can be reached."""
import unittest

from monkey.game import DIFFICULTIES, KEYS, Controls, World, build, play
from monkey.game.things import Solid


class StageTest(unittest.TestCase):
    def test_the_bot_finishes_every_stage(self):
        for key in KEYS:
            with self.subTest(key):
                # the chases for real; elsewhere the bot does not look out for animals
                world = World(build(key), DIFFICULTIES[1], is_god=not key.endswith("3"))
                self.assertTrue(play(world, 120))

    def test_a_clean_run_is_faster_than_the_star(self):
        for key in KEYS:
            with self.subTest(key):
                world = World(build(key), is_god=True)
                self.assertTrue(play(world, world.stage.par), key)

    def test_golden_bananas_can_be_reached_and_left(self):
        for key in KEYS:
            stage = build(key)
            for number, gold in enumerate(p for p in stage.pickups if p.kind == "gold"):
                with self.subTest(f"{key}, {number}"):
                    island = next(s for s in stage.solids if s.kind not in ("wall", "spring") and abs(s.x - gold.x) < 0.1 and abs(s.z - gold.z) < 0.1)
                    ground = next(s for s in stage.solids if s.kind in ("ground", "ice") and abs(s.z - gold.z) < s.l / 2 and abs(s.x - gold.x) < 12)
                    world = World(stage, is_god=True)
                    stage.foes.clear()
                    side = 1 if island.x > ground.x else -1
                    self._leap(world, (ground.x + side * (ground.w / 2 - 0.5), ground.y, gold.z), island)
                    self.assertTrue(gold.is_taken)
                    self._leap(world, (island.x - side * 0.6, island.y, gold.z), ground)

    def _leap(self, world: World, start, goal: Solid) -> None:
        p = world.player
        p.x, p.y, p.z = start
        p.vx = p.vy = p.vz = 0.0
        run = Controls()
        for _ in range(10):
            world.step(run)
        self.assertIsNotNone(p.ground)
        world.step(Controls(jump=True, holds_jump=True))
        for _ in range(300):
            way = 1 if goal.x > p.x else -1
            is_near = abs(goal.x - p.x) < 0.5
            world.step(Controls(x=0 if is_near else way, jump=p.vy < 0 and p.can_double, holds_jump=True))
            if p.ground is goal:
                return
        self.fail("the leap is too long")

    def test_nothing_stands_on_a_checkpoint(self):
        for key in KEYS:
            stage = build(key)
            for point in stage.checkpoints:
                for h in stage.hazards:
                    self.assertGreater(abs(h.z - point.z) + abs(h.x - point.x), 1.0, key)


if __name__ == "__main__":
    unittest.main()
