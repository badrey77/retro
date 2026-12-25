from __future__ import annotations

from ..entities import Car
from ..track import Track


class LapTracker:
    """Follows one car through ordered checkpoints, so laps cannot be earned by cutting the circuit.

    Checkpoint 0 is the start line; the car first crosses it a moment after the lights.
    """

    OFF_COURSE = 1.8   # half widths from the centreline at which a checkpoint no longer counts

    def __init__(self, car: Car, track: Track) -> None:
        self.car = car
        self._track = track
        self._count = track.config.checkpoints
        self._gap = track.length / self._count
        self._passed = 0
        self._lap_started = 0.0
        self.lap_times: list[float] = []
        self.finish_time: float | None = None
        self.out_time: float | None = None
        self.wrong_way_time = 0.0

    @property
    def laps_completed(self) -> int:
        return len(self.lap_times)

    @property
    def best_lap(self) -> float | None:
        return min(self.lap_times, default=None)

    @property
    def last_lap(self) -> float | None:
        return self.lap_times[-1] if self.lap_times else None

    @property
    def finished(self) -> bool:
        return self.finish_time is not None

    @property
    def is_out(self) -> bool:
        return self.out_time is not None

    @property
    def checkpoints_passed(self) -> int:
        return self._passed

    @property
    def next_checkpoint(self) -> float:
        """Distance along the lap of the checkpoint the car needs next."""
        return self._passed % self._count * self._gap

    @property
    def progress(self) -> float:
        """Total race distance covered, comparable between cars."""
        return self._passed * self._gap + self._past_next_checkpoint()

    @property
    def missed_checkpoint(self) -> bool:
        return self._past_next_checkpoint() > self._gap * 0.6

    def current_lap_time(self, now: float) -> float:
        return now - self._lap_started

    def _past_next_checkpoint(self) -> float:
        """Signed distance beyond the checkpoint the car needs next."""
        half = self._track.length / 2
        return (self.car.sample.distance - self.next_checkpoint + half) % self._track.length - half

    def update(self, now: float, dt: float) -> bool:
        """Advance the tracker; returns True when a lap was just completed."""
        against = self.car.velocity.dot(self.car.sample.tangent) < -60
        self.wrong_way_time = self.wrong_way_time + dt if against else 0.0
        on_course = abs(self.car.sample.lateral) < self._track.half_width * self.OFF_COURSE or self.car.is_in_pit
        if not on_course or not 0 <= self._past_next_checkpoint() < self._gap * 0.6:
            return False
        self._passed += 1
        if self._passed % self._count != 1:
            return False
        if self._passed == 1:       # the rolling start onto lap one; timing began at the lights
            return False
        self.lap_times.append(now - self._lap_started)
        self._lap_started = now
        return True

    def recovery_distance(self) -> float:
        """Where to put the car back: just past the last checkpoint it reached."""
        return (self._passed - 1) * self._gap + 20 if self._passed else -60.0
