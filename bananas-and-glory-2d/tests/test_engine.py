"""Physics, rules, levels and the solver, without pictures."""
import re
import unittest
from pathlib import Path

from engine.critic import WRONG, judge
from engine.level import ANIMALS, LevelError, keys, load, parse
from engine.runner import STEP, Controls, Runner
from engine.solver import solve
from engine.world import Foe, World

PATTERNS = Path(__file__).resolve().parents[2] / ".claude/skills/design-level/references/patterns.md"


def level(*rows: str, head: str = "name: test"):
    return parse(head + "\n---\n" + "\n".join(rows))


FLOOR = "#" * 40


def run(world: World, seconds: float, **wants) -> list[str]:
    c, told = Controls(**wants), []
    for _ in range(round(seconds / STEP)):
        world.step(c)
        c.jump = c.spin = False
        told += [e.kind for e in world.events]
        world.events.clear()
    return told


class LevelTest(unittest.TestCase):
    def test_sections_are_joined_at_the_bottom(self):
        a = parse("name: x\n--- one\n.P.\n###\n--- two\n.b\n..\n.F\n##")
        self.assertEqual((a.width, a.height, a.lines), (5, 4, ["....b", ".....", ".P..F", "#####"]))
        self.assertEqual([a.section(c) for c in (0, 2, 3)], ["one", "one", "two"])

    def test_rock_fills_up_to_the_roof(self):
        a = parse("name: x\nroof: 1\n--- one\nP..\n###\n--- two\n...\n...\n.F.\n###")
        self.assertEqual(a.lines, ["######", "###...", "###...", "P...F.", "######"])

    def test_mistakes_are_explained(self):
        for rows, words in ((("P..",), "goal"), (("P?F",), "'?'"), (("P1F",), "sign 1"), (("PmF",), "track"), (("PPF",), "exactly one start")):
            with self.assertRaisesRegex(LevelError, words.replace("?", r"\?")):
                level(*rows)

    def test_rafts(self):
        t = level("P.F", "###", "m-----").tracks[0]
        self.assertEqual((t.ax, t.bx, t.ay), (1, 5, 1))
        t = level("P.F", "###", ":..", ":..", "m..").tracks[0]
        self.assertEqual((t.ay, t.by), (1, 3))


class RunnerTest(unittest.TestCase):
    def test_how_far_and_how_high(self):
        """The drawing board of every level. Who changes these numbers has to look at all levels again."""
        world = World(level("P" + "." * 38 + "F", FLOOR))
        run(world, 0.5, x=1)
        x, top = world.runner.x, 0.0
        world.step(Controls(x=1, jump=True, holds=True))
        while not world.runner.ground:
            world.step(Controls(x=1, holds=True))
            top = max(top, world.runner.y - 1)
        self.assertAlmostEqual(world.runner.x - x, 5.8, delta=0.2)
        self.assertAlmostEqual(top, 3.1, delta=0.1)

    def test_letting_go_makes_a_small_jump(self):
        world = World(level("P.....F", FLOOR))
        run(world, 0.1)
        world.step(Controls(jump=True))
        top = 0.0
        for _ in range(60):
            world.step(Controls())
            top = max(top, world.runner.y - 1)
        self.assertLess(top, 1.8)

    def test_jumps_up_through_a_ledge(self):
        world = World(level("......", "......", "..==..", "..P..F", FLOOR))
        run(world, 0.1)
        run(world, 1.0, jump=True, holds=True)
        self.assertEqual(world.runner.y, 3)

    def test_walls_and_ceilings(self):
        world = World(level("#####", "...#.", "P..#F", FLOOR))
        run(world, 1.0, x=1)
        self.assertAlmostEqual(world.runner.x, 3 - Runner.HALF, places=2)
        run(world, 0.1, jump=True, holds=True)
        self.assertLess(world.runner.y + Runner.HIGH, 3.001)

    def test_a_raft_carries(self):
        world = World(level("P........F", "m--------", "..........", "##########"))
        for _ in range(400):
            world.step(Controls())
            self.assertIsNotNone(world.runner.raft)
        self.assertGreater(abs(world.rafts[0].x - 1), 0.1)
        self.assertAlmostEqual(world.runner.x - world.rafts[0].x, -0.5, places=3)

    def test_climbs(self):
        world = World(level("......", "..|...", "..|...", "..|...", "..P..F", FLOOR))
        world.runner.y += 1
        told = run(world, 1.5, up=1)
        self.assertIn("grab", told)
        self.assertTrue(world.runner.climbs)
        self.assertGreater(world.runner.y, 3)

    def test_spring(self):
        world = World(level(*["......"] * 9, "P.o..F", FLOOR))
        run(world, 0.1)
        self.assertIn("spring", run(world, 0.6, x=0.8))


