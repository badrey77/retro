"""What practice wants to know: which buttons were pressed, and how fast the moves really are."""
from __future__ import annotations

from collections import deque

from .events import GrabEvent, HitEvent
from .fighter import Command, Fighter, State
from .match import Match
from .moves import Level, Move


class InputLog:
    """What was held, newest last: direction on the screen, buttons, and for how many frames."""

    LENGTH, LONGEST = 16, 999

    def __init__(self) -> None:
        self.entries: deque[list] = deque(maxlen=self.LENGTH)      # x, y, buttons, frames

    def update(self, command: Command, facing: int) -> None:
        """facing: 1 if the fighter looks to the right on the screen, else -1."""
        held = command.x * facing, command.y, "".join(letter for letter, down in (("P", command.punch), ("K", command.kick), ("G", command.guard)) if down)
        if self.entries and tuple(self.entries[-1][:3]) == held:
            self.entries[-1][3] = min(self.LONGEST, self.entries[-1][3] + 1)
        else:
            self.entries.append([*held, 1])


class FrameMeter:
    """Follows one fighter. Frames in which the picture stands still after a hit do not count."""

    BAR = 72

    def __init__(self, index: int = 0) -> None:
        self._index = index
        self.move: Move | None = None          # the last one
        self.outcome = ""                      # hit, counter, guarded, missed; empty while it is open
        self.damage = 0
        self.advantage: int | None = None      # who can act first: plus is good
        self.is_down = False                   # the other fell, so that there is no simple number
        self.bars: tuple[list[str], list[str]] = ([], [])      # what both did, frame by frame
        self._key: tuple | None = None
        self._waits = False
        self._free: list[int | None] = [None, None]
        self._clock = 0
        self._pause = 99

    def update(self, match: Match, events: list) -> None:
        me, foe = match.fighters[self._index], match.fighters[1 - self._index]
        self._see(me, foe, events)
        if match.freeze:
            return
        self._clock += 1
        self._draw_bars(match)
        if self._waits:
            self._compare(me, foe)

    def _see(self, me: Fighter, foe: Fighter, events: list) -> None:
        key = (me.move.key, me.clock - me.time + me._began) if me.move else None
        if key and key != self._key:
            self.move, self.outcome, self.damage, self.advantage, self.is_down = me.move, "", 0, None, False
            self._waits, self._free = False, [None, None]
        elif not key and self._key and not self.outcome:
            self.outcome = "missed"
        self._key = key
        for event in events:
            if isinstance(event, HitEvent) and event.by == self._index:
                self.outcome = "guarded" if event.is_guarded else "counter" if event.is_counter else "hit"
                self.damage += event.damage
                self._waits, self._free = True, [None, None]
            elif isinstance(event, GrabEvent) and me.state in (State.THROWS, State.STUN) and self.move and self.move.level is Level.THROW:
                self.outcome, self.damage, self.is_down = ("escaped", 0, False) if event.is_escaped else ("hit", self.move.damage, True)
        if foe.state in (State.AIR, State.DOWN) and self._waits:
            self.is_down, self._waits = True, False

    def _compare(self, me: Fighter, foe: Fighter) -> None:
        for i, fighter in enumerate((me, foe)):
            if self._free[i] is None and fighter.is_free:
                self._free[i] = self._clock
        if None not in self._free:
            self.advantage = self._free[1] - self._free[0]
            self._waits = False

    def _draw_bars(self, match: Match) -> None:
        kinds = [self._kind(match.fighters[i]) for i in (self._index, 1 - self._index)]
        if kinds == ["", ""]:
            self._pause += 1
            if self._pause > 12:
                return
        else:
            if self._pause > 12:
                for bar in self.bars:
                    bar.clear()
            self._pause = 0
        for bar, kind in zip(self.bars, kinds):
            bar.append(kind)
            del bar[:-self.BAR]

    @staticmethod
    def _kind(fighter: Fighter) -> str:
        if fighter.move:
            t = fighter.time - fighter._began
            return "startup" if t < fighter.move.startup else "active" if t < fighter.move.startup + fighter.move.active else "recovery"
        if fighter.state in (State.STUN, State.THROWN):
            return "stun"
        if fighter.state is State.BLOCK:
            return "guard"
        if fighter.state in (State.AIR, State.DOWN, State.RISE):
            return "down"
        return "" if fighter.is_free else "moves"
