# Dust & Glory

An arcade shootout in the old west. The camera rides by itself; you aim, fire and reload.
Python, pygame and moderngl; there are no asset files, everything you see and hear is made by the code.

## The story

One ride in five chapters. Whoever wins a chapter goes on to the next: the points count on, the lives are full again.

1. **One day in Redwater**: the town, street by street, and Silas Crow at noon.
2. **The gold train**: riders beside the train, bandits on the roofs, and Iron Mary behind a Gatling gun.
3. **Bounty hunter**: three posters, three crowds, other faces every time. Alive pays three times as much as dead.
4. **Escape from Fort Grimm**: out of the cell, past the searchlights, through a gate that only dynamite opens, and away on a wagon.
5. **One against one**: five duels. One is slow, one twitches, two are twins, one steps aside, and the Preacher is simply fast.

*Chapters* on the title screen begins again with any chapter that was reached before.
*Two players* is a duel on one machine: one bell and two buttons, first to three. The left one has A, the right one L, or a gamepad each.

## The first chapter

1. **Main Street**: over the roofs and down between the houses.
2. **Bank of Redwater**: behind the water trough, with a banker who is held as a shield.
3. **Grand Hotel, first floor**: up to the balcony, with the whole street below.
4. **The Saloon**: through the swinging doors. The lamp hangs on one rope.
5. **High noon**: Silas Crow, twelve metres, one bell.

The last bandit of every part falls in slow motion, seen from the side.

## Play

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python main.py

| | Mouse | Gamepad (Xbox names) |
|---|---|---|
| Aim | mouse | left stick |
| Fire | left button | RT, RB or A |
| Reload | right button, R or Space | LT, LB, X or B |
| Pause | Esc | Menu |

M switches the sound off, F11 fills the screen.

## Rules

- Six shots, then reload. You can reload earlier.
- A ring closes around everybody who aims at you, from green to red. When it has closed, he fires.
- Head 300, body 100, 100 more if you are quick. The gun out of the hand 500: he gives up. A hat brings 200, but he is still there.
- Four hits in a row without a miss raise the multiplier, up to five times. The levels count 1, 1.5 and 2 times.
- People with their hands up are friends. Hitting one costs a life and 1000 points.
- Red boxes explode, bottles, lanterns and melons bring points, a golden horseshoe is a life.
- In the duel, keep the cross in the holster at the bottom until the bell. Whoever moves earlier starts again.
- In the prison, every lantern that you shoot makes the guards slower to aim.
- Bosses have a bar at the top; the head counts double.
- After the last life nine seconds are left to continue, for half of the points.

The ten best rides are shown with three letters; they are kept in `dust-and-glory-scores.json` next to the game.

## How it is made

- `dust/game`: the rules, without any graphics. `script.py` is the day in Redwater and `chapters.py` the rest of the story, scene by scene: the way of the camera and who waits where. `town.py` holds the houses and what stops a bullet, `people.py` and `poses.py` the people, `duel.py` the duel.
- `dust/view`: the pictures. `town.py`, `figure.py` and `things.py` build the shapes, `effects.py` smoke and splinters, `director.py` finds a free place for the camera when the last one falls.
- `dust/audio.py`, `dust/music.py`: shots, bells and three tunes, all from formulas.
- `dust/scenes`: title, story, shootout, duel, result, best list.

Tests: `python -m unittest`. One portable file: `pip install -r requirements-build.txt`, then `python build.py`.
