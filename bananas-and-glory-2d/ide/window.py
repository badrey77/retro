"""The window: the scene as a tree above, the numbers of the level below. Started by the game; it gets its news as lines of JSON."""
from __future__ import annotations

import ctypes
import json
import queue
import sys
import threading
import tkinter as tk
from tkinter import ttk

from engine.critic import WRONG, judge, rhythm
from engine.level import CRUMBLE, LEDGE, SOLID, Level, LevelError, load
from engine.world import Foe

from .link import WIDTH

BACK, PANEL, LINE, INK, MUTED, GOLD, GREEN, RED = "#1e1f26", "#262832", "#3a3d4c", "#e6e6ee", "#9a9db0", "#ffce54", "#7bdc8c", "#ff7a70"
FOES = {"s": "Snake", "B": "Boar", "f": "Bat", "t": "Toucan", "j": "Frog", "w": "Spider", "k": "Snail"}
PICKUPS = {"b": ("bananas", "Banana"), "G": ("golds", "Golden banana"), "h": ("hearts", "Heart")}


class Window:
    def __init__(self) -> None:
        self.news: queue.SimpleQueue = queue.SimpleQueue()
        self.level: Level | None = None
        self.judged: dict[str, tuple] = {}       # level -> report, notes, rhythm
        self._best, self._about = None, ""
        self._shown: dict[str, tuple[str, str]] = {}         # what the tree shows, to change only what is new
        self.root = root = tk.Tk()
        root.withdraw()
        root.title("Bananas & Glory 2D: scene and level")
        root.configure(bg=BACK)
        high = root.winfo_screenheight() - 90
        root.geometry(f"{WIDTH - 16}x{high}+{root.winfo_screenwidth() - WIDTH}+0")
        root.minsize(300, 400)
        root.protocol("WM_DELETE_WINDOW", root.iconify)      # it stays open as long as the game does
        self._style()
        self._build()
        self._show()
        threading.Thread(target=self._listen, daemon=True).start()
        root.after(50, self._look)

    def _style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background=BACK, foreground=INK, font=("Segoe UI", 9), bordercolor=LINE, lightcolor=PANEL, darkcolor=PANEL, troughcolor=BACK)
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=INK, rowheight=20, borderwidth=0)
        style.map("Treeview", background=[("selected", "#3d5a80")], foreground=[("selected", "#ffffff")])
        style.configure("Treeview.Heading", background=LINE, foreground=INK, relief="flat")
        style.map("Treeview.Heading", background=[("active", LINE)])
        style.configure("Head.TLabel", foreground=GOLD, font=("Segoe UI Semibold", 10))
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("TCheckbutton", background=BACK, foreground=MUTED)
        style.map("TCheckbutton", background=[("active", BACK)])
        style.configure("Vertical.TScrollbar", background=LINE, arrowcolor=INK)
        style.map("Vertical.TScrollbar", background=[("disabled", PANEL), ("active", MUTED)], arrowcolor=[("disabled", LINE)])

    def _build(self) -> None:
        top = ttk.Frame(self.root, padding=(8, 6, 8, 2))
        top.pack(fill="x")
        self.status = ttk.Label(top, text="Waiting for the game", style="Muted.TLabel")
        self.status.pack(side="left")
        self.on_top = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="On top", variable=self.on_top, command=lambda: self.root.attributes("-topmost", self.on_top.get())).pack(side="right")
        parts = tk.PanedWindow(self.root, orient="vertical", bg=LINE, sashwidth=5, bd=0)
        parts.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        upper, lower = ttk.Frame(parts), ttk.Frame(parts)
        parts.add(upper, stretch="always", minsize=160)
        parts.add(lower, stretch="always", minsize=160)
        self.tree = self._table(upper, "Scene", {"place": ("Place", 76), "state": ("State", 132)}, 150)
        ttk.Label(lower, text="Level", style="Head.TLabel").pack(anchor="w", pady=(4, 2))
        self.facts = ttk.Label(lower, justify="left", anchor="nw")
        self.facts.pack(fill="x")
        self.sections = self._table(lower, "Sections", {"from": ("From", 40), "wide": ("Wide", 40), "jumps": ("Jumps", 44), "danger": ("Danger", 48), "bananas": ("Bananas", 54)}, 130)
        self.sections.tag_configure("here", background="#4a4426")
        self.notes = tk.Text(lower, height=5, wrap="word", bg=PANEL, fg=INK, bd=0, padx=6, pady=4, font=("Segoe UI", 9), state="disabled")
        self.notes.tag_configure("bad", foreground=RED)
        self.notes.tag_configure("good", foreground=GREEN)
        self.notes.pack(fill="x", pady=(4, 0))

    def _table(self, where, name: str, columns: dict, wide: int) -> ttk.Treeview:
        ttk.Label(where, text=name, style="Head.TLabel").pack(anchor="w", pady=(4, 2))
        frame = ttk.Frame(where)
        frame.pack(fill="both", expand=True)
        table = ttk.Treeview(frame, columns=list(columns), height=4)
        table.heading("#0", text="Name", anchor="w")
        table.column("#0", width=wide, minwidth=80)
        for key, (text, w) in columns.items():
            table.heading(key, text=text, anchor="w")
            table.column(key, width=w, minwidth=30, stretch=key == "state")
        bar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        table.pack(side="left", fill="both", expand=True)
        return table

    def _show(self) -> None:
        """Without taking the keyboard away from the game."""
        self.root.update_idletasks()
        if sys.platform == "win32":
            user = ctypes.windll.user32
            user.GetForegroundWindow.restype, user.SetForegroundWindow.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
            front = user.GetForegroundWindow()
            self.root.deiconify()
            self.root.attributes("-topmost", True)
            self.root.update()
            if front:
                user.SetForegroundWindow(front)
        else:
            self.root.deiconify()
            self.root.attributes("-topmost", True)

    # --- news ---

    def _listen(self) -> None:
        for line in sys.stdin.buffer:
            self.news.put(("game", json.loads(line)))
        self.news.put(("end", None))

    def _look(self) -> None:
        last = None
        while not self.news.empty():
            kind, what = self.news.get()
            if kind == "end":                    # the game was closed
                self.root.destroy()
                return
            if kind == "judged":
                self.judged[what[0]] = what[1:]
                if self.level and self.level.key == what[0]:
                    self._tell_level()
            else:
                last = what
        if last:
            self.take(last)
        self.root.after(50, self._look)

    def take(self, n: dict) -> None:
        self.status.configure(text=f"{n['scene']}{' (demo)' if n.get('is_demo') else ''}   {n['fps']} fps   tune: {n['tune']}")
        if not n["level"]:
            return
        if not self.level or self.level.key != n["level"]:
            try:
                self.level = load(n["level"])
            except (LevelError, OSError) as problem:
                self.status.configure(text=str(problem))
                return
            self._plant(n)
            self._best = n["best"]
            self._tell_level()
            if n["level"] not in self.judged:
                threading.Thread(target=self._judge, args=(self.level,), daemon=True).start()
        if n["best"] != self._best:
            self._best = n["best"]
            self._tell_level()
        self._refresh(n)

    def _judge(self, level: Level) -> None:
        report, notes = judge(level)
        self.news.put(("judged", (level.key, report, notes, rhythm(level, report))))

    # --- the tree ---

    def _plant(self, n: dict) -> None:
        """A new level: everything that is in it."""
        level, tree = self.level, self.tree
        tree.delete(*tree.get_children())
        self._shown.clear()
        place = lambda t: f"{t.x:g}, {t.y:g}"

        def add(parent: str, key: str, text: str, where: str = "", state: str = "", is_open: bool = False) -> None:
            tree.insert(parent, "end", key, text=text, values=(where, state), open=is_open)
            self._shown[key] = where, state

        def group(key: str, text: str, things, name, is_open: bool = False) -> None:
            if things:
                add("level", key, text, "", str(len(things)), is_open)
                for i, t in enumerate(things):
                    add(key, f"{key}{i}", name(i, t), place(t))
        add("", "level", level.name, f"{level.width} x {level.height}", level.key, True)
        add("level", "camera", "Camera")
        add("level", "monkey", "Monkey")
        foes = [t for t in level.things if t.kind in Foe.SIZE]
        group("foe", "Animals", foes, lambda i, t: FOES.get(t.kind, t.kind), True)
        picks = [t for t in level.things if t.kind in PICKUPS]
        self._picks = [f"{PICKUPS[t.kind][0]}{sum(o.kind == t.kind for o in picks[:i])}" for i, t in enumerate(picks)]
        for kind, text in (("G", "Golden bananas"), ("b", "Bananas"), ("h", "Hearts")):
            group(PICKUPS[kind][0], text, [t for t in picks if t.kind == kind], lambda i, t: f"{PICKUPS[t.kind][1]} {i + 1}", kind == "G")
        if level.tracks:
            add("level", "raft", "Rafts", "", str(len(level.tracks)), True)
            for i, t in enumerate(level.tracks):
                add("raft", f"raft{i}", f"Raft {i + 1}", "", f"track {abs(t.bx - t.ax) + abs(t.by - t.ay):g}")
        group("checkpoint", "Checkpoints", level.of("C"), lambda i, t: f"Totem {i + 1}", True)
        group("sign", "Signs", [t for t in level.things if t.kind.isdigit()], lambda i, t: f"{t.kind}: {level.signs[t.kind]}")
        group("lamp", "Lamps", level.of("*"), lambda i, t: f"Lamp {i + 1}")
        group("goal", "Goal", level.of("F"), lambda i, t: "Gate")
        add("level", "ground", "Ground")
        count = lambda kind: sum(column.count(kind) for column in level.cells)
        for key, text, number in (("solid", "Rock and soil", count(SOLID)), ("ledges", "Ledges", count(LEDGE)), ("crumble", "Crumbling", count(CRUMBLE)), ("thorns", "Thorns", len(level.thorns)),
                                  ("water", "Water", len(level.water)), ("vines", "Vines", len(level.vines)), ("springs", "Springs", len(level.springs))):
            if number:
                add("ground", key, text, "", f"{number} tiles")
        add("level", "theme", f"Background: {level.theme}", "", f"{len(n['layers'])} layers")
        for i, depth in enumerate(n["layers"]):
            add("theme", f"layer{i}", f"Layer {i + 1}", "", f"depth {depth:g}")
        add("level", "bits", "Particles")

    def _set(self, key: str, where: str, state: str) -> None:
        if self._shown.get(key) != (where, state):
            self._shown[key] = where, state
            self.tree.item(key, values=(where, state))

    def _refresh(self, n: dict) -> None:
        x, y, state, vx, vy = n["monkey"]
        self._set("monkey", f"{x:g}, {y:g}", f"{state}, {n['hearts']} of {n['most_hearts']} hearts")
        self._set("camera", "{:g}, {:g}".format(*n["camera"]), "")
        self._set("bits", "", str(n["bits"]))
        for i, (x, y, mood) in enumerate(n["foes"]):
            self._set(f"foe{i}", f"{x:g}, {y:g}", mood)
        if n["foes"]:
            self._set("foe", "", f"{sum(f[2] != 'gone' for f in n['foes'])} of {len(n['foes'])}")
        taken: dict[str, list[int]] = {}
        for key, is_taken in zip(self._picks, n["taken"]):
            self._set(key, self._shown[key][0], "taken" if is_taken else "")
            kind = key.rstrip("0123456789")
            taken.setdefault(kind, [0, 0])[0] += is_taken
            taken[kind][1] += 1
        for kind, (a, b) in taken.items():
            self._set(kind, "", f"{a} of {b}")
        for i, (x, y) in enumerate(n["rafts"]):
            self._set(f"raft{i}", f"{x:g}, {y:g}", self._shown[f"raft{i}"][1])
        for i, is_reached in enumerate(n["reached"]):
            self._set(f"checkpoint{i}", self._shown[f"checkpoint{i}"][0], "reached" if is_reached else "")
        if "crumble" in self._shown:
            self._set("crumble", f"{n['broken']} broken" if n["broken"] else "", self._shown["crumble"][1])
        # where the monkey is
        here = self.level.section(n["monkey"][0])
        for row in self.sections.get_children():
            tags = ("here",) if self.sections.item(row, "text") == here else ()
            if tuple(self.sections.item(row, "tags") or ()) != tags:
                self.sections.item(row, tags=tags)
        goal = self.level.of("F")[0].x
        share = max(0.0, min(1.0, (n["monkey"][0] - self.level.start[0]) / max(1.0, goal - self.level.start[0])))
        live = f"Now: {n['clock']:.1f} s, {100 * share:.0f}% of the way" + (f", back to the totem {n['lost']}x" if n["lost"] else "") + (", goal reached" if n["is_done"] else "")
        self.facts.configure(text=self._about + "\n" + live)

    # --- the numbers ---

    def _tell_level(self) -> None:
        level, judged = self.level, self.judged.get(self.level.key)
        best = self._best
        lines = [f"{level.name}   ({level.theme}{f', dark {level.dark:g}' if level.dark else ''})", f"Size {level.width} x {level.height} tiles, time star at {level.par:g} s",
                 f"{len(level.of('b'))} bananas, {sum(t.kind in Foe.SIZE for t in level.things)} animals, {len(level.of('C'))} checkpoints",
                 f"Best: {best['time']:g} s, {best['bananas']} bananas, {len(best['golds'])} of 3 golden" if best else "Best: not finished yet"]
        rows = [(name, first, wide, "", "", "") for name, first, wide in level.sections]
        told = [("The solver is looking at it ...", "")]
        if judged:
            report, notes, rows = judged
            jumps = sum(1 for _, j in report.route() if j.plan) if report.is_solved else 0
            lines.append(f"{'Can be finished' if report.is_solved else 'CANNOT BE FINISHED'}, {jumps} jumps, {len(report.places)} places to reach")
            told = [(f"{note.weight}: {note.text}", "bad" if note.weight == WRONG else "") for note in notes] or [("Nothing to complain about", "good")]
        else:
            lines.append("")
        self._about = "\n".join(lines)
        self.sections.delete(*self.sections.get_children())
        for name, *numbers in rows:
            self.sections.insert("", "end", text=name, values=numbers)
        self.notes.configure(state="normal")
        self.notes.delete("1.0", "end")
        for text, tag in told:
            self.notes.insert("end", text + "\n", tag)
        self.notes.configure(state="disabled")

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    Window().run()
