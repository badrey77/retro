"""Plays a level as it comes, for the picture behind the menus. It looks a second ahead and knows no secrets;
whether a level can be finished is a question for the solver."""
from __future__ import annotations

from .runner import STEP, Controls, Raft, Runner
from .solver import PLANS, Plan
from .world import World

RUN = Plan(1, 0, None, 9, False)
JUMPS = [p for p in PLANS if p.way == 1 and p.jumps]


class Bot:
    def __init__(self, world: World) -> None:
        self.world = world
        self._plan: Plan | None = None
        self._since = self._wait = 0.0
        self._look = 0.0                         # when to think again

    def think(self) -> Controls:
        world, r = self.world, self.world.runner
        if world.is_done:
            return Controls()
        t = world.time - self._since
        if self._plan and (t < 0.1 or not r.ground):
            return self._do(self._plan, t)
        self._plan = None
        if r.climbs:
            return Controls(jump=True, x=1)
        if not r.ground:
            return Controls(x=1, holds=True)
        if world.time >= self._look:
            self._look = world.time + 0.1
            x, is_safe = self._try(RUN, 0.4)
            self._wait = 0.0 if is_safe and x > r.x + 1.2 else self._wait + 0.1
            if self._wait:
                tries = [(x, p) for p in JUMPS for x, is_safe in (self._try(p, 2.0),) if is_safe and x > r.x + 1]
                if tries:
                    self._plan, self._since, self._wait = max(tries, key=lambda a: a[0])[1], world.time, 0.0
                    return self._do(self._plan, 0.0)
        return Controls(x=0 if self._wait else 1)

    @staticmethod
    def _do(plan: Plan, t: float) -> Controls:
        again = plan.second is not None and t >= plan.second
        return Controls(x=plan.way if t < plan.stop else 0, holds=t < plan.hold or again, jump=plan.jumps and t < STEP or again and t < plan.second + STEP)

    def _try(self, plan: Plan, seconds: float) -> tuple[float, bool]:
        """Where it would be, and whether it would be well."""
        world, level = self.world, self.world.level
        r, rafts, t = Runner(0, 0), [Raft(k) for k in level.tracks], 0.0
        for name in Runner.__slots__:
            if name not in ("told", "under", "raft"):
                setattr(r, name, getattr(world.runner, name))
        for raft in rafts:
            raft.update(world.time)
        r.raft = rafts[world.rafts.index(world.runner.raft)] if world.runner.raft else None
        has_jumped = False
        while t < seconds:
            c = self._do(plan, t)
            c.jump = c.jump and (t == 0 or not r.ground)
            for raft in rafts:
                raft.update(world.time + t + STEP)
            r.step(world, rafts, c)
            t += STEP
            spot = int(r.x), int(r.y + 0.3)
            if r.y < 0 or spot in level.water or spot in level.thorns:
                return r.x, False
            has_jumped |= not r.ground
            if plan.jumps and has_jumped and r.ground:
                return r.x, True
        return r.x, r.ground
