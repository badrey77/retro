"""The rules, without a window."""
import json
import math
import tempfile
import unittest
from pathlib import Path

from monkey.game import DIFFICULTIES, KEYS, Controls, World, build
from monkey.game.builder import Builder
from monkey.game.things import Foe, Hazard, Pickup, Solid
from monkey.scores import ScoreBook


def meadow(kind: str = "ground") -> World:
    """A long flat stage with nothing on it."""
    b = Builder("jungle-1", "Meadow", "jungle")
    b.run(60, 12, bananas=0, kind=kind)
    for _ in range(3):
        b.stage.pickups.append(Pickup("gold", 90, 0, 0))
    world = World(b.finish(60))
    world.player.z = -20.0
    run(world, 0.2)
    world.events.clear()
    return world


def run(world: World, seconds: float, **wants) -> None:
    c = Controls(**wants)
    for _ in range(round(seconds * 60)):
        world.update(1 / 60, c)


def kinds(world: World) -> list[str]:
    return [e.kind for e in world.events]


class RunningTest(unittest.TestCase):
    def test_runs_and_stops(self):
        world = meadow()
        run(world, 1.0, ahead=1.0)
        self.assertAlmostEqual(world.player.vz, -7.0, places=3)
        run(world, 0.3)
        self.assertEqual(world.player.vz, 0)

    def test_diagonal_is_not_faster(self):
        world = meadow()
        run(world, 0.5, ahead=1.0, x=1.0)
        self.assertAlmostEqual(math.hypot(world.player.vx, world.player.vz), 7.0, places=2)

    def test_ice_is_slippery(self):
        far = []
        for kind in ("ground", "ice"):
            world = meadow(kind)
            run(world, 1.0, ahead=1.0)
            z = world.player.z
            run(world, 2.0)
            far.append(z - world.player.z)
        self.assertGreater(far[1], far[0] * 3)

    def _highest(self, world: World, seconds: float = 1.0, **wants) -> float:
        c, top = Controls(jump=True, **wants), 0.0
        for _ in range(round(seconds * 60)):
            world.update(1 / 60, c)
            top = max(top, world.player.y)
        return top

    def test_holding_jumps_higher(self):
        low, high = self._highest(meadow()), self._highest(meadow(), holds_jump=True)
        self.assertGreater(high, low * 1.4)
        self.assertGreater(high, 1.8)

    def test_only_two_jumps(self):
        world = meadow()
        for _ in range(4):
            run(world, 0.15, jump=True, holds_jump=True)
        self.assertEqual([k for k in kinds(world) if k in ("jump", "double")], ["jump", "double"])

    def test_jump_shortly_after_the_edge(self):
        world = meadow()
        world.player.ground, world.player.since_ground, world.player.y = None, 0.05, 0.5
        world.step(Controls(jump=True))
        self.assertEqual(kinds(world), ["jump"])

    def test_walls_stop(self):
        world = meadow()
        world.stage.solids.append(Solid(0, 3.0, -25, 12, 1, 3, "wall"))
        run(world, 2.0, ahead=1.0)
        self.assertAlmostEqual(world.player.z, -24.2, places=2)

    def test_same_at_every_frame_rate(self):
        places = []
        for fps in (30, 60, 144):
            world, c = meadow(), Controls(ahead=1.0, x=0.3)
            for _ in range(fps):
                world.update(1 / fps, c)
            places.append(world.player.z)
        self.assertLess(max(places) - min(places), 0.12)

    def test_carried_by_a_platform(self):
        world = meadow()
        s = Solid(0, 1.0, -20, 3, 3, 0.7, "move", (3, 0, 0), 4.0)
        world.stage.solids.append(s)
        world.player.y = 1.0 + 1e-3
        run(world, 0.1)
        spot, places = world.player.x - s.x, []
        for _ in range(200):
            run(world, 1 / 60)
            self.assertIs(world.player.ground, s)
            self.assertAlmostEqual(world.player.x - s.x, spot, places=6)
            places.append(world.player.x)
        self.assertGreater(max(places) - min(places), 5)

    def test_crumbling_ground_breaks_and_returns(self):
        world = meadow()
        s = Solid(0, 1.0, -20, 3, 3, 0.7, "crumble")
        world.stage.solids.append(s)
        world.player.y = 1.001
        run(world, 0.4)
        self.assertTrue(s.is_there)
        run(world, 0.6)
        self.assertFalse(s.is_there)
        run(world, 3.0)
        self.assertTrue(s.is_there)


