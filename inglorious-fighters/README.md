# Inglorious Fighters

A 3D fighting game in the spirit of the first polygon fighters: one against one, three buttons, a ring you can fall out of.
Python, pygame and moderngl; there are no asset files, everything you see and hear is made by the code.

## The fighters

- **Ren**, karate: no weakness, good for a start.
- **Mara**, kickboxing: fast, with strong kicks (a second kick becomes a spinning heel kick) and little health.
- **Bruno**, wrestling: slow and heavy. Dropkick, lariat, suplex, and with forward, guard and punch the giant swing, which can throw somebody out of the ring.
- **Vera**, boxing: only fists, on both buttons. Fast combinations and little reach.
- **Nilo**, capoeira: low stance, wheel kicks with the hands on the floor, a flip kick (`d > f + K`) and heels that come rolling over (`f > f + K`).
- **Madam Wen**, kung fu: quick palms. With forward, guard and punch she shows guests out of the ring.

## The arenas

Mountain temple, Neon rooftop, Saturday hall, Frozen harbour, Palm beach and Bamboo garden. The rings are between 9 and 12 metres wide: on the small ones a push out of the ring decides more rounds. After the fighters you choose the arena; the home of the opponent comes first.

"Moves and keys" lists all moves of each of them in five sections: normal moves (a button, or a direction and a button), unique moves (down and forward at once, such as `d/f + P > P`), special moves (`d > f + P`, `f > f + P`, `f > f + K`), combos (`P > f + K > K`) and throws.

## Fight them all

Choose a fighter and a level, and beat the other five, each in their own arena and each a little better than the one before. Before and after every fight the two have something to say to each other, on a comic page with the real figures. Health and time left bring points, a round without a scratch brings more, and the levels count 1, 1.5 and 2 times. After a defeat nine seconds are left to continue, for half of the points. The ten best results are kept with three letters in `inglorious-fighters-scores.json` next to the game; whoever has beaten everybody gets a star in the selection.

## Practice

Three displays can be switched on and off, with the keys or in the pause menu: the list of moves (F1), the pressed buttons with the frames they were held (F2) and the frame data (F3): startup, frames in which it hits, recovery, the measured advantage after a hit or a guarded blow, and a bar that shows what both fighters did in every frame.

## Play

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python main.py

Against the computer (easy, normal, hard), two players on one machine, or practice without a clock. Two rounds win the match; a round takes 45 seconds.

| | Move | Punch | Kick | Guard |
|---|---|---|---|---|
| One player | arrows | S | D | A |
| Two players: first | W A S D | G | H | F |
| Two players: second | arrows | O or keypad 2 | P or keypad 3 | I or keypad 1 |
| Gamepad (Xbox names) | stick or D-pad | X | Y or B | A, LB or RB |

Keys count by their place, so on a French keyboard one player uses Q S D. The game shows the right letters under "Moves and keys".

Tap forward or back twice to dash, tap up or down to step aside, hold up to jump, hold down to crouch.

## Rules of the fight

- Moves hit high, middle or low. Standing guard stops high and middle, crouching guard stops low, and high ones pass over whoever crouches.
- Guard and punch together, close to the opponent, is a throw. No guard stops it; crouch, hit first, or press the same buttons at once to break free.
- Hitting somebody who is just attacking is a counter: more damage.
- Many heavy moves knock down. Whoever is in the air can be hit again, for less and less damage.
- Outside the ring the round is lost.

## How it is made

- `brawl/fight`: the rules, sixty steps a second, without any graphics. `skeleton.py` turns a pose into a body, `poses.py` and `moves.py` hold everything they can do, `style.py` who does what, `throw.py` the throws. Whether a blow lands is decided by where fist and body really are.
- `brawl/ladder.py`, `brawl/story.py`, `brawl/scores.py`: the way through all opponents, what they say, the best list. `brawl/view/comic.py` draws the pages.
- `brawl/places.py`: the arenas and their size.
- `brawl/view`: the arenas (`arena.py`, `arenas.py`), the figures, light, camera and displays.
- `brawl/scenes`: title, fight and menus.

Tests: `.venv\Scripts\python -m unittest`. One portable file: install `requirements-build.txt` and run `python build.py`.
