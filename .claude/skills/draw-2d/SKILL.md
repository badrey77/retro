---
name: draw-2d
description: Draw characters, animals, objects, scenery and whole worlds for Bananas & Glory 2D with the code-only art framework in bananas-and-glory-2d/art. Use this skill whenever somebody wants something new to look at in the 2D game, or wants a drawing changed, animated, recoloured or fixed - "draw a crocodile", "the monkey looks odd when it runs", "make a desert world", "add a treasure chest", "the background is too busy" - even if they do not mention the framework, and before writing any Pen, Rig, Paint or Theme code.
---

# Drawing for Bananas & Glory 2D

Every picture is made by code; there are no image files. You describe outlines and surfaces. The framework adds light from the upper left, violet shadows, grain and an ink line. So your work is the part a machine cannot do: a clear shape, a character, good movement.

All commands run in `bananas-and-glory-2d` with its own Python, `.venv\Scripts\python` (see its README if `.venv` is missing).

## The loop

You cannot judge a drawing from its numbers. Draw, look, mend, and look again; two or three rounds are normal.

1. Look at a relative of what you need: `gallery/monkey.py` (hero), `gallery/animals.py`, `gallery/things.py` (objects), `gallery/jungle.py` (a world). Copy its structure.
2. Write the drawing, and register it (see *Where things go*).
3. `python -m tools.sheet <name>` (or several names and `--out pictures/page.png` for one page of objects), then open `pictures/<name>.png` with the Read tool. It shows the drawing large on light and dark, in game size, as a silhouette, and every clip of a figure.
4. Go through *What to look for*. Mend, and repeat.
5. `python -m tools.level jungle-1 --at 20` shows how the game looks with it, and `python -m unittest` must still pass.

## Coordinates

- `y` points **up**. Things stand on `y = 0`, with their middle at `x = 0`. Pickups have their middle at `(0, 0)`.
- A tile is 64 units. The monkey is 84 high without its hair, a boar 62, a snake 40. On the usual screen a unit is 0.83 pixels, so nothing smaller than 2 units will be seen.
- Everybody faces **right**; the engine mirrors them.

## The pen

```python
from art import Paint, Pen, blob, capsule, ellipse, leaf, ribbon

def snail_shell() -> Pen:
    p = Pen()
    p.shape(blob((-20, 2), (-17, 24), (0, 34), (18, 22), (19, 2)), Paint((214, 128, 74), grain=(6, 6, .2)))
    p.shape(ribbon(((-12, 8), (-6, 24), (8, 22), (6, 10), (-2, 12)), (1, 3, 1)), (140, 70, 52), inside=True)
    return p
```

`shape(outline, paint)` fills an outline and gives it light and an ink line. The options that matter:

- `inside=True`: a marking on the shape before it (belly, stripes, patches). It is cut off at the edge and **lit together** with that shape, so it looks painted on, not glued on. Draw it larger than needed and let the edge cut it.
- `line=0`: no ink line. Use it for small marks such as mouths and brows. Inner details want 1.2 to 1.6, outer lines 2.2 to 3.
- `soft=`, `opacity=`: for glow, haze and light.

`Paint(color, volume, grain, bottom, glow)`: `volume` 1 is round, 0 flat, 1.3 puffy. `grain=(wide, high, strength)` is the texture: fur `(3, 9, .16)`, bark `(4, 18, .3)`, stone `(8, 7, .25)`, planks `(16, 3, .25)`. `bottom` is a second colour towards the lower end. A plain `(r, g, b)` works wherever a paint does.

Outlines: `blob(points...)` is what you need most, a soft curve through 5 to 8 points. Also `ellipse, circle, box, capsule` (limbs), `ribbon` (strokes with changing width), `leaf` (pointed), `drop, star, spikes` (crests), `rounded` (soft corners), and `moved, turned, scaled, flipped, bent, wobbly`. Signatures are in `art/shapes.py`; it is short, read it.

`pen.add(other, x, y, size, turn, flip)` puts one drawing into another.

## Figures

A `Rig` has **bones** (joints), **parts** (drawn around the joint of their bone) and **clips** (movement). Read `make_boar` in `gallery/animals.py` before the first one; it is the best small example.

- Parts of one *group* share their ink line, so a thigh and a shin grow together. Put whatever should have a line against its neighbour into another group. Higher groups lie in front.
- From back to front: tail and far limbs, body, near legs, head, near arm. Give far limbs a darker colour, or both legs become one lump.
- A limb hangs down from `(0, 0)`. Positive degrees turn counter-clockwise, which swings it **forward**, to the right. An arm raised in front (90 to 180) covers the face; raise the near arm **backwards** (-100 to -150).
- A clip is a function of time from 0 to 1, made of `sin(t * tau)`, or a dict of poses. A loop must end where it begins; sines do that by themselves.
- What makes movement alive: the body bobs twice per step; tail, ears and scarf follow **later** (`sin(a - 1)`, `sin(a - 2)`); a little stretch through the fourth value of a pose, 1.03 in the air and 0.97 on the ground.
- Animals need the clips `calm`, `angry`, `tired`. The monkey needs `stand, run, jump, fall, climb, spin, hurt, cheer`.

## What to look for

On the page, in this order:

1. **Silhouette**: would a child name it? If not, exaggerate the one thing that makes the animal: tusks, beak, ears, neck. This matters more than any detail.
2. **Game size**: can you see where it looks? Eyes are large here, 4 to 6 units in radius, with a white spot, and nothing competes with them.
3. **Proportions**: head a third to a half of the height, short legs, big feet. Realistic proportions look thin and cold beside the monkey.
4. **Colour**: one main colour, one light belly, one accent. Saturated and warm for whatever matters: bananas are yellow, danger is red or violet with sharp tips. Keep other things away from plain yellow and from thorn violet, because players learn those.
5. **Joints**: gaps or double lines while it moves? Let parts overlap by a radius, or put them into one group.
6. **On dark and on light**: does it stand out from both?

Typical faults: eyes too small; everything in one brown; shapes of 20 points, which look lumpy (take fewer); details nobody can see; symmetrical poses, which look dead.

## Where things go

| What | File | Then |
|---|---|---|
| Animal | `gallery/animals.py`, `make_...() -> Rig` | add it to `RIGS` and, with its letter, to `LETTERS` in `gallery/__init__.py`. How it behaves, and its letter on the map, belong to the engine: `LEGEND` and `ANIMALS` in `engine/level.py`, `Foe` in `engine/world.py`, `NAMES` in `engine/critic.py` if it stands on the ground, and `Foe.SHARP` if nobody may jump on it: such an animal wears thorn violet with red tips, like the snail. `make_frog` shows all of it |
| Object in every world | `gallery/things.py` | add it to `DRAWINGS`, and to `FOR_ENGINE` if the engine shows it |
| Plant or stone of one world | that world's file | add it to its `DRAWINGS` and as a `Prop` in `make_theme` |
| A whole world | a new file | read `references/new-world.md` first |

Without an entry in `DRAWINGS`, `tools.sheet` does not know the drawing. Text in code and README is plain, slightly dry English, like the rest of the repo.
