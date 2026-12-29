import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from pygame import Vector3

from brawl.app import Application
from brawl.controls import ALONE, Keys, Player
from brawl.fight import BRUNO, MARA, MOVES, NILO, REN, SKILLS, STYLES, VERA, WEN, CallEvent, Command, Computer, GrabEvent, HitEvent, Level, Match, Phase, Rules, State
from brawl import announcer, speech
from brawl.places import PLACES, TEMPLE
from brawl.fight import poses
from brawl.fight.computer import presses
from brawl.fight.training import FrameMeter, InputLog
from brawl.fight.match import NOTHING
from brawl.fight.skeleton import Body
from brawl.view.figure import colors_of
from brawl import story
from brawl.ladder import LAST, Ladder
from brawl.scenes import (BestScene, ContinueScene, FightScene, FinaleScene, LadderFight, LadderScene, MovesScene, NameScene, PauseScene, QuarrelScene, ResultScene, SelectScene,
                          TitleScene)
from brawl.scores import ScoreBook

P, K, G, PG = Command(punch=True), Command(kick=True), Command(guard=True), Command(punch=True, guard=True)
LOW, LOW_GUARD = Command(y=-1), Command(y=-1, guard=True)
INPUTS = {
    "jab": [P], "straight": [P, *[NOTHING] * 4, P], "hook": [P, *[NOTHING] * 4, P, *[NOTHING] * 13, P], "kick2": [P, *[NOTHING] * 4, K], "kick": [K],
    "elbow": [Command(x=1, punch=True)], "side": [Command(x=1, kick=True)], "low_punch": [LOW, Command(y=-1, punch=True)], "sweep": [LOW, Command(y=-1, kick=True)],
    "upper": [LOW, LOW, Command(x=1, punch=True)], "throw": [PG], "air_kick": [*[Command(y=1)] * 14, K], "air_punch": [*[Command(y=1)] * 14, P]}


INPUTS |= {"reverse": [Command(x=1, punch=True), *[NOTHING] * 5, P], "palm": [Command(x=1, y=-1), Command(x=1, y=-1, punch=True)], "backfist": [Command(x=1, y=-1, punch=True), *[NOTHING] * 5, P],
           "snap": [Command(x=1, y=-1, kick=True)], "snap2": [Command(x=1, y=-1, kick=True), *[NOTHING] * 5, K]}
F = Command(x=1)
TWICE = [F, F, NOTHING, F, F]
INPUTS |= {"lunge": [*TWICE, Command(x=1, punch=True)], "leap": [*TWICE, Command(x=1, kick=True)]}
MARA_INPUTS = {
    "m_jab": [P], "m_cross": [P, *[NOTHING] * 4, P], "m_high": [P, *[NOTHING] * 4, K], "m_kick": [K], "m_spin": [K, *[NOTHING] * 5, K], "m_elbow": [Command(x=1, punch=True)],
    "m_axe": [Command(x=1, kick=True)], "m_low": [LOW, Command(y=-1, kick=True)], "m_knee": INPUTS["upper"], "m_clinch": [PG], "m_body": INPUTS["palm"], "m_over": INPUTS["backfist"],
    "m_mid": INPUTS["snap"], "m_push": [P, *[NOTHING] * 4, Command(x=1, kick=True)], "m_super": INPUTS["lunge"], "m_flyknee": INPUTS["leap"]}
BRUNO_INPUTS = {
    "b_chop": [P], "b_chop2": [P, *[NOTHING] * 4, P], "b_head": [P, *[NOTHING] * 4, P, *[NOTHING] * 16, P], "b_boot": [K], "b_charge": [Command(x=1, punch=True)],
    "b_drop": [Command(x=1, kick=True)], "b_lariat": INPUTS["upper"], "b_suplex": [PG], "b_swing": [Command(x=1, punch=True, guard=True)],
    "b_gut": INPUTS["palm"], "b_hammer": INPUTS["backfist"], "b_knee": INPUTS["snap"], "b_rush": INPUTS["lunge"], "b_runboot": INPUTS["leap"]}


def practice(distance: float = 1.15, style=REN, other=REN) -> Match:
    match = Match((style, other), rules=Rules(is_practice=True))
    for fighter, sign in zip(match.fighters, (-1, 1)):
        fighter.reset(Vector3(sign * distance / 2, 0, 0), Vector3(-sign, 0, 0))
    return match


def play(match: Match, commands, other=NOTHING, frames: int = 60) -> list:
    """The first one follows the list, then waits. Returns everything that happened."""
    events = []
    for i in range(frames):
        match.update(commands[i] if i < len(commands) else commands[-1] if commands and commands[-1] in (LOW,) else NOTHING, other(i) if callable(other) else other)
        events += match.events
        match.events.clear()
    return events


def hits(events) -> list:
    return [e for e in events if isinstance(e, HitEvent) and e.by == 0]



