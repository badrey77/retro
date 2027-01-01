# Bananas & Glory 2D

The monkey again, this time from the side. So far this is the workshop and not yet the game: an art framework, an engine, and five levels in two worlds.
Python with pygame, moderngl and numpy. There are no pictures in the folder; everything you see is drawn by the code.

## Play

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python main.py

`main.py jungle-2` begins with that level.

| | |
|---|---|
| Run, climb | Arrow keys or WASD (by place, so ZQSD on a French keyboard) |
| Jump, and again in the air | Space (hold it to jump higher) |
| Spin | X, Ctrl or Shift |
| Again, next level, previous level | R, N, B |
| Pause, full screen | Esc, F11 |

No sound, menus, gamepad or scores yet.

## The levels

| | |
|---|---|
| First Bananas, Rafts Don't Wait | The jungle: running, jumping, rafts |
| Mind Your Head | The cave: spiders that drop on their threads |
| Thin Floors | The cave: stones that break, and one that should |
| Lights Out | The cave: darkness, with a few lamps in it |

## The workshop

- `art`: the framework. `Pen` makes outlines into pictures with light, grain and ink lines; `Rig` puts them on bones and moves them; `Tileset` makes ground.
- `gallery`: what was drawn with it. The monkey, seven animals, all objects, the jungle and the cave.
- `engine`: levels from text files, physics, rules, camera and renderer. `solver.py` plays a level with the real physics and knows what can be reached; `critic.py` says what is impossible, unfair or dull.
- `levels`: the maps. `engine/level.py` explains the letters.

| Tool | |
|---|---|
| `python -m tools.sheet frog` | A page with one drawing: large, in game size, as a silhouette, with every movement. Without a name: an overview |
| `python -m tools.level jungle-1` | Checks a level, and draws all of it with the places that can be reached. `--at 40` shows column 40 as in the game |
| `python -m tools.reach` | Measures how far the monkey can jump |

The pages are written to `pictures`.

## The skills

`.claude/skills` in the repository has two skills for Claude Code. `draw-2d` is for characters, objects and worlds, `design-level` for levels. Ask for "a crocodile" or "a level with crumbling bridges", and they are used.

Tests: `.venv\Scripts\python -m unittest`
