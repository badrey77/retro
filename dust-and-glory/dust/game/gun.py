from __future__ import annotations


class Revolver:
    ROOM = 6
    PAUSE, RELOAD = 0.13, 0.62       # seconds

    def __init__(self) -> None:
        self.bullets = self.ROOM
        self.wait = 0.0
        self.loading = 0.0           # seconds left
        self.age = 9.0               # since the last shot

    def update(self, dt: float) -> bool:
        """Returns True when it has just been filled."""
        self.wait = max(0.0, self.wait - dt)
        self.age += dt
        if self.loading > 0:
            self.loading -= dt
            if self.loading <= 0:
                self.bullets = self.ROOM
                return True
        return False

    def fire(self) -> bool | None:
        """True: a shot. False: only a click. None: not ready."""
        if self.wait > 0 or self.loading > 0:
            return None
        self.wait = self.PAUSE
        if not self.bullets:
            return False
        self.bullets -= 1
        self.age = 0.0
        return True

    def reload(self) -> bool:
        if self.loading > 0 or self.bullets == self.ROOM:
            return False
        self.loading = self.RELOAD
        return True
