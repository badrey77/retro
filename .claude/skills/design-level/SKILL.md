---
name: design-level
description: Design, check and improve platformer levels for Bananas & Glory 2D, which are text maps in bananas-and-glory-2d/levels. Use this skill whenever somebody asks for a new level or stage, wants one made easier, harder, longer or less boring, says that a jump is impossible or unfair, wants to place bananas, animals, secrets or checkpoints, or asks for a plan of several levels - even a casual "add two more levels" - and before editing any file in levels/.
---

# Designing levels for Bananas & Glory 2D

A level is a text file. A solver plays it with the real physics and tells you what cannot be done. What it cannot tell you is whether it is **fun**; that part is yours, and most of this page is about it.

Commands run in `bananas-and-glory-2d` with `.venv\Scripts\python`.

## The loop

1. Look at the neighbours: `python -m tools.level` lists all levels with their rhythm. Find out what the player knows already, and read one of the files.
2. **Plan in words first** (below): one idea, and a table of sections.
3. Write the map, section by section.
4. `python -m tools.level <name>`; mend everything that is `WRONG`, think about everything that is `careful`.
5. Open `pictures/<name>.png` with the Read tool. Green dots can be stood on, the white line is one way to the goal, red circles cannot be reached. Look at two or three places with `--at <column>`, in the size of the game.
6. `python -m unittest` must pass: it checks all levels.

## The file

```
name: Over the River
theme: jungle
par: 60
sign 1: Hold Space to jump higher
pad 1: Hold {A} to jump higher

--- the near bank
.......bb......
......b..b.....
..P.1......s...
###############
###############

--- two rafts
...
```

A sign that names a key needs a `pad` line as well, for somebody with a gamepad: `{A}`, `{X}`, `{B}` become the names of the buttons.

Sections are joined from left to right with their **last lines at the same height**. Keep them 15 to 30 columns wide: short rows are easy to get right, and a section can be moved or replaced as a whole. Lines may end early, air is added; so check that the **ground** rows reach the full width. The floor should be at the same row at both sides of a border between sections, unless you want a step.

| | | | |
|---|---|---|---|
| `#` ground | `=` ledge, jump up through it | `%` crumbles half a second after a step | `.` air |
| `^` thorns (also hanging) | `~` water, costs a heart | `\|` vine to climb | `o` spring |
| `m---` raft, 2 wide, with its track; `:` for up and down | `P` start | `F` goal | `C` checkpoint |
| `b` banana | `G` golden banana, exactly 3 | `h` heart | `1`-`9` signs |
| `s` snake, walks | `B` boar, charges, wants 8 tiles | `f` bat, up and down 1.4 | `t` toucan, to and fro 2.6 |
| `j` frog, leaps 3 up on the spot every 2.4 s | `w` spider, drops when somebody is within 4.5 | `k` crystal snail, slow: spin only | `*` lamp, lights 5 tiles around |

`python -c "from engine.level import LEGEND; print(LEGEND)"` prints the letters that exist now, if this table has grown old. Animals, signs, `P`, `C` and `F` stand **in the row directly above the ground**. The goal is 3 tiles high and wide.

**Caves.** `roof: 2` in the head fills the air above every section with rock, and adds 2 rows above the highest; so the rows you write for a section are the height of that cave. Change it from section to section, and leave 7 free rows or more where people jump twice.

**Darkness.** `dark: 0.84` in the head. The monkey carries a small light; lamps, checkpoints, golden bananas and the goal shine, and bananas and animals glimmer. Put a lamp wherever somebody has to land, 12 to 16 tiles apart, and let bananas mark the way between them. Darkness hides the scenery, never a danger: no thorns outside the light.

**Spiders** hang 1 or 2 rows below a ceiling. With 7 free rows below one can run through; with 4 one has to wait until it has dropped. Both are good, but say which by showing the first one over safe ground.

Make the map 13 rows high or a little more: the screen shows 13.5 rows and 24 columns. Use 16 to 24 rows when the level climbs. Put 2 to 4 rows of ground or water at the bottom, so that the picture does not end in the air.

## What the monkey can do

Widest gap in empty tiles between two edges, measured by `python -m tools.reach`:

| landing | single jump | double jump |
|---|---|---|
| 4 lower | 7 | 11 |
| same height | 5 | 10 |
| 2 higher | 4 | 9 |
| 3 higher | 3 | 8 |
| 5 higher | - | 6 |

These are limits for perfect timing. Ask for less:

- **easy**: gap 2 to 3, step 1 to 2. **Normal**: 4, or 6 to 7 with the double jump. **Hard**: 5, or 8. Never the limit itself.
- A spring lifts 6.6 tiles. A wall of 6 cannot be jumped over: a good reason for a vine or a spring.
- It is 0.54 wide and 1.2 high: a passage needs 2 free rows. It runs 7.4 tiles a second, so a screen passes in three seconds.

## What makes a level good

**One idea per level.** Not "jungle with things in it", but "rafts that leave without you". Everything else supports it.

**Teach, test, twist, rest.** Show the idea where failing costs nothing (a raft over solid ground, a crumbling bridge over a ditch one can climb out of). Ask for it over water. Combine it with something known: an animal, a gap, a second raft. Then give a calm stretch with bananas. This curve is why a level feels fair and still grows:

| section | role | danger |
|---|---|---|
| 1 | arrive, a gift | 0 |
| 2 | teach the idea | 0 |
| 3 | test it | 1 |
| 4 | rest, a secret | 0 |
| 5 | twist | 2 |
| 6 | checkpoint, rest | 0 |
| 7 | the great test | 3 |
| 8 | home, celebration | 0 |

**Bananas talk.** An arc of three over a gap shows the jump and where to take off. A line leads the eye to the next ledge. One that is almost in reach says "there is a way up here". Never lead anybody into danger with them: trust is hard to win back. 40 to 80 in a level.

**Golden bananas ask for one more look.** One easy to see but hard to reach, one behind something (above the screen, under the ledge, back to the left), one that wants the level's idea used in an unexpected way. Spread over the level, and all with a way back.

**See before you leap.** The landing must be on the screen at take-off: no drop of more than 7 rows into the unknown, unless a row of bananas marks it. Enemies come into view at least 6 tiles before they can hurt.

**Falling is a price, not a wall.** Checkpoints every 40 to 70 tiles and right before the great test, with five quiet tiles around them.

**Use the height.** A level on one line is a corridor. Offer a low way that is safe, and a high one that is quicker or richer.

**Never the same twice.** If two sections could be swapped without anybody noticing, one of them goes.

## Planning several levels

Give every level of a world its own idea, and let each use the ideas before it: 1 running and jumping, 2 rafts and height, 3 vines and crumbling ground, 4 everything at speed. Name them `<theme>-<number>.txt`. `par` (seconds for a fast run) is about a fifth of the width plus 10.

Read `references/patterns.md` for building blocks that work, if you want a start for a section or something feels stale.

## When something is wrong

- *cannot be reached*: count the rows and compare with the table. Often a thing floats one row too high, or a ledge lies 6 above the floor.
- *no way back*: a pit that neither kills nor lets out. Fill it with `~`, or add a step or a vine.
- *an animal near a checkpoint*: move the animal, not the checkpoint.
- *no way back* below crumbling ground: the stones grow back. Leave the steps out of the cellar under open air, or hang a vine below a ledge.
- The solver does not know animals, and it can stand on crumbling ground as long as it likes. So look yourself whether a jump over a boar has room for the boar, and never ask for waiting on `%`.
