"""The opponent when nobody else is there. It sees what a player sees, and it sees it late."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from random import Random

from .fighter import Command, Fighter, State
from .moves import MOVES, Level


@dataclass(frozen=True)
class Skill:
    name: str
    reaction: int       # frames until it notices something
    guards: float       # how often it guards what it has seen, 0 to 1
    reads: float        # how often it guards at the right height
    attacks: float      # how eager it is
    combines: float     # how often it goes on after a hit


SKILLS = (Skill("Easy", 24, 0.35, 0.5, 0.40, 0.25), Skill("Normal", 17, 0.65, 0.7, 0.65, 0.6), Skill("Hard", 12, 0.88, 0.88, 0.9, 0.95))


def presses(text: str) -> list[tuple[int, Command]]:
    """The steps for something from the list of moves, such as d/f+P > P."""
    steps: list[tuple[int, Command]] = []
    parts = text.split(" > ")
    for i, part in enumerate(parts):
        *way, buttons = part.split("+") if part[-1] in "PK" else (part, "")
        x, y = int("f" in "".join(way)), -int("d" in "".join(way))
        held = Command(x, y)
        if not buttons:                                  # only a direction: tap it
            steps += [(3, held)] + ([(3, Command())] if parts[i + 1].startswith(part) else [])
            continue
        if way:
            steps.append((2, held))
        steps += [(3, Command(x, y, punch=buttons == "P", kick=buttons == "K")), (7, Command())]
    return steps


class Computer:
    def __init__(self, skill: Skill = SKILLS[1], seed: int | None = None) -> None:
        self.skill, self._random = skill, Random(seed)
        self._plan: deque[tuple[int, Command]] = deque()
        self._seen: deque = deque(maxlen=skill.reaction)
        self._answered = None
        self._rest = 0

    def _do(self, *steps: tuple[int, Command]) -> None:
        self._plan.clear()
        self._plan.extend(steps)

    def command(self, me: Fighter, foe: Fighter) -> Command:
        attack = (foe.move, foe.clock - foe.time) if foe.state in (State.ATTACK, State.JUMP) and foe.move else None
        self._seen.append(attack)
        self._rest = max(0, self._rest - 1)
        self._watch(self._seen[0] if len(self._seen) == self._seen.maxlen else None, me, foe)
        if not self._plan:
            self._think(me, foe, (foe.place - me.place).length())
        frames, command = self._plan[0]
        if frames <= 1:
            self._plan.popleft()
        else:
            self._plan[0] = frames - 1, command
        return command

    def _watch(self, attack, me: Fighter, foe: Fighter) -> None:
        """Guard what comes, if it is noticed in time."""
        if not attack or attack == self._answered:
            return
        self._answered = attack
        move, chance = attack[0], self._random.random
        if (foe.place - me.place).length() > 2.4 or me.state in (State.ATTACK, State.AIR) or chance() > self.skill.guards:
            return
        if move.level is Level.THROW:
            return
        low = move.level is Level.LOW
        if chance() > self.skill.reads:
            low = not low
        if move.level is Level.HIGH and chance() < 0.25 * self.skill.reads:
            low = True
        self._do((move.total - self.skill.reaction + 6 if move.total > self.skill.reaction else 12, Command(y=-1 if low else 0, guard=True)))

    def _think(self, me: Fighter, foe: Fighter, distance: float) -> None:
        r, skill = self._random, self.skill
        P, K, G = Command(punch=True), Command(kick=True), Command(guard=True)
        nothing = Command()
        if me.state is State.THROWN and me.time < 8 and r.random() < skill.guards * 0.25:
            self._do((1, G), (3, Command(punch=True, guard=True)))
        elif me.state is State.DOWN:
            self._do((2, P), (r.randint(3, 14), nothing))
        elif not me.is_free:
            self._do((2, nothing))
        elif foe.state is State.DOWN:
            if distance < 1.5 and foe.time < 12 and r.random() < skill.combines * 0.6:
                self._do((2, Command(y=-1)), (3, Command(y=-1, punch=True)), (20, nothing))
            else:
                self._do((r.randint(10, 24), Command(x=-1 if distance < 1.5 else 0)))
        elif foe.state is State.AIR and distance < 1.7 and r.random() < skill.combines:
            self._do(*((3, P), (9, nothing), (3, P), (9, nothing), (3, K if r.random() < 0.6 else P), (6, nothing)) if r.random() < 0.7 else ((3, Command(x=1, kick=True)), (8, nothing)))
        elif distance > 2.3:
            if r.random() < 0.35:
                self._do((3, Command(x=1)), (3, nothing), (4, Command(x=1)), (8, nothing))
            else:
                self._do((r.randint(12, 30), Command(x=1)))
        elif self._rest or r.random() > skill.attacks:
            self._wait(distance)
        else:
            self._strike(me, distance)
            self._rest = r.randint(0, int(46 * (1.15 - skill.attacks)))

    def _wait(self, distance: float) -> None:
        r = self._random
        choice = r.random()
        if choice < 0.40:
            self._do((r.randint(10, 26), Command(guard=True, y=-1 if r.random() < 0.2 else 0)))
        elif choice < 0.60:
            self._do((r.randint(8, 20), Command(x=1 if distance > 1.5 else -1)))
        elif choice < 0.72:
            self._do((3, Command(y=r.choice((-1, 1)))), (18, Command()))
        else:
            self._do((r.randint(5, 16), Command()))

    def _strike(self, me: Fighter, distance: float) -> None:
        r, nothing = self._random, Command()
        P, K = Command(punch=True), Command(kick=True)
        more = r.random() < 0.3 + 0.6 * self.skill.combines
        if distance < 1.05 and r.random() < me.style.grabs:
            x = int("f+G+P" in me.style.commands and r.random() < 0.45)
            self._do((1, Command(guard=True)), (3, Command(x=x, guard=True, punch=True)), (10, nothing))
            return
        if r.random() < 0.42:
            rows = {title: rows for title, rows in me.style.sections}
            wanted = [row for row in rows["Special moves"] if row[0].startswith("f")] if distance > 1.7 else rows["Unique moves"] + rows["Combos"] + [row for row in rows["Special moves"] if row[0].startswith("d")]
            self._do(*presses(r.choice(wanted)[0]), (10, nothing))
            return
        choice = r.random() if distance < 1.45 else 0.62 + r.random() * 0.38
        if choice < 0.34:
            steps = [(3, P), (7, nothing)]
            if more:
                steps += [(3, P), (8, nothing), (3, r.choice((P, K))), (6, nothing)]
            self._do(*steps)
        elif choice < 0.46:
            self._do((3, Command(x=1, punch=True)), (10, nothing))
        elif choice < 0.56:
            self._do((3, Command(y=-1)), (3, Command(x=1, punch=True)), (12, nothing))
        elif choice < 0.62:
            self._do((2, Command(y=-1)), (3, Command(y=-1, punch=True)), (8, nothing))
        elif choice < 0.74:
            self._do((2, Command(y=-1)), (3, Command(y=-1, kick=True)), (14, nothing))
        elif choice < 0.86:
            self._do((3, Command(x=1, kick=True)), (14, nothing))
        elif choice < 0.96:
            again = [(3, K), (8, nothing)] if more and "K" in MOVES[me.style.commands["K"]].follow else []
            self._do((3, K), (12, nothing), *again)
        else:
            self._do((3, Command(x=1, y=1)), (12, nothing), (3, K), (16, nothing))
