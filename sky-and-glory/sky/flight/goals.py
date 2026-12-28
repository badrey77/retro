"""Decides whether the objectives of a mission are reached."""
from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

from ..history import PLANES, Goal

if TYPE_CHECKING:
    from .battle import Battle


class State(Enum):
    OPEN = "open"
    DONE = "done"
    FAILED = "failed"


def fits(plane_key: str, what: str) -> bool:
    if what in ("fighter", "bomber"):
        return PLANES[plane_key].is_bomber == (what == "bomber")
    return what in ("any", plane_key) or what == "bf109" and plane_key.startswith("bf109") or what == "hurricane" and plane_key.startswith("hurricane")


class Objective:
    """One goal while the battle goes on. Goals that can still be lost are only decided at the end."""

    LAST = "stop", "spare", "alive", "hits"

    def __init__(self, goal: Goal, is_main: bool) -> None:
        self.goal, self.is_main = goal, is_main
        self.state = State.OPEN
        self.count = 0

    @property
    def progress(self) -> str:
        goal = self.goal
        if goal.kind in ("shoot", "destroy", "deliver"):
            return f"{min(self.count, goal.number)} / {goal.number}"
        if goal.kind in ("stop", "spare"):
            return f"{self.count}  (limit {goal.number})"
        if goal.kind in ("hits", "fuel"):
            return f"{self.count} %"
        return ""

    def update(self, battle: "Battle", is_end: bool) -> bool:
        """Returns whether it was decided just now."""
        if self.state is not State.OPEN:
            return False
        self.count = self._measure(battle)
        self.state = self._judge(battle, is_end)
        return self.state is not State.OPEN

    def _measure(self, battle: "Battle") -> int:
        goal = self.goal
        match goal.kind:
            case "stop" | "deliver":
                return battle.delivered
            case "shoot":
                return sum(fits(key, goal.what) for key in (battle.kills if goal.is_personal else battle.team_kills))
            case "destroy":
                return sum(not site.is_flying and goal.what in ("any", site.kind_name) for site in battle.sites)
            case "spare":
                return sum(not a.is_flying for a in battle.protected) if goal.what == "bomber" else battle.losses[battle.mission.side]
            case "hits":
                return round(100 * battle.hits / battle.shots) if battle.shots else 0
            case "fuel":
                return round(100 * battle.fuel_share)
        return 0

    def _judge(self, battle: "Battle", is_end: bool) -> State:
        goal, count = self.goal, self.count
        done, failed = State.DONE, State.FAILED
        match goal.kind:
            case "stop":
                if count > goal.number:
                    return failed
                if count + battle.bombers_flying <= goal.number and not battle.bombers_flying and battle.is_raid_complete:
                    return done
            case "deliver":
                if count >= goal.number and not battle.bombs:
                    return done
                if count + battle.bombers_flying < goal.number and battle.is_raid_complete:
                    return failed
            case "shoot" | "destroy":
                if count >= goal.number:
                    return done
                if self.is_main and goal.kind == "shoot" and count + battle.left_to_shoot(goal.what) < goal.number:
                    return failed
            case "reach":
                if battle.has_arrived:
                    return done
            case "spare":
                if count > goal.number:
                    return failed
            case "alive":
                if battle.has_been_down:
                    return failed
            case "fuel":
                if battle.has_arrived:
                    return done if count >= goal.number else failed
        if not is_end:
            return State.OPEN
        if goal.kind in ("spare", "alive"):
            return done
        if goal.kind == "stop":
            return done if count <= goal.number else failed
        if goal.kind == "hits":
            return done if count >= goal.number and battle.shots >= 20 else failed
        return failed
