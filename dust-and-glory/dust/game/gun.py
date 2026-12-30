from __future__ import annotations


class Revolver:
    ROOM = 6
    PAUSE, RELOAD = 0.13, 0.62       # seconds
    is_automatic = False             # goes on as long as the trigger is held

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


class Rifle(Revolver):
    PAUSE, RELOAD = 0.55, 1.1


class Gatling(Revolver):
    """Never empty, but it gets hot."""
    PAUSE = 0.085
    HEATS, COOLS, COLD = 0.030, 0.42, 0.35
    is_automatic = True

    def __init__(self) -> None:
        super().__init__()
        self.heat, self.is_hot = 0.0, False

    def update(self, dt: float) -> bool:
        super().update(dt)
        self.heat = max(0.0, self.heat - self.COOLS * dt * (1.0 if self.age > 0.12 else 0.25))
        if self.is_hot and self.heat < self.COLD:
            self.is_hot = False
            return True
        return False

    def fire(self) -> bool | None:
        if self.wait > 0 or self.is_hot:
            return None
        self.wait, self.age = self.PAUSE, 0.0
        self.heat += self.HEATS
        if self.heat >= 1:
            self.is_hot = True
        return True

    def reload(self) -> bool:
        return False


GUNS = {"scope": Rifle, "gatling": Gatling}
