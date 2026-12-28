"""The table of the best, as it appears on the title screen and after a journey."""
from __future__ import annotations

from pygame import Rect, Surface

from ..drive.modes import Mode
from ..scores import Entry, ScoreBook
from ..ui import INK, MUTED, draw_panel, draw_text
from .hud import SEA, SUN

MEDALS = (SUN, (214, 222, 236), (226, 150, 90))


def draw_table(target: Surface, box: Rect, mode: type[Mode], book: ScoreBook, own: Entry | None = None, shown: float = 99.0) -> None:
    """The rows appear one after the other. The own entry is marked."""
    draw_panel(target, box, 222)
    draw_text(target, "Best drivers", (box.x + 36, box.y + 20), 34, INK, bold=True, italic=True)
    draw_text(target, mode.name, (box.right - 36, box.y + 20), 34, SUN, "topright", True, True)
    rows, step = book.table(mode.name), (box.h - 92) / ScoreBook.ROWS
    for i in range(ScoreBook.ROWS):
        if shown < i * 0.09:
            break
        entry, y = rows[i] if i < len(rows) else None, box.y + 78 + (i + 0.5) * step
        color = SEA if entry and entry is own else MEDALS[i] if i < 3 and entry else INK if entry else (104, 112, 126)
        draw_text(target, f"{i + 1}", (box.x + 74, y), 27, color, "midright", True, True)
        draw_text(target, entry.name if entry else "---", (box.x + 110, y), 29, color, "midleft", True)
        draw_text(target, ("Game over" if entry.ending == "Unfinished" else entry.ending) if entry else "", (box.x + 218, y), 23, color if entry is own else MUTED, "midleft")
        draw_text(target, entry.car if entry else "", (box.x + 420, y), 18, color if entry is own else MUTED, "midleft")
        draw_text(target, mode.text(entry.value) if entry else "", (box.right - 40, y), 29, color, "midright", True, True)