class MeetingTest(unittest.TestCase):
    def _foe(self, kind: str) -> tuple[World, Foe]:
        world = meadow()
        foe = Foe(kind, 0, 0, -20, bounds=(-3, 3, -23, -17))
        world.stage.foes.append(foe)
        return world, foe

    def _drop_on(self, kind: str) -> tuple[World, Foe]:
        world, foe = self._foe(kind)
        world.player.y = 1.6
        run(world, 0.5)
        return world, foe

    def test_stomp(self):
        world, foe = self._drop_on("snake")
        self.assertEqual((foe.state, world.hearts), ("gone", 3))
        self.assertGreater(world.player.y, 0.5)

    def test_scorpions_sting_upwards(self):
        world, foe = self._drop_on("scorpion")
        self.assertEqual(world.hearts, 2)
        self.assertNotEqual(foe.state, "gone")

    def test_spin(self):
        for kind, state in (("scorpion", "gone"), ("snake", "gone"), ("lizard", "calm")):
            world, foe = self._foe(kind)
            world.player.z = -19.0
            world.step(Controls(spin=True))
            self.assertEqual(foe.state, state, kind)

    def test_safe_for_a_moment_after_a_hit(self):
        world, _ = self._foe("snake")
        run(world, 1.0)
        self.assertEqual(world.hearts, 2)

    def test_last_heart_leads_back_to_the_checkpoint(self):
        world, _ = self._foe("snake")
        world.home = 0.0, 0.0, -10.0
        world.hearts = 1
        run(world, 0.05)
        self.assertEqual((world.hearts, world.falls), (3, 1))
        self.assertAlmostEqual(world.player.z, -10.0, places=1)

    def test_falling_costs_a_heart_and_leads_back(self):
        world = meadow()
        world.player.x = 30.0
        run(world, 1.5)
        self.assertEqual(world.hearts, 2)
        self.assertLess(abs(world.player.x), 6)

    def test_hunters_stay_in_their_place(self):
        world, foe = self._foe("boar")
        world.player.z = -14.0
        run(world, 3.0)
        self.assertLessEqual(foe.z, -17)

    def test_bananas_heal(self):
        world = meadow()
        world.hearts = 1
        for i in range(world.HEART):
            world.stage.pickups.append(Pickup("banana", 0, 0.5, -20))
        run(world, 0.1)
        self.assertEqual((world.bananas, world.hearts), (25, 2))

    def test_jets_warn_first(self):
        jet = Hazard("jet", 0, 0, 0)
        levels = [jet.level(i * 0.01) for i in range(280)]
        first = next(i for i, v in enumerate(levels) if v > 0.3)
        self.assertGreater(sum(0 < v < 0.3 for v in levels[:first]), 30)

    def test_the_hunter_catches_whoever_waits(self):
        for d in DIFFICULTIES:
            world = World(build("jungle-3"), d)
            chaser = world.stage.chaser
            world.player.z = chaser.start - 2
            run(world, 4.0)
            self.assertIn("caught", kinds(world))
            self.assertGreaterEqual(world.falls, 1)

    def test_nobody_hurts_the_demo(self):
        world = World(build("jungle-3"), is_god=True)
        world.player.z = world.stage.chaser.start - 2
        run(world, 4.0)
        self.assertEqual((world.falls, world.hearts), (0, 3))


class ScoreTest(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self.addCleanup(self._folder.cleanup)
        self.path = Path(self._folder.name) / "scores.json"

    def _world(self, golds: tuple[int, ...], seconds: float, bananas: int) -> World:
        world = World(build("cave-1"))
        for i, p in enumerate(p for p in world.stage.pickups if p.kind == "gold"):
            p.is_taken = i in golds
        world.clock, world.bananas = seconds, bananas
        return world

    def test_keeps_the_best_of_everything(self):
        book = ScoreBook(self.path)
        self.assertFalse(book.submit(self._world((0,), 80, 50)))
        self.assertEqual(book.stars(build("cave-1")), 1)
        self.assertTrue(book.submit(self._world((1, 2), 40, 20)))
        again = ScoreBook(self.path)
        self.assertEqual(again.best["cave-1"], {"bananas": 50, "golds": [0, 1, 2], "time": 40.0})
        self.assertEqual(again.stars(build("cave-1")), 3)

    def test_stages_open_one_after_the_other(self):
        book = ScoreBook()
        self.assertEqual([k for k in KEYS if book.is_open(k)], [k for k in KEYS if k.endswith("1")])
        book.submit(self._world((), 80, 5))
        self.assertTrue(book.is_open("cave-2"))
        self.assertFalse(book.is_open("cave-3"))

    def test_a_broken_file_is_kept(self):
        for text in ("{", "[]", json.dumps({"best": {"cave-1": 3}, "level": 1})):
            self.path.write_text(text, "utf8")
            book = ScoreBook(self.path)
            self.assertEqual(book.best, {})
            book.save()
            self.assertEqual(self.path.with_name("scores-old.json").read_text("utf8"), text)


if __name__ == "__main__":
    unittest.main()
