# Bananas & Glory 2D

The monkey again, this time from the side: a platformer with two worlds and five levels.
Python with pygame, moderngl and numpy. There are no pictures or recordings in the folder; everything you see and hear is made by the code.

## The levels

| | |
|---|---|
| First Bananas, Rafts Don't Wait | The jungle: running, jumping, rafts |
| Mind Your Head | The cave: spiders that drop on their threads |
| Thin Floors | The cave: stones that break, and one that should |
| Lights Out | The cave: darkness, with a few lamps in it |

The first level of each world is open from the beginning; the others open one after the other. Each has three stars: for the goal, for all three golden bananas (they may be collected over several runs), and for a good time.

## Play

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python main.py

| | Keyboard | Gamepad (Xbox names) |
|---|---|---|
| Run, climb | Arrow keys or WASD | Left stick or cross |
| Jump, and again in the air | Space (hold it to jump higher) | A |
| Spin | X, Ctrl or Shift | X, B or RB |
| Pause | Esc | Menu |

WASD means the place of the keys, so it is ZQSD on a French keyboard. M switches the sound off, F11 fills the screen.
*Relaxed* on the title screen gives five hearts instead of three. `main.py jungle-2` begins with that level at once, without the title.

The results are kept in `bananas-and-glory-2d-scores.json` next to the game.

## The workshop

Beside the game a second window is always open: the scene as a tree, with every animal, banana and raft and what it is doing, and below it the numbers of the level, its sections, and what the critic says about it. Closing it only makes it small; it goes when the game goes. `main.py --no-ide` leaves it out, and so does the packed game.

- `art`: the framework. `Pen` makes outlines into pictures with light, grain and ink lines; `Rig` puts them on bones and moves them; `Tileset` makes ground.
- `gallery`: what was drawn with it. The monkey, seven animals, all objects, the jungle and the cave.
- `engine`: levels from text files, physics, rules, camera and renderer. `solver.py` plays a level with the real physics and knows what can be reached; `critic.py` says what is impossible, unfair or dull; `bot.py` plays behind the menus.
- `game`: the screens, the music, the gamepad and the results.
- `ide`: the window beside the game.
- `levels`: the maps. `engine/level.py` explains the letters.

| Tool | |
|---|---|
| `python -m tools.sheet frog` | A page with one drawing: large, in game size, as a silhouette, with every movement. Without a name: an overview |
| `python -m tools.level jungle-1` | Checks a level, and draws all of it with the places that can be reached. `--at 40` shows column 40 as in the game |
| `python -m tools.reach` | Measures how far the monkey can jump |

The pages are written to `pictures`.

## The skills

`.claude/skills` in the repository has two skills for Claude Code. `draw-2d` is for characters, objects and worlds, `design-level` for levels. Ask for "a crocodile" or "a level with crumbling bridges", and they are used.

Tests: `.venv\Scripts\python -m unittest`. One portable file: install `requirements-build.txt` and run `python build.py`.
