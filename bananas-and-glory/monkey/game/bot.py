"""A machine that can play every stage. It proves that they can be finished, and shows the game behind the menu."""
from __future__ import annotations

import math

from .things import Solid, Vine
from .world import Controls, Player, World


class Bot:
    REACH = 5.0                   # metres that one jump surely covers

    def __init__(self, world: World) -> None:
        self.world, self.at = world, 0       # where on the route it is
        self._leaps = False                  # it has jumped for a vine

    def think(self) -> Controls:
        c, p = self._think(), self.world.player
        if p.ground and any(h.kind == "thorns" and abs(h.x - p.x) < 0.95 and 0 < p.z - h.z < 1.9 for h in self.world.stage.hazards):
            c.jump = True
        return c

    def _think(self) -> Controls:
        world, p = self.world, self.world.player
        route, here = world.stage.route, p.vine or p.ground
        if here is not None:
            ahead = [i for i in range(max(0, self.at - 2), min(len(route), self.at + 4)) if route[i] is here]
            if ahead:
                near = [i for i in ahead if i >= self.at]
                self.at = near[0] if near else ahead[-1]
            elif here in route:              # it was carried back
                self.at = route.index(here)
        if self.at + 1 < len(route) and isinstance(route[self.at + 1], Solid):
            s = route[self.at + 1]
            if s.kind == "wall" and p.z < s.front or s.kind == "spring" and p.vy > 13:       # over it already, or thrown up by it
                self.at += 1
        c = Controls(holds_jump=True)
        if any(f.state != "gone" and math.hypot(f.x - p.x, f.z - p.z) < 1.9 and abs(f.y - p.y) < 1.6 for f in world.stage.foes):
            c.spin = True
        if self.at + 1 >= len(route):
            x, _, z = world.stage.goal
            self._go(c, x, z)
            return c
        goal = route[self.at + 1]
        if route[self.at].kind == "wall" if isinstance(route[self.at], Solid) else False:    # just go on
            self._go(c, p.x, route[self.at].front - 1.5)
            if p.ground is goal:
                self.at += 1
            return c
        if p.vine:
            # let go at the far end of the swing
            c.jump = p.vine.angle > p.vine.wide * 0.55 and p.vine.speed > 0 and self._can_reach(goal)
            return c
        if isinstance(goal, Vine):
            self._to_vine(c, goal)
        else:
            self._to_solid(c, goal)
        return c

    def _go(self, c: Controls, x: float, z: float) -> None:
        p = self.world.player
        dx, dz = x - p.x, p.z - z
        far = math.hypot(dx, dz)
        pace = min(1.0, far * 1.6) / max(far, 0.05)
        c.x, c.ahead = dx * pace, dz * pace
        if p.ground and p.ground.kind == "ice":          # brake in time
            c.x, c.ahead = max(-1, min(1, dx * 0.8 - p.vx * 0.35)), max(-1, min(1, dz * 0.8 + p.vz * 0.35))

    def _landing(self, s: Solid, late: float = 0.0) -> tuple[float, float]:
        """Where to come down on it."""
        p = self.world.player
        x, _, z = s.place(self.world.time + late)
        room = max(0.0, s.w / 2 - 0.9)
        inside = min(2.4, s.l / 2)
        return min(x + room, max(x - room, p.x)), min(z + s.l / 2 - inside, max(z - s.l / 2 + inside, p.z))

    def _can_reach(self, goal) -> bool:
        if isinstance(goal, Vine):
            x, _, z = goal.point(goal.long)
            return self.world.player.z - z < 9 and goal.angle < 0.1
        x, z = self._landing(goal, 0.8)
        p = self.world.player
        return math.hypot(x - p.x, z - p.z) < 9.5

    def _to_solid(self, c: Controls, goal: Solid) -> None:
        p, world = self.world.player, self.world
        x, z = self._landing(goal, 0.45 if any(goal.way) else 0.0)
        if not p.ground:
            self._go(c, x, z)
            c.x, c.ahead = max(-1, min(1, c.x * 2)), max(-1, min(1, c.ahead * 2))
            top = goal.y
            fall = p.y - top
            lands = (p.vy + math.sqrt(max(0.0, p.vy ** 2 + 62 * fall))) / 31 if fall > 0 else 0.0
            far = max(abs(x - p.x) - goal.w / 2 + 0.6, 0) + max(p.z - (goal.back - 0.15), 0)
            here = world.stage.route[self.at]
            stays = isinstance(here, Solid) and p.z - here.front > 7 * (p.vy + math.sqrt(max(0.0, p.vy ** 2 + 62 * max(0.0, p.y - here.y)))) / 31 and p.y > here.y
            if p.vy < -1.5 and p.can_double and not stays and (fall < 0.4 and far > 0.0 or far > 6.6 * lands):
                c.jump = True
            return
        here = p.ground
        rise = goal.y - p.y
        gap = here.front - goal.back
        side = max(0.0, abs(goal.x - here.x) - (goal.w + here.w) / 2)      # it lies beside, not ahead
        if rise <= 0.3 and gap < 0.12 and side < 0.1 and goal.is_there:
            self._go(c, x, z)
            return
        to_edge = p.z - here.front if gap >= -0.05 else p.z - goal.back - 0.9
        near = min(1.2, here.l / 2)
        edge_x = min(here.x + here.w / 2 - 0.35, max(here.x - here.w / 2 + 0.35, x))
        far = math.hypot(max(0.0, abs(goal.place(world.time + 0.6)[0] - p.x) - goal.w / 2), p.z - (goal.place(world.time + 0.6)[2] + goal.l / 2 - 0.4))
        is_ready = to_edge < 0.75 and abs(edge_x - p.x) < 0.5
        most = 8.2 if rise < 1.0 else 6.6
        if is_ready and goal.is_there and far < most and rise < 3.0:
            c.jump = True
            self._go(c, x, z)
            c.x, c.ahead = max(-1, min(1, c.x * 3)), max(-1, min(1, c.ahead * 3))
        else:
            edge = here.front if gap >= -0.05 else goal.back + 0.9
            is_sure = not any(goal.way) and goal.is_there and abs(edge_x - p.x) < 0.5
            self._go(c, edge_x, edge - 3 if is_sure else edge + min(0.35, near))      # no need to brake

    def _to_vine(self, c: Controls, vine: Vine) -> None:
        p = self.world.player
        x, y, z = vine.point(min(vine.long, max(1.2, vine.y - p.y - 1.0)))
        route, front = self.world.stage.route, None
        if isinstance(route[self.at], Solid):
            front = route[self.at].front
        if not p.ground and not self._leaps and front is not None and p.z > front:       # only a hop over something
            self._go(c, vine.x, front + 1.0)
            return
        if not p.ground:
            self._go(c, x, z)
            c.x, c.ahead = max(-1, min(1, c.x * 3)), max(-1, min(1, c.ahead * 3))
            if p.vy < -2 and p.can_double and p.y + 1.0 < vine.y - vine.long + 0.5:
                c.jump = True
            return
        here = p.ground
        self._leaps = False
        self._go(c, max(here.x - here.w / 2 + 0.4, min(here.x + here.w / 2 - 0.4, vine.x)), here.front + 0.3)
        if p.z - here.front < 0.7 and abs(p.x - vine.x) < 0.8:
            c.jump = self._leaps = p.z - z < 5.2 and vine.speed < 0


def play(world: World, seconds: float, skill: float = 1 / 60) -> bool:
    """Whether the bot reaches the goal in time."""
    bot = Bot(world)
    while world.time < seconds and not world.is_done:
        world.update(skill, bot.think())
    return world.is_done
