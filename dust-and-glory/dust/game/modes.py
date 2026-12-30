"""The ways to play: what each of them allows, and which chapters it has."""
from __future__ import annotations

from dataclasses import dataclass, replace
from random import Random

from .chapters import CHAPTERS, Chapter, begin
from .script import Scene


@dataclass(frozen=True)
class Mode:
    key: str
    title: str
    text: str
    chapters: tuple[str, ...]
    continues: int = 3
    clock: float = 0.0          # seconds at the start; then hits cost time, not lives
    own_gun: bool = True        # the one from the armory
    tells: bool = False         # with pages and scenes of the story
    faster: float = 1.0         # how much sooner they fire with every stage

    def after(self, key: str) -> str | None:
        at = self.chapters.index(key) + 1
        return self.chapters[at] if at < len(self.chapters) else None

    def chapter(self, key: str, random: Random | None = None) -> Chapter:
        if key == "survival":
            return _survival(random or Random())
        if key == "wanted":
            return WANTED
        chapter = begin(key, random)
        return replace(chapter, foes=()) if self.clock else chapter        # nobody hurries a bell


ALL = tuple(c.key for c in CHAPTERS)
STORY = Mode("story", "Story", "Nine chapters with all their scenes, and a finale.", ALL, tells=True)
ARCADE = Mode("arcade", "Arcade", "All thirty stages without a break. Everybody has the same plain revolver.", ALL, own_gun=False)
TIME = Mode("time", "Time attack", "The clock is your life. Every hit brings seconds, a head more, a perfect stage five.", tuple(k for k in ALL if k not in ("bounty", "duels")), 0, 30.0)
SURVIVAL = Mode("survival", "Survival", "Stages from everywhere, and they fire sooner and sooner. Three perfect stages bring a star back.", ("survival",), 0, faster=0.93)
BOSSES = Mode("wanted", "Most wanted", "Only the big names, one after the other. Whoever is quick is paid more.", ("wanted",), 0, faster=0.95)
MODES = STORY, ARCADE, TIME, SURVIVAL, BOSSES

_SCENES = [s for c in CHAPTERS if c.key != "bounty" for s in c.scenes]


def _name(scene: Scene) -> str:
    return next((r.name for wave in scene.waves for r in wave if r.name), "")


def _boss_only(scene: Scene) -> Scene:
    return replace(scene, title=_name(scene), waves=tuple(w for w in scene.waves if any(r.name for r in w)), hazards=())


BIG_NAMES = tuple(_boss_only(s) for s in _SCENES if _name(s))
WANTED = Chapter("wanted", "Most wanted", "", BIG_NAMES, ("crow", "preacher"), "All of them behind bars", "They are still out there", 0.55, is_mixed=True)


def _survival(random: Random) -> Chapter:
    """Every sixth stage has one of the big names. More stages than anybody can hold out."""
    usual, bosses, scenes = [s for s in _SCENES if not _name(s) and not s.goal], list(BIG_NAMES), []
    bag: list[Scene] = []
    while len(scenes) < 120:
        if len(scenes) % 6 == 5:
            scenes.append(bosses[len(scenes) // 6 % len(bosses)])
            continue
        if not bag:
            bag = random.sample(usual, len(usual))
        scenes.append(bag.pop())
    return Chapter("survival", "Survival", "", tuple(scenes), (), "Nobody is left", "Held out to the last", 1.0, is_mixed=True)