def as_listed(style) -> dict:
    """What to press for each move, taken from the list of moves."""
    found = {}
    for title, rows in style.sections:
        for notation, moves in rows:
            if title == "Throws":
                found[moves[-1].key] = [Command(x=int(notation.startswith("f")), punch=True, guard=True)]
            elif "," not in notation:
                found.setdefault(moves[-1].key, [command for frames, command in presses(notation) for _ in range(frames)])
    return found


EVERY = (REN, INPUTS), (MARA, MARA_INPUTS), (BRUNO, BRUNO_INPUTS), *((style, as_listed(style)) for style in (VERA, NILO, WEN))


class BodyTest(unittest.TestCase):
    def test_limbs_keep_their_length(self) -> None:
        for name, pose in vars(poses).items():
            if isinstance(pose, tuple) and len(pose) == 29:
                j = Body(pose, Vector3(), Vector3(1, 0, 0)).joints
                for side in ("left", "right"):
                    self.assertAlmostEqual((j[f"{side} shoulder"] - j[f"{side} elbow"]).length(), 0.30, 3, name)
                    self.assertLess((j[f"{side} elbow"] - j[f"{side} hand"]).length(), 0.36, name)
                self.assertGreater(min(p.y for p in j.values()), -0.06, name)

    def test_left_is_left(self) -> None:
        j = Body(poses.READY, Vector3(), Vector3(1, 0, 0)).joints
        self.assertLess(j["left shoulder"].z, j["right shoulder"].z)


class MoveTest(unittest.TestCase):
    def test_every_move_comes_out_and_hits(self) -> None:
        for style, key, inputs in ((s, k, i) for s, every in EVERY for k, i in every.items()):
            with self.subTest(key):
                match = practice(0.95 if MOVES[key].level is Level.THROW else 1.2, style, STYLES[len(key) % 3])
                done = []
                for i in range(90):
                    match.update(inputs[i] if i < len(inputs) else NOTHING)
                    if match.fighters[0].move:
                        done.append(match.fighters[0].move.key)
                self.assertIn(key, done)
                self.assertTrue(any(isinstance(e, GrabEvent if MOVES[key].level is Level.THROW else HitEvent) for e in match.events))

    def test_after_every_move_the_fighter_stands_as_before(self) -> None:
        for style, every in EVERY:
            for key, inputs in every.items():
                with self.subTest(key):
                    match = practice(4, style)
                    before = Vector3()
                    for i in range(170):
                        match.update(inputs[i] if i < len(inputs) else NOTHING)
                        hip = match.fighters[0].body.joints["hip"]
                        self.assertLess((hip - before).length() if i else 0, 0.16)      # no jumps
                        before = hip
                    for value, goal in zip(match.fighters[0].pose, style.stance):
                        self.assertAlmostEqual(value, goal, delta=0.6)

    def test_nothing_goes_through_a_body(self) -> None:
        for style, key, inputs in ((REN, "side", INPUTS["side"]), (REN, "kick", INPUTS["kick"]), (BRUNO, "b_boot", [K]), (MARA, "m_axe", MARA_INPUTS["m_axe"])):
            for distance in (0.8, 1.0, 1.25):
                with self.subTest(key, distance=distance):
                    match = practice(distance, style)
                    deep = []
                    for i in range(60):
                        match.update(inputs[i] if i < len(inputs) else NOTHING)
                        if match.freeze and match.freeze < 5:
                            a, b = (f.body.joints for f in match.fighters)
                            deep.append(a[MOVES[key].tip].x - max(b["hip"].x, b["neck"].x))
                    self.assertTrue(deep)
                    self.assertLess(max(deep), 0.12)

    def test_stamp_hits_who_lies_there(self) -> None:
        match = practice(1.2)
        play(match, INPUTS["sweep"], frames=1)
        match.fighters[1].enter(State.DOWN, 90)
        match.fighters[1].pose = poses.LYING
        events = play(match, [LOW, Command(y=-1, punch=True)], frames=50)
        self.assertEqual([e.damage for e in hits(events)], [MOVES["stamp"].damage])

    def test_high_goes_over_a_crouching_one(self) -> None:
        for key in ("jab", "kick"):
            match = practice()
            play(match, [], LOW, 20)
            self.assertFalse(hits(play(match, INPUTS[key], LOW, 40)), key)

    def test_guards(self) -> None:
        for key in ("jab", "kick", "elbow", "side", "low_punch", "sweep"):
            for guard, wrong in ((G, Level.LOW), (LOW_GUARD, Level.MID)):
                with self.subTest(key, guard=guard):
                    match = practice()
                    play(match, [], guard, 20)
                    found = hits(play(match, INPUTS[key], guard, 45))
                    if MOVES[key].level is Level.HIGH and guard is LOW_GUARD:
                        self.assertFalse(found)
                    else:
                        self.assertEqual([e.is_guarded for e in found], [MOVES[key].level is not wrong])

    def test_combination_cannot_be_guarded_in_between(self) -> None:
        for second in (P, K):
            match = practice(1.0)
            found = hits(play(match, [P, *[NOTHING] * 6, P, *[NOTHING] * 12, second], lambda i: G if i > 14 else NOTHING, 90))
            self.assertEqual([e.is_guarded for e in found], [False] * 3)

    def test_juggle_hurts_less(self) -> None:
        match = practice(1.1)
        found = hits(play(match, [*INPUTS["upper"], *[NOTHING] * 52, P], frames=110))
        self.assertGreaterEqual(len(found), 2)
        self.assertLess(found[1].damage, MOVES["jab"].damage)

    def test_counter(self) -> None:
        match = practice(1.1)
        found = hits(play(match, [P], lambda i: K if i < 3 else NOTHING, 30))
        self.assertTrue(found[0].is_counter)
        self.assertGreater(found[0].damage, MOVES["jab"].damage)

    def test_both_hit_at_once(self) -> None:
        match = practice(1.1)
        events = play(match, [P], lambda i: P if i == 0 else NOTHING, 30)
        self.assertEqual(sorted(e.by for e in events if isinstance(e, HitEvent)), [0, 1])

    def test_every_blow_works_up_close(self) -> None:
        for style, every in EVERY:
            for key, inputs in every.items():
                for distance in (0.65, 0.8, 0.95, 1.1):
                    with self.subTest(key, distance=distance):
                        match = practice(distance, style)
                        for i in range(80):
                            match.update(inputs[i] if i < len(inputs) else NOTHING)
                        self.assertTrue(any(isinstance(e, (GrabEvent, HitEvent)) for e in match.events))

    def test_who_steps_aside_is_not_hit(self) -> None:
        for y in (1, -1):
            match = practice(1.45)
            found = hits(play(match, [*[NOTHING] * 8, Command(x=1, kick=True)], lambda i: Command(y=y) if i < 4 else NOTHING, 45))
            self.assertFalse(found)

    def test_buttons_in_the_freeze_count(self) -> None:
        match = practice(1.0)
        match.update(P)
        while not match.freeze:
            match.update()
        match.update(P)
        for _ in range(20):
            match.update()
        self.assertGreaterEqual(len(hits(match.events)), 2)


