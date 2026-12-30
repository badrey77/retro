# Bananas & Glory

You are a monkey. There are bananas, and there is everybody who lives where the bananas are.
A 3D platformer in Python with pygame, moderngl and numpy; there are no asset files, everything you see and hear is made by the code.

## Worlds

| World | | Who runs after you |
|---|---|---|
| **The Jungle** | Vines, logs, rafts over the river | Snakes, boars, and a tiger |
| **The Cave** | Crystals, crumbling stones, no daylight | Bats, spiders, rats, and a bear that was asleep |
| **The Desert** | Sinking sand, thorns, old temples | Scorpions, vultures, hyenas, and the lion |
| **The North Pole** | Slippery ice, falling icicles, northern lights | Penguins, wolves, owls, and a white bear |
| **The Volcano** | Lava, jets of fire | Burning lizards, fire bats, raptors, and a dinosaur |

Each world has three stages. The third one is a chase: something big comes after you, from the first step to the last.
The first stage of every world is open from the beginning; the others open one after the other.

A stage has three stars: for reaching the goal, for all three golden bananas (they lie off the way), and for a good time.

## Play

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python main.py

| | Keyboard | Gamepad (Xbox names) |
|---|---|---|
| Run | Arrow keys or WASD | Left stick or D-pad |
| Jump, and again in the air | Space (hold it to jump higher) | A |
| Spin | X, Ctrl or Shift | X, B or RB |
| Pause | Esc | Menu |

WASD means the place of the keys, so it is ZQSD on a French keyboard. M switches the sound off, F11 fills the screen.

- Vines: jump at one, and jump again to let go. Best when it swings forward.
- Jump on animals or spin at them. Scorpions sting upwards: spin only. Burning lizards are too hot to touch: jump only.
- Totem poles are checkpoints. Losing the last heart leads back to the last one, and so does every mistake while you are hunted.
- 25 bananas heal a heart.
- *Relaxed* on the title screen gives five hearts instead of three, and slower hunters.

The best results are kept in `bananas-and-glory-scores.json` next to the game.

## How it is made

- `monkey/game`: the rules, 120 steps a second, without pictures or sound. `stages.py` has the stages, written with the tools in `builder.py`.
- `monkey/game/bot.py`: a machine that can play every stage. It plays behind the menu, and in the tests it proves that no stage is impossible.
- `monkey/view`: the renderer (shadows, sky, lava), the scenery, and the animals, which are put together from balls and rods.
- `monkey/music.py`, `monkey/synth.py`, `monkey/audio.py`: seven tunes and all noises.

Tests: `.venv\Scripts\python -m unittest`. One portable file: install `requirements-build.txt` and run `python build.py`.