class WorldTest(unittest.TestCase):
    def test_crumbling_ground(self):
        world = World(level("P....F", "%%####", "......", "......", "######"))
        self.assertIn("crack", run(world, 0.2))
        run(world, 0.8)
        self.assertEqual(world.runner.y, 1)
        self.assertEqual(world.cell(0, 3), 0)
        run(world, 3)
        self.assertEqual(world.cell(0, 3), 3)

    def test_water_costs_a_heart_and_leads_back(self):
        world = World(level("P......F", "###..###", "###..###", "###~~###"))
        while world.hearts == 3 and world.time < 5:
            world.step(Controls(x=1))
        self.assertEqual(world.hearts, 2)
        self.assertLess(world.runner.x, 3)

    def test_animals(self):
        for kind in ANIMALS:
            rows = f"P...{kind}.......F", FLOOR
            if kind in "ftw":                     # they need air below
                rows = f"....{kind}", "", "", "P...........F", FLOOR
            world = World(level(*rows))
            world.step(Controls())
            foe = world.foes[0]
            world.runner.put(foe.x, foe.y + 1.0)
            world.runner.vy = -8.0
            self.assertIn("hurt" if kind in Foe.SHARP else "beat", run(world, 0.5), kind)
            world = World(level(*rows))
            world.step(Controls())
            world.runner.put(world.foes[0].x - 0.5, max(1, world.foes[0].y))
            self.assertIn("hurt", run(world, 0.5), kind)
            world = World(level(*rows))
            world.step(Controls())
            world.runner.put(world.foes[0].x - 1.2, max(1, world.foes[0].y))
            self.assertIn("beat", run(world, 0.3, spin=True), kind)

    def test_the_spider(self):
        for rows, wanted in ((8, 3), (4, 2)):
            head = ["#" * 22, "..........w..........."] + ["." * 22] * (rows - 2) + ["P....................F", "#" * 22]
            world = World(level(*head))
            for _ in range(200):
                world.step(Controls(x=1))
            self.assertEqual(world.hearts, wanted)           # high: one can run through; low: one has to wait
        world = World(level(*head))
        world.runner.put(7.5, 1)
        for _ in range(60):
            world.step(Controls())
        self.assertLess(world.foes[0].y, 1.3)
        for _ in range(200):
            world.runner.put(1, 1)
            world.step(Controls())
        self.assertEqual(world.foes[0].y, world.foes[0].home[1])

    def test_the_last_heart(self):
        world = World(level("P.C..^...F", FLOOR))
        run(world, 0.5, x=1)
        world.hearts = 1
        self.assertIn("lost", run(world, 1.0, x=1))
        self.assertEqual(world.hearts, 3)


class SolverTest(unittest.TestCase):
    def _gap(self, wide: int) -> bool:
        return solve(level("P...." + "." * wide + "....F", *["#####" + "." * wide + "#####"] * 2)).is_solved

    def test_gaps(self):
        self.assertEqual([self._gap(w) for w in (4, 9, 13)], [True, True, False])

    def test_walls(self):
        for high, is_solved in ((4, True), (7, False)):
            rows = ["." * 12] * 8 + ["......#....."] * (high - 1) + ["P.....#....F", "############"]
            self.assertEqual(solve(level(*rows)).is_solved, is_solved, high)

    def test_finds_pits_without_a_way_out(self):
        rows = ["P....." + "...." + ".....F"] + ["######" + "...." + "######"] * 8 + ["################"]
        report, notes = judge(level(*rows))
        self.assertTrue(report.stuck)
        self.assertTrue(any("no way back" in n.text for n in notes))

    def test_falls_through_crumbling_ground(self):
        cellar = lambda roof: solve(level("P.........F", f"###{roof}###", "###.....###", "###..G..###", "###########"))
        self.assertEqual(cellar("=====").missed("G")[0].kind, "G")
        self.assertEqual(cellar("%%%%%").missed("G"), [])
        self.assertTrue(cellar("%%%%%").stuck)       # the roof grows back, and there is no way out
        self.assertFalse(cellar("%%%==").stuck)

    def test_uses_rafts_and_vines(self):
        self.assertTrue(solve(level("P......................F", "####..m-----------..####", "####................####")).is_solved)
        rows = ["..|........F", *["..|...######"] * 7, "P.....######", "############"]
        self.assertTrue(solve(level(*rows)).is_solved)


class PatternsTest(unittest.TestCase):
    """The building blocks in the skill have to work, or everybody who uses them builds on sand."""

    def test_they_can_be_crossed(self):
        text = PATTERNS.read_text(encoding="utf8")
        blocks = re.findall(r"\*\*(.+?)\.\*\*.*?```\n(.*?)```", text, re.S)
        self.assertGreater(len(blocks), 5)
        for name, body in blocks:
            with self.subTest(name):
                rows = body.split()
                wide = max(map(len, rows))
                rows = ["." * wide] * 3 + [row.ljust(wide, ".").replace("P", ".").replace("F", ".") for row in rows]
                whole = lambda row: not set(row) - set("#~")
                floor = next(r for r in range(len(rows)) if all(map(whole, rows[r:])))
                # a bank on each side: at the height of the ground there, or of the floor
                def bank(side: int, sign: str) -> list[str]:
                    top = next((r for r in range(3, len(rows)) if rows[r][side] == "#"), floor)
                    top = floor if name == "The chimney" and side == 0 else top
                    return ["." * 5 if r < top - 1 else f"..{sign}.." if r == top - 1 else "#" * 5 for r in range(len(rows))]
                joined = level(*(a + b + c for a, b, c in zip(bank(0, "P"), rows, bank(-1, "F"))))
                report = solve(joined)
                self.assertTrue(report.is_solved)
                self.assertEqual(report.missed("bG"), [])
                self.assertFalse(report.stuck)


class OurLevelsTest(unittest.TestCase):
    def test_nothing_is_wrong_with_them(self):
        for key in keys():
            with self.subTest(key):
                _, notes = judge(load(key))
                self.assertEqual([n.text for n in notes if n.weight == WRONG], [])


if __name__ == "__main__":
    unittest.main()