class RingTest(unittest.TestCase):
    def test_the_edge_is_where_the_ring_of_the_place_ends(self) -> None:
        for place in PLACES:
            with self.subTest(place.name):
                match = Match((REN, BRUNO), Rules(is_practice=True), place)
                a, b = match.fighters
                b.place, a.place = Vector3(place.ring - 0.15, 0, 0), Vector3(place.ring - 1.3, 0, 0)
                a.way, b.way = Vector3(1, 0, 0), Vector3(-1, 0, 0)
                out = False
                for i in range(120):
                    match.update(Command(x=1, kick=i < 3))
                    out = out or b.is_out
                self.assertTrue(out)
                self.assertLess(a.place.x, place.ring)

    def test_a_full_turn_leaves_no_trace(self) -> None:
        """Between two frames of a flip the body never spins back."""
        for key in ("n_flip", "n_roll", "n_wheel", "n_armada"):
            with self.subTest(key):
                match = practice(4, NILO)
                for command in [*as_listed(NILO)[key], *[NOTHING] * 110]:
                    match.update(command)
                    old, new = match.fighters[0].before[0], match.fighters[0].pose
                    for name in ("yaw", "pitch"):
                        self.assertLess(abs(old[poses.PLACES[name]][0] - new[poses.PLACES[name]][0]), 60)


class NeckTest(unittest.TestCase):
    def test_the_head_never_faces_away_from_the_chest(self) -> None:
        for style in STYLES:
            for key, commands in as_listed(style).items():
                with self.subTest(style.name, move=key):
                    match, worst = practice(1.4, style), 0.0
                    for command in [*commands, *[NOTHING] * 100]:
                        match.update(command)
                        for fighter in match.fighters:
                            bones = {bone.part: bone for bone in fighter.body.bones}
                            worst = max(worst, bones["head"].forward.angle_to(bones["chest"].forward))
                    self.assertLess(worst, 90)


