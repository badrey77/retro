"""The ways to play, and the plan of an evening."""
from __future__ import annotations

from dataclasses import dataclass, replace

from .chart import RELAXED
from .session import Session
from .songs import SONGS, Song


@dataclass(frozen=True)
class Mode:
    key: str
    name: str
    text: str
    level: int | None = None       # if it cannot be chosen
    can_fail: bool = True
    lives: int = 0                 # misses that end the song; 0 if they do not
    is_slow: bool = False          # the speed can be chosen, and nothing is written down
    is_concert: bool = False
    is_training: bool = False      # single parts of a song, and no points

    @property
    def has_results(self) -> bool:
        return not self.is_slow and not self.is_training


SHOW = Mode("show", "Show", "One song, and a crowd that wants to be pleased")
CALM = Mode("relaxed", "Relaxed", "One hand is enough, left or right. Four drums, plenty of time, nobody boos", RELAXED, can_fail=False)
PRACTICE = Mode("practice", "Practice", "A whole song, but slower. Nobody boos, and no points are written down", can_fail=False, is_slow=True)
TRAINING = Mode("training", "Training", "The notes of one part of a song: slowly, then faster, then at normal speed", can_fail=False, is_training=True)
STRIKES = Mode("strikes", "Three strikes", "The third miss ends the song", lives=3)
CONCERT = Mode("concert", "Whole concert", "The whole set without going home. The crowd remembers everything", is_concert=True)
MODES = SHOW, CALM, TRAINING, PRACTICE, STRIKES, CONCERT

SPEEDS = 50, 60, 70, 80, 90        # percent


@dataclass(frozen=True)
class Plan:
    """What is played next, and what came before."""
    mode: Mode
    song: Song
    level: int
    speed: int = 100
    before: Session | None = None  # the songs of the concert so far

    @property
    def record(self) -> Song:
        """The song as it is really played."""
        return self.song if self.speed == 100 else replace(self.song, key=f"{self.song.key}@{self.speed}", bpm=self.song.bpm * self.speed / 100)

    @property
    def title(self) -> str:
        return self.mode.name if self.mode.is_concert else self.song.title

    @property
    def score_key(self) -> str:
        """In the file of the results."""
        name = "set" if self.mode.is_concert else self.song.key
        return name if self.mode is SHOW else f"{self.mode.key}:{name}"

    def after(self, session: Session) -> "Plan | None":
        """The next song of a concert, if there is one."""
        place = SONGS.index(self.song) + 1
        if not self.mode.is_concert or session.is_over or place == len(SONGS):
            return None
        return replace(self, song=SONGS[place], before=session)

    def again(self) -> "Plan":
        return replace(self, song=SONGS[0] if self.mode.is_concert else self.song, before=None)
