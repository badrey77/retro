from __future__ import annotations

import math
from typing import TYPE_CHECKING

from ..road import Journey, Road
from .controls import Controls, Driver

if TYPE_CHECKING:
    from .run import Run


class Autopilot(Driver):
    """Drives by itself: for the title screen, behind the finish, and for testing."""

    LANES = (-84, 0, 84)

    def __init__(self, pace: float = 1.0, side: int | tuple[int, ...] = -1, drifts: bool = False) -> None:
        """The side is where it turns at the forks: always the same, or one for each."""
        self._pace, self._drifts = pace, drifts
        self._sides = side if isinstance(side, tuple) else (side,)

    def decide(self, run: "Run") -> Controls:
        car = run.car
        spot, road = car.spot, car.spot.road
        row = Journey.place_of(road)[0]
        middle = self._sides[min(row, len(self._sides) - 1)] * (road.half_width(spot.distance + 300) - Road.HALF) if road.forks else 0.0
        target = min((middle + lane for lane in self.LANES), key=lambda lateral: self._cost(run, lateral, middle))
        wanted = max(-240.0, min(240.0, (target - spot.lateral) * 2.0))
        steer = (wanted - car.push) / max(60.0, car.agility())
        bend = max((abs(road.curvature_at(spot.distance + d)) for d in range(0, 700, 100)), default=0)
        limit = min(car.FLOW_SPEED, math.sqrt(0.92 * car.SIDEWAYS / car.PUSH / max(bend, 1e-6))) * self._pace
        if self._pace < 1:
            limit = min(limit, car.TOP_SPEED * self._pace)
        limit = min(limit, self._clear_speed(run))
        here = road.curvature_at(spot.distance)
        if self._drifts and abs(here) > 1 / 1500:
            side = 1 if here > 0 else -1
            if not car.drift:
                return Controls(1, 0, side, slide=run.time_driven % 0.4 < 0.2)
            return Controls(1, 0, max(-0.25, min(1.0, (target - spot.lateral) * side / 60 + 0.2)) * side)
        is_dashing = car.is_dashing and limit > car.TOP_SPEED * 0.9
        return Controls(float(car.speed < limit or is_dashing), float(car.speed > limit + 40 and not is_dashing), max(-1.0, min(1.0, steer)),
                        skill=bool(car.skill and car.skill.is_useful(run)))

    @staticmethod
    def _clear_speed(run: "Run") -> float:
        """Slow enough not to run into whoever is right ahead."""
        speed = math.inf
        for other in run.traffic.cars:
            gap = run.car.spot.to(other.spot)
            if gap and 0 < gap[0] < 700 and abs(gap[1]) < 30:
                speed = min(speed, other.speed + max(0.0, gap[0] - 120) * 1.1)
        return speed

    @staticmethod
    def _cost(run: "Run", lateral: float, middle: float) -> float:
        spot = run.car.spot
        cost = abs(lateral - spot.lateral) * 0.4 + abs(lateral - middle) * 0.1
        for other in run.traffic.cars:
            gap = spot.to(other.spot)
            if gap and -50 < gap[0] < 1900:
                there = spot.lateral + gap[1]
                near = 1 - max(0.0, gap[0]) / 1900
                for place in (there, other.wanted_lateral + (other.blinks * 84)):
                    if abs(place - lateral) < 36:
                        cost += 900 * near
                if abs(gap[0]) < 90 and min(spot.lateral, lateral) - 24 < there < max(spot.lateral, lateral) + 24:
                    cost += 1500    # somebody is in the way
        for thing in run.stories.dangers:
            gap = spot.to(thing.spot)
            if gap and -30 < gap[0] < 1500:
                there = spot.lateral + gap[1] + thing.aside * max(0.0, gap[0]) / max(200.0, run.car.speed)
                if abs(there - lateral) < 24 + thing.half[1]:
                    cost += 700 * (1 - max(0.0, gap[0]) / 1500)
        return cost