class TrainingTest(unittest.TestCase):
    @staticmethod
    def measured(inputs, style=REN, guard=NOTHING, distance: float = 1.1) -> FrameMeter:
        match, meter = practice(distance, style), FrameMeter()
        play(match, [], guard, 20)
        for i in range(150):
            match.update(inputs[i] if i < len(inputs) else NOTHING, guard)
            meter.update(match, match.events)
            match.events.clear()
        return meter

    def test_measured_advantage_is_the_listed_one(self) -> None:
        for style, every in EVERY:
            for key, inputs in every.items():
                move = MOVES[key]
                if key.startswith("air_") or move.level is Level.THROW or len({move.key for move in style.moves if key in move.follow.values()}):
                    continue
                with self.subTest(key):
                    meter = self.measured(inputs, style, Command(guard=True, y=-1 if move.level is Level.LOW else 0))
                    self.assertEqual((meter.move.key, meter.outcome, meter.damage), (key, "guarded", 0))
                    self.assertEqual(meter.advantage, move.guard_frames)
                    meter = self.measured(inputs, style)
                    self.assertEqual((meter.outcome, meter.damage), ("hit", move.damage))
                    if move.falls:
                        self.assertTrue(meter.is_down)
                    else:
                        self.assertEqual(meter.advantage, move.on_hit)

    def test_bars_show_the_frames_of_the_move(self) -> None:
        bar = self.measured([K], distance=3).bars[0]
        kick = MOVES["kick"]
        self.assertEqual([bar.count(kind) for kind in ("startup", "active", "recovery")], [kick.startup, kick.active, kick.recovery])

    def test_miss_and_throw(self) -> None:
        self.assertEqual(self.measured([K], distance=3).outcome, "missed")
        meter = self.measured([PG], distance=0.9)
        self.assertEqual((meter.outcome, meter.damage, meter.is_down), ("hit", 34, True))

    def test_log_of_buttons(self) -> None:
        log = InputLog()
        for command, facing in ((NOTHING, 1), (F, 1), (F, 1), (Command(x=1, punch=True, guard=True), -1)):
            log.update(command, facing)
        self.assertEqual([tuple(e) for e in log.entries], [(0, 0, "", 1), (1, 0, "", 2), (-1, 0, "PG", 1)])


class ListTest(unittest.TestCase):
    def test_everything_in_the_list_works_as_written(self) -> None:
        """Press what the list says, and see whether these moves come in this order."""
        for style in STYLES:
            for title, rows in style.sections:
                for notation, moves in rows:
                    if "," in notation or title == "Throws":
                        continue
                    with self.subTest(style.name, notation=notation):
                        match, seen = practice(1.1, style), []
                        steps = [command for frames, command in presses(notation) for _ in range(frames)]
                        for i in range(130):
                            match.update(steps[i] if i < len(steps) else NOTHING)
                            move = match.fighters[0].move
                            if move and move not in seen:
                                seen.append(move)
                        self.assertEqual([m.key for m in seen], [m.key for m in moves])

    def test_sections(self) -> None:
        for style in STYLES:
            sections = dict(style.sections)
            self.assertEqual(list(sections), ["Normal moves", "Unique moves", "Special moves", "Combos", "Throws"])
            self.assertTrue(all(">" not in key for key, _ in sections["Normal moves"]))
            self.assertTrue(all(key.startswith("d/f") for key, _ in sections["Unique moves"]))
            self.assertTrue(all(len(moves) > 1 for _, moves in sections["Combos"]))
        self.assertIn("P > f+K > K", [key for key, _ in dict(MARA.sections)["Combos"]])
        self.assertIn("d/f+P > P", [key for key, _ in dict(MARA.sections)["Unique moves"]])


class SpeechTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "the voice comes from Windows")
    def test_crash_of_the_speech_engine_only_costs_time(self) -> None:
        """The first helper dies at once; the lines come from the second."""
        starts = []

        def start(folder, rate, texts):
            starts.append(dict(texts))
            if len(starts) == 1:
                return subprocess.Popen([sys.executable, "-c", "import os; os._exit(127)"])
            return speech.start_helper(folder, rate, texts)

        pygame.mixer.init(22050, -16, 2)
        with mock.patch.object(announcer, "start_helper", start):
            voice = announcer.Announcer(True)
            end = time.monotonic() + 40
            while voice.works and not all(voice.is_ready(text) for text in announcer.ALWAYS) and time.monotonic() < end:
                time.sleep(0.05)
        self.assertTrue(all(voice.is_ready(text) for text in announcer.ALWAYS))
        self.assertGreaterEqual(len(starts), 2)
        voice.close()
        self.assertFalse(voice._thread.is_alive())


class ShortVisitTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "the voice comes from Windows")
    def test_closing_at_once_leaves_nothing_behind(self) -> None:
        pygame.mixer.init(22050, -16, 2)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(tempfile, "tempdir", folder):
            for wait in (0.1, 0.3, 0.5):
                voice = announcer.Announcer(True)
                time.sleep(wait)
                voice.close()
                self.assertFalse(voice._thread.is_alive())
                self.assertEqual(list(Path(folder).iterdir()), [])


