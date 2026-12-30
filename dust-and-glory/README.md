# Dust & Glory

An arcade shootout in the old west. The camera rides by itself; you aim, fire and reload.
Python, pygame and moderngl; there are no asset files, everything you see and hear is made by the code.

## The story

One ride in nine chapters and thirty stages. Whoever wins a chapter goes on to the next: the points count on, the lives are full again.

1. **One day in Redwater** (stages 1 to 5): the town, street by street, and Silas Crow at noon.
2. **The gold train** (6 to 9): riders beside the train, bandits on the roofs, and Iron Mary behind a Gatling gun.
3. **Bounty hunter** (10 to 12): three posters, three crowds, other faces every time. Alive pays three times as much as dead.
4. **The Silver Star Mine** (13 to 16): in the dark, the lamp shines where you aim. A runaway cart whose switches have to be shot, a cave that falls down, and Big Otto on a steam drill with one open valve.
5. **Escape from Fort Grimm** (17 to 20): out of the cell, past the searchlights, through a gate that only dynamite opens, and away on a wagon.
6. **The River Queen** (21 to 23): dynamite that can be shot in the air, a card table with three cheats, and Captain Duval's cannon.
7. **Hollow Creek** (24 to 26): a sandstorm, ghosts that only the lightning shows, and Professor Mirage with four mirror images.
8. **The siege of Redwater** (27 to 29): stop the torches, a rifle with a scope in the church tower, and your own Gatling gun.
9. **One against one** (30): five duels. One is slow, one twitches, two are twins, one steps aside, and the Preacher is simply fast.

Every chapter begins with a scene, acted by the figures of the game, and the story has a finale. *Story* on the title screen can begin again with any chapter that was reached before.

## More modes

- **Arcade**: all thirty stages without a break, and the same plain revolver for everybody.
- **Time attack**: the clock is your life. A hit brings seconds, a head more, a perfect stage five; being hit costs five.
- **Survival**: stages from everywhere in any order, and they fire sooner and sooner. Three perfect stages bring a star back.
- **Most wanted**: only the big names, one after the other, and two duels. Whoever is quick is paid more.
- **Two players**: a duel on one machine, one bell and two buttons, first to three. The left one has A, the right one L, or a gamepad each.

Every mode has its own best list. A perfect stage has no miss and no wound.

## The armory

A hundred points pay a dollar, in every mode. Six guns are for sale: Peacemaker, Schofield (loads fast), Two Navies (twelve shots), Dragoon (hurts bosses twice as much), Coach gun (hits everybody in a circle, friends too) and Yellow Boy (fifteen rounds). Each has four upgrades with three levels: loading, rounds, powder and sights. A leather vest brings up to two more stars. What was bought is kept, and it counts in every mode but Arcade.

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
- Whatever flies at you can be shot before it arrives. Dynamite takes its owner along if you are quick.
- With the scope, marks at the edge show where somebody aims. The Gatling gun never runs empty, but it gets too hot.
- After the last life nine seconds are left to continue, for half of the points. A ride has three continues; time attack, survival and most wanted have none.

The ten best rides of each mode are shown with three letters; they are kept, with money and guns, in `dust-and-glory-scores.json` next to the game.

## How it is made

- `dust/game`: the rules, without any graphics. `script.py`, `chapters.py` and `road.py` tell the story, scene by scene: the way of the camera and who waits where. `missiles.py` is for what comes flying, `gun.py` for the revolver, the rifle and the Gatling gun. `modes.py` says what each mode allows, `armory.py` what can be bought, and `tale.py` has the scenes of the story. `town.py` holds the houses and what stops a bullet, `people.py` and `poses.py` the people, `duel.py` the duel.
- `dust/view`: the pictures. `town.py`, `far.py`, `figure.py` and `things.py` build the shapes, `effects.py` smoke and splinters, `director.py` finds a free place for the camera when the last one falls.
- `dust/audio.py`, `dust/music.py`: shots, bells and five tunes, all from formulas.
- `dust/scenes`: title, modes, story, armory, shootout, duel, result, best list.

Tests: `python -m unittest`. One portable file: `pip install -r requirements-build.txt`, then `python build.py`.
