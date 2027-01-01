# A new world

A world is a file in `gallery/` with `make_theme() -> Theme` and `DRAWINGS`. `gallery/jungle.py` is the model for the open air, `gallery/cave.py` for a world with a roof, and for taking over pieces of the jungle in other colours (`ledge`, `raft`, `vine`, `crumbling`, `grass_cap` have parameters for them); the fields are explained in `engine/theme.py`. Afterwards add it to `THEMES` and `DRAWINGS` in `gallery/__init__.py` and its name to `THEMES` in `engine/level.py`. The menus need a name and a line of text in `WORLDS` in `game/scenes.py`, and the ears a tune of the same name in `TUNES` in `game/music.py`.

## Decide the colours first

Write down five colours before you draw: sky, mist, ground, top of the ground, accent. The rule behind every readable platformer is:

> **The background is pale and cool, the way is dark and warm, whoever moves is bright.**

Squint at a close-up (`tools.level <level> --at <column>`): the edge of the ground and the monkey have to jump out. If the background competes, move its colours towards the mist, lower its `volume` to 0.3, and remove details before you touch the foreground. It has no ink line (`Pen(line=0)`) for the same reason.

## Layers

All are as wide as `WIDE` (1600 units) with `Pen(line=0, wrap=WIDE)`, which makes them repeat without a seam: what sticks out at one side appears at the other. Density 0.8 to 1.0 is enough; more does not fit on a page of 2048 pixels.

| depth | What | How |
|---|---|---|
| 0.05 to 0.1 | horizon: hills, dunes, icebergs | two or three flat shapes; heights from sines with whole numbers of waves, or there is a step at the seam |
| 0.15 to 0.2 | far objects | almost mist, volume 0.3, 12 to 16 of them |
| 0.3 to 0.35 | nearer objects | 8 to 10, larger, a little stronger |
| 0.4 | light: shafts, snow haze, heat | soft, opacity 0.15 to 0.3 |
| 0.5 | low growth | covers the feet of everything behind |
| 1.35 | close to the camera, upper edge only | dark, `soft=3.5`, unlit. Never where somebody plays. `Layer(..., hangs=True)`, or it sinks into the picture when the camera climbs |

The screen is 864 units high; the ground usually covers the lowest 200. Levels may climb 10 tiles above the first screen, and the layers sink while they do: whatever should have no upper end, like the pillars of the cave, must be 1230 high. And everything needs a foot that reaches below 0, or it floats.

## Ground

`Tileset(fill, cap, ink)`:

- `fill`: a pen with `wrap=(4 * TILE, 4 * TILE)`. First a flat box that is larger than the area (volume 0, a faint grain), then 30 or so stones, crystals or layers, then crumbs. Quiet! Nobody should mistake it for something to stand on.
- `cap(number, left, right)`: what lies on top, for one tile from `(0, 0)` to `(TILE, 0)`. At `x = 0` and `x = TILE` everything must have the same height and slope in every variety, because any cap can follow any other. Draw markings past the borders and let the edge cut them. With `left` or `right` it hangs 6 units over the end. Use `lit=False`: light would show every border.

Make snow thick and round, sand thin with slow waves, stone without any overhang.

## Pieces

`ledge`, `crumble`, `raft`, `thorns`, `vine` have to be recognised at once from the other worlds: change the material, keep the shape. Thorns stay pointed and violet or icy with a red tip; crumbling ground always shows cracks; ledges are thin and bound with rope.

Props: 8 to 10, the small ones often (`weight` 1 to 2), the large ones seldom. Nothing that could be taken for a platform, and only low flowers `in_front`.