class ThrowTest(unittest.TestCase):
    def test_throw_beats_guard(self) -> None:
        match = practice(0.9)
        play(match, [PG], G, 96)
        a, b = match.fighters
        self.assertLessEqual(b.health, b.HEALTH - 30)
        self.assertIs(b.state, State.DOWN)
        self.assertLess(b.place.x, a.place.x)      # landed on the other side
        play(match, [], frames=120)
        self.assertIs(b.state, State.FREE)
        self.assertGreater(b.way.dot((a.place - b.place).normalize()), 0.98)

    def test_crouching_escapes(self) -> None:
        match = practice(0.9)
        play(match, [], LOW, 20)
        self.assertFalse(any(isinstance(e, GrabEvent) for e in play(match, [PG], LOW, 40)))

    def test_breaking_free(self) -> None:
        match = practice(0.9)
        events = play(match, [PG], lambda i: PG if i in (13, 14) else NOTHING, 60)
        self.assertEqual([e.is_escaped for e in events if isinstance(e, GrabEvent)], [False, True])
        self.assertEqual(match.fighters[1].health, 200)

    def test_clinch_hits_twice(self) -> None:
        match = practice(0.9, MARA)
        events = play(match, [PG], frames=70)
        self.assertEqual([e.damage for e in hits(events)], [12, 18])
        self.assertIn(match.fighters[1].state, (State.AIR, State.DOWN))

    def test_giant_swing_throws_far(self) -> None:
        match = practice(0.9, BRUNO)
        play(match, BRUNO_INPUTS["b_swing"], frames=190)
        a, b = match.fighters
        self.assertLessEqual(b.health, 200 - MOVES["b_swing"].damage)
        self.assertGreater((b.place - a.place).length(), 3)
        self.assertGreater(b.place.x, a.place.x)

    def test_giant_swing_out_of_the_ring(self) -> None:
        match = MatchTest.started((BRUNO, REN))
        a, b = match.fighters
        a.place, b.place = Vector3(TEMPLE.ring - 2.2, 0, 0), Vector3(TEMPLE.ring - 1.3, 0, 0)
        events = play(match, BRUNO_INPUTS["b_swing"], frames=400)
        self.assertEqual([e.key for e in events if isinstance(e, CallEvent)][:1], ["out"])
        self.assertEqual(a.wins, 1)

    def test_punch_first_then_guard(self) -> None:
        match = practice(0.9)
        self.assertTrue(any(isinstance(e, GrabEvent) for e in play(match, [P, Command(), G], frames=40)))


class MatchTest(unittest.TestCase):
    @staticmethod
    def started(styles=(REN, REN)) -> Match:
        match = Match(styles)
        while match.phase is not Phase.FIGHT:
            match.update()
        match.events.clear()
        return match

    def test_nobody_walks_out(self) -> None:
        match = self.started()
        for _ in range(500):
            match.update(Command(x=-1), Command(x=-1))
        for fighter in match.fighters:
            self.assertLess(abs(fighter.place.x), TEMPLE.ring)
            self.assertFalse(fighter.is_out)

    def test_knocked_out_of_the_ring(self) -> None:
        match = self.started()
        a, b = match.fighters
        b.place, a.place = Vector3(TEMPLE.ring - 0.15, 0, 0), Vector3(TEMPLE.ring - 1.3, 0, 0)
        events = play(match, INPUTS["side"], frames=400)
        calls = [e.key for e in events if isinstance(e, CallEvent)]
        self.assertEqual(calls[:2], ["out", "win"])
        self.assertEqual((a.wins, b.wins), (1, 0))

    def test_time_runs_out(self) -> None:
        match = self.started()
        match.fighters[1].health = 150
        match.clock = 5
        events = play(match, [], frames=330)
        self.assertEqual([e.key for e in events if isinstance(e, CallEvent)], ["time", "win", "round", "fight"])
        self.assertEqual(match.fighters[0].wins, 1)
        self.assertEqual(match.fighters[1].health, 200)

    def test_two_rounds_win(self) -> None:
        match = self.started()
        for _ in range(3000):
            if match.phase is Phase.FIGHT:
                match.fighters[1].health = min(5, match.fighters[1].health)
                match.update(Command(x=1, kick=match.time % 30 < 3))
            else:
                match.update()
        self.assertTrue(match.is_over)
        self.assertEqual((match.winner.name, match.fighters[0].wins, match.round), ("Ren", 2, 2))

    def test_draw_gives_no_point(self) -> None:
        match = self.started()
        match.clock = 2
        play(match, [], frames=330)
        self.assertEqual([f.wins for f in match.fighters], [0, 0])
        self.assertEqual(match.round, 2)

    def test_practice_heals(self) -> None:
        match = practice()
        play(match, INPUTS["kick"], frames=300)
        self.assertEqual(match.fighters[1].health, 200)


class ComputerTest(unittest.TestCase):
    def _wins(self, first: int, second: int, seeds: range) -> int:
        won = 0
        for seed in seeds:
            match = Match((STYLES[seed % 3], STYLES[(seed // 3 + seed) % 3]))
            a, b = Computer(SKILLS[first], seed * 2), Computer(SKILLS[second], seed * 2 + 1)
            for _ in range(20000):
                match.update(a.command(*match.fighters), b.command(*match.fighters[::-1]))
                match.events.clear()
                for fighter in match.fighters:
                    self.assertLess(fighter.place.length(), 14)
                    self.assertGreater(fighter.place.y, -0.75)
                if match.is_over:
                    break
            self.assertTrue(match.is_over)
            won += match.winner.index == 0
        return won

    def test_hard_beats_easy(self) -> None:
        self.assertGreaterEqual(self._wins(2, 0, range(10)), 8)

    def test_matches_end(self) -> None:
        self._wins(1, 1, range(8))


class LadderTest(unittest.TestCase):
    def test_everybody_once_and_harder_each_time(self) -> None:
        for style in STYLES:
            for skill in range(3):
                ladder, before = Ladder(style, skill), None
                self.assertEqual({s.key for s in ladder.foes}, {s.key for s in STYLES} - {style.key})
                self.assertEqual(ladder.foes[-1].key, LAST[style.key])
                while not ladder.is_done:
                    now = ladder.computer
                    if before:
                        self.assertLessEqual(now.reaction, before.reaction)
                        self.assertGreater(now.guards, before.guards)
                    before = now
                    ladder.won()

    def test_points(self) -> None:
        ladder, match = Ladder(REN, 1), Match((REN, MARA))
        match.clock = 20 * 60.0
        match.fighters[0].health = 100
        self.assertEqual(ladder.round_won(match).rows, (("Health left", 1500), ("Time left", 1200)))
        match.fighters[0].health, match.fighters[0].wins = 200, 2
        tally = ladder.round_won(match)
        self.assertTrue(tally.is_perfect)
        self.assertEqual(ladder.points, 2700 + 3000 + 1200 + 4500 + 3000)
        ladder.go_on()
        self.assertEqual((ladder.points, ladder.continues), (7200, 1))

    def test_everybody_has_something_to_say(self) -> None:
        keys = [style.key for style in STYLES]
        self.assertEqual(set(story.BEFORE), {(a, b) for a in keys for b in keys if a != b})
        for a, b in story.BEFORE:
            for stage in range(5):
                for is_won in (True, False):
                    self.assertTrue(all(line.text for line in story.after(a, b, is_won, stage)))


class ScoreTest(unittest.TestCase):
    def test_kept_in_a_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            book = ScoreBook(path)
            self.assertFalse(path.exists())
            for points in range(100, 1300, 100):
                entry = book.submit(points, "ren", 3, 1)
            self.assertIsNone(book.submit(50, "ren", 0, 1))
            self.assertIsNone(book.submit(0, "ren", 0, 1))
            book.sign(entry, "ZOE")
            book.crown("ren", 2)
            book.crown("ren", 0)
            again = ScoreBook(path)
            self.assertEqual([e.points for e in again.entries], list(range(1200, 200, -100)))
            self.assertEqual((again.entries[0].name, again.name, again.champions), ("ZOE", "ZOE", {"ren": 2}))

    def test_a_strange_file_is_put_aside(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            path.write_text("something else", "utf8")
            book = ScoreBook(path)
            self.assertEqual(path.read_text("utf8"), "something else")
            book.submit(10, "ren", 0, 0)
            self.assertEqual((Path(folder) / "scores-old.json").read_text("utf8"), "something else")
            self.assertEqual(len(ScoreBook(path).entries), 1)


class LadderScreenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.app = Application()
        self.addCleanup(self.app.audio.announcer.close)

    key, ticks = (lambda self, key, text="": self.app.act(pygame.event.Event(pygame.KEYDOWN, key=key, scancode=0, unicode=text, mod=0))), (lambda self, count: [self.app.tick(1 / 60) for _ in range(count)])

    @property
    def scene(self):
        return self.app.scenes.current

    def start(self) -> LadderScene:
        self.key(pygame.K_RETURN)
        self.key(pygame.K_RETURN)
        self.assertIsInstance(self.scene, LadderScene)
        self.ticks(22)
        return self.scene

    def fight(self, is_won: bool) -> None:
        """From the quarrel before the fight until after the one that follows it."""
        if isinstance(self.scene, QuarrelScene):
            self.talk()
        fight = self.scene
        self.assertIsInstance(fight, LadderFight)
        while self.scene is fight:
            if fight.match.phase is Phase.FIGHT:
                fight.match.fighters[1 if is_won else 0].health = 0
            fight.update(0.05)
        self.talk()

    def talk(self) -> None:
        quarrel = self.scene
        self.assertIsInstance(quarrel, QuarrelScene)
        self.key(pygame.K_RETURN)            # too early: nothing happens
        self.assertIs(self.scene, quarrel)
        self.ticks(1)
        for _ in range(2):
            quarrel.update(0.6)
            self.ticks(1)
            self.key(pygame.K_RETURN)
        if self.scene is quarrel:
            quarrel.update(0.6)
            self.key(pygame.K_RETURN)
        self.assertIsNot(self.scene, quarrel)

    def test_all_the_way(self) -> None:
        ladder = self.start().ladder
        for stage in range(5):
            self.assertIsInstance(self.scene, LadderScene)
            self.assertEqual(ladder.stage, stage)
            self.ticks(20)
            self.key(pygame.K_RETURN)
            if stage == 2:
                self.fight(False)
                self.assertIsInstance(self.scene, ContinueScene)
                self.ticks(32)
                points = ladder.points
                self.key(pygame.K_RETURN)
                self.assertEqual((ladder.points, ladder.continues), (points // 2, 1))
            self.fight(True)
        self.assertIsInstance(self.scene, FinaleScene)
        self.ticks(75)
        self.key(pygame.K_RETURN)
        self.assertIsInstance(self.scene, NameScene)
        for letter in "mia":                 # M is the key for silence elsewhere
            self.key(ord(letter), letter)
        self.assertFalse(self.app.audio._is_muted)
        self.ticks(1)
        self.key(pygame.K_RETURN)
        self.ticks(1)
        self.key(pygame.K_RETURN)
        self.assertIsInstance(self.scene, TitleScene)
        entry = self.app.scores.entries[0]
        self.assertEqual((entry.name, entry.beaten, entry.points, entry.fighter), ("MIA", 5, ladder.points, "ren"))
        self.assertEqual(self.app.scores.champions, {"ren": 1})
        self.scene._idle = 13.0
        self.ticks(1)

    def test_nobody_goes_on(self) -> None:
        self.start()
        self.key(pygame.K_RETURN)
        self.fight(False)
        ask = self.scene
        for _ in range(30):
            ask.update(0.5)
            if self.scene is not ask:
                break
            self.ticks(1)
        self.assertIsInstance(self.scene, TitleScene)       # no points, no name
        self.assertEqual(self.app.scores.entries, [])

    def test_giving_up(self) -> None:
        ladder = self.start().ladder
        self.key(pygame.K_RETURN)
        self.fight(True)
        self.ticks(20)
        self.key(pygame.K_RETURN)
        self.talk()
        self.ticks(3)
        self.key(pygame.K_ESCAPE)
        self.assertIsInstance(self.scene, PauseScene)
        self.assertEqual([entry.text for entry in self.scene.menu.entries], ["Continue", "Moves and keys", "Give up"])
        self.key(pygame.K_UP)
        self.key(pygame.K_RETURN)
        self.assertIsInstance(self.scene, NameScene)
        self.assertEqual(self.app.scores.entries[0].beaten, 1)
        self.key(pygame.K_ESCAPE)
        self.key(pygame.K_ESCAPE)
        self.assertIsInstance(self.scene, TitleScene)
        self.assertTrue(ladder.points)

    def test_back_before_the_first_fight(self) -> None:
        self.start()
        self.key(pygame.K_ESCAPE)
        self.assertIsInstance(self.scene, SelectScene)


class ScreenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.app = Application()
        self.addCleanup(self.app.audio.announcer.close)

    def key(self, key: int, scancode: int = 0) -> None:
        self.app.act(pygame.event.Event(pygame.KEYDOWN, key=key, scancode=scancode, unicode="", mod=0))

    def ticks(self, count: int) -> None:
        for _ in range(count):
            self.app.tick(1 / 60)

    def test_way_through_the_screens(self) -> None:
        scenes = self.app.scenes
        self.ticks(5)
        for downs, kind in ((1, "alone"), (1, "versus"), (1, "practice")):
            for _ in range(downs):
                self.key(pygame.K_DOWN)
            self.key(pygame.K_RETURN)
            self.assertIsInstance(scenes.current, SelectScene)
            self.ticks(2)
            if kind == "versus":
                self.key(0, pygame.KSCAN_D)
                self.key(0, pygame.KSCAN_G)
            else:
                self.key(pygame.K_RIGHT)
                self.key(pygame.K_RETURN)
            self.key(pygame.K_RIGHT)
            self.key(pygame.K_RETURN)
            self.assertTrue(scenes.current.is_placing)
            self.ticks(2)
            self.key(pygame.K_RIGHT)
            self.key(pygame.K_RETURN)
            self.assertIsInstance(scenes.current, FightScene)
            self.assertEqual(scenes.current.styles, (MARA, BRUNO))
            self.assertIs(scenes.current.match.place, PLACES[(PLACES.index(BRUNO.home) + 1) % len(PLACES)])
            self.assertEqual(scenes.current.mode, kind)
            self.ticks(130)
            self.key(pygame.K_ESCAPE)
            self.assertIsInstance(scenes.current, PauseScene)
            self.ticks(2)
            self.key(pygame.K_UP)
            self.key(pygame.K_RETURN)
            self.assertIsInstance(scenes.current, TitleScene)
        self.key(pygame.K_DOWN)
        self.key(pygame.K_RETURN)
        self.ticks(2)
        self.assertIsInstance(scenes.current, BestScene)
        self.key(pygame.K_ESCAPE)
        self.key(pygame.K_DOWN)
        self.key(pygame.K_RETURN)
        self.ticks(2)
        self.assertIsInstance(scenes.current, MovesScene)
        self.key(pygame.K_ESCAPE)

    def test_all_arenas(self) -> None:
        for i, place in enumerate(PLACES):
            with self.subTest(place.name):
                scene = FightScene(self.app, FightScene.PRACTICE, 1, (STYLES[i], STYLES[(i + 1) % len(STYLES)]), place)
                self.app.scenes.push(scene)
                self.key(0, pygame.KSCAN_D)
                self.ticks(12)
                self.app.scenes.pop()
        self.assertEqual({style.home for style in STYLES}, set(PLACES))

    def test_back_from_the_arenas(self) -> None:
        scene = SelectScene(self.app, FightScene.ALONE, 1)
        self.app.scenes.push(scene)
        self.key(pygame.K_RETURN)
        self.key(pygame.K_RETURN)
        self.assertTrue(scene.is_placing)
        self.key(pygame.K_ESCAPE)
        self.assertEqual((scene.is_placing, scene.is_set), (False, [True, False]))
        self.ticks(1)

    def test_displays_of_practice(self) -> None:
        scene = FightScene(self.app, FightScene.PRACTICE)
        self.app.scenes.push(scene)
        before = scene.shown.moves, scene.shown.buttons, scene.shown.frames
        for _ in range(2):
            for key in (pygame.K_F1, pygame.K_F2, pygame.K_F3):
                self.key(key, 0)
                self.app.keys.handle(pygame.event.Event(pygame.KEYDOWN, key=0, scancode=pygame.KSCAN_D))
                self.ticks(12)
        self.assertEqual(before, (scene.shown.moves, scene.shown.buttons, scene.shown.frames))
        self.assertEqual(scene._meter.move.key, "kick")
        self.key(pygame.K_ESCAPE)
        self.key(pygame.K_DOWN)
        self.key(pygame.K_DOWN)
        self.key(pygame.K_RIGHT)
        self.assertNotEqual(scene.shown.moves, before[0])
        self.key(pygame.K_LEFT)
        self.ticks(1)

    def test_result_and_again(self) -> None:
        scene = FightScene(self.app)
        self.app.scenes.push(scene)
        scene.match.fighters[0].wins = 1
        while scene.match.phase is not Phase.FIGHT:
            self.ticks(1)
        scene.match.fighters[1].health = 0
        for _ in range(600):
            self.ticks(1)
            if isinstance(self.app.scenes.current, ResultScene):
                break
        self.assertIsInstance(self.app.scenes.current, ResultScene)
        self.ticks(2)
        self.key(pygame.K_RETURN)
        self.assertIs(self.app.scenes.current, scene)
        self.assertEqual([f.wins for f in scene.match.fighters], [0, 0])

    def test_keys_follow_the_screen(self) -> None:
        keys, match, eye = Keys(), practice(), FightScene(self.app, FightScene.PRACTICE).bout.world.camera.eye
        player = Player(keys, ALONE, self.app.pads, None)
        keys.handle(pygame.event.Event(pygame.KEYDOWN, key=0, scancode=pygame.KSCAN_RIGHT))
        self.assertEqual([player.command(f, eye).x for f in match.fighters], [1, -1])
        keys.handle(pygame.event.Event(pygame.KEYUP, key=0, scancode=pygame.KSCAN_RIGHT))
        self.assertEqual(player.command(match.fighters[0], eye).x, 1)      # a short tap is not lost
        keys.looked()
        self.assertEqual(player.command(match.fighters[0], eye), Command(near=player.command(match.fighters[0], eye).near))

    def test_step_goes_where_the_key_points(self) -> None:
        for y in (1, -1):
            match, eye = practice(1.5), FightScene(self.app, FightScene.PRACTICE).bout.world.camera.eye
            for fighter in match.fighters:
                near = 1 if fighter.way.cross(Vector3(0, 1, 0)).dot(eye.forward) < 0 else -1
                fighter.reset(fighter.place, fighter.way)
                before = Vector3(fighter.place)
                for i in range(26):
                    fighter.update(Command(y=y if i < 3 else 0, near=near), match.other(fighter))
                self.assertGreater((fighter.place - before).dot(eye.forward) * y, 0.4)

    def test_lists_are_complete(self) -> None:
        self.assertEqual({move.key for style in STYLES for move in style.moves}, set(MOVES))
        for style in STYLES:
            self.assertEqual(len(style.moves), len({move.key for move in style.moves}))

    def test_twins_wear_different_colors(self) -> None:
        for a in STYLES:
            for b in STYLES:
                self.assertNotEqual(*colors_of((a, b)))


if __name__ == "__main__":
    unittest.main()
