# Sky & Glory

Air battles over the Channel from 1940 to 1944, in the style of Chase & Glory and Coast & Glory: one campaign for each side, with seven missions each.
Python, pygame and moderngl; there are no asset files, everything you see and hear is made by the code.

## Play

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python main.py

Needs OpenGL 3.3. `python build.py` (with `requirements-build.txt`) packs one portable file, `dist/SkyAndGlory.exe`.

## Flight school

Below the campaigns on the title screen (Down, then Enter). Twelve lessons for each side, about five minutes in all: turning, climbing and diving, throttle, rings, looking around,
approach and fire, turning targets, shaking off a pursuer, bombs, rearming, full control and a first dogfight. Start with any lesson; Enter skips one.
Nothing can go badly wrong: ammunition is refilled, hits do little harm, and after a crash the step begins again. Flights at school do not count in the log of missions.

## Missions

### Royal Air Force

| | Kind | Mission | Your unit and aircraft | Reward |
|---|---|---|---|---|
| 1 | Interception | Convoy Bread, 10 July 1940 | No. 32 Squadron, Hawker Hurricane Mk I | Supermarine Spitfire Mk I |
| 2 | Defence | The Hardest Day, 18 August 1940 | No. 43 Squadron, Hawker Hurricane Mk I | Supermarine Spitfire Mk II |
| 3 | Dogfight | Battle of Britain Day, 15 September 1940 | No. 603 Squadron, Supermarine Spitfire Mk I | Supermarine Spitfire Mk VB |
| 4 | Escape | Back across the Channel, 9 August 1941 | No. 616 Squadron, Supermarine Spitfire Mk VB | Hawker Hurricane Mk IIC |
| 5 | Escort | The Channel Dash, 12 February 1942 | No. 72 Squadron, Supermarine Spitfire Mk VB | Supermarine Spitfire Mk IX |
| 6 | Sensitive target | Blind the Radar, 2 June 1944 | No. 198 Squadron, Hawker Typhoon Mk IB | Hawker Tempest Mk V |
| 7 | Chase | Diver, Diver!, June 1944 | No. 3 Squadron, Hawker Tempest Mk V | Supermarine Spitfire Mk XIV |

### Luftwaffe

| | Kind | Mission | Your unit and aircraft | Reward |
|---|---|---|---|---|
| 1 | Escort | Convoy Bread, 10 July 1940 | III./JG 51, Messerschmitt Bf 109 E | Messerschmitt Bf 110 C |
| 2 | Sensitive target | The Eyes of the Island, 12 August 1940 | Erprobungsgruppe 210, Messerschmitt Bf 110 C | Messerschmitt Bf 109 F |
| 3 | Dogfight | Free Hunt, 18 August 1940 | III./JG 26, Messerschmitt Bf 109 E | Focke-Wulf Fw 190 A |
| 4 | Escape | The Red Light, 15 September 1940 | JG 53, Messerschmitt Bf 109 E | Messerschmitt Bf 109 G-6 |
| 5 | Chase | Hunting the Tangmere Wing, 9 August 1941 | II./JG 26, Messerschmitt Bf 109 F | Messerschmitt Bf 109 K-4 |
| 6 | Interception | Operation Thunderbolt, 12 February 1942 | III./JG 26, Focke-Wulf Fw 190 A | Focke-Wulf Fw 190 D-9 |
| 7 | Bombing | Ships off Dieppe, 19 August 1942 | JG 26, Focke-Wulf Fw 190 A | Messerschmitt Me 262 A |

Every mission has a main objective and two optional ones. The main objective wins the mission, opens the next one and earns the aircraft; every
objective is worth a star. After the main objective there are 90 seconds left for the optional ones. Aircraft that you own can be flown in every
mission of their side, also in the wrong year. You have three aircraft: whoever is shot down goes on with the next pilot.

A voice over the radio announces the mission, the objectives and the result. It is the speech of Windows itself; without an English voice the texts remain.

## Handicap

Chosen on the screen with the missions (H, or X on a gamepad). It only changes your own aircraft; the log remembers the smallest handicap of every victory.

| | Ammunition | Fly home to rearm |
|---|---|---|
| Ace | real | no |
| Veteran | real | yes |
| Pilot | three times as much, also bombs and rockets | yes |
| Cadet | unlimited | yes, for repairs |

Flying home takes 40 seconds of the battle, far less than it really did; they pass eight times faster on the screen. It is not possible in the escape missions, where you are on the way home already.

## Controls

| Keyboard | Gamepad | |
|---|---|---|
| Left / Right | Left stick | bank and turn |
| Up / Down | Left stick | nose up and down |
| Space or Ctrl | RT or A | fire |
| W / S | LB / RB | throttle |
| Tab, held | Y, held | look at the target |
| T | X | next target |
| B | LT | drop a bomb or fire a rocket, when the orange circle is on the target |
| G | D-pad up | fly home to rearm, where the handicap allows it |
| N | D-pad right | large map; the battle waits. H (X) switches the small one on or off |
| O | D-pad left | show or hide the objectives |
| Enter | D-pad down | fly home once the main objective is done |
| V | B | from behind, from the cockpit or from the nose |
| Q / E, R / C | Right stick | turn your head in the cockpit: left / right, up / down |
| F | View | easy flying or full control |
| I | | swap up and down |
| M, F11, Esc | Menu | sound, full screen, pause |

In easy flying the aircraft keeps itself upright: it banks only so far, levels its wings when you let go, and is drawn a little towards the yellow circle when you nearly aim right.
With full control you roll and pull yourself; A and D are the rudder.
Aim at the yellow circle, not at the enemy: that is where the enemy will be when the bullets arrive.

## Map

North is always at the top. The small map moves with you and shows about 7 km around; the mission's target and the nearest bomber stay at its edge when they are farther away.
The large one shows the whole battle, where you are, your course and how to turn towards the target. Enemy fighters appear only within 7 km, as in the sky.
On the strip at the top of the screen N is red; when north is outside of the strip, a red arrow shows the shorter way to turn.

## Differences between the aircraft

- Spitfire and Hurricane turn tighter, and their eight machine guns have 300 rounds each: about 16 seconds of fire.
- The Bf 109 climbs best. Its two cannons hit hard, but have only 60 rounds each: about 7 seconds.
- The Merlin engine of the British fighters has a carburettor and cuts out when the nose is pushed down hard. The fuel injection of the 109 does not care, so diving away is its best escape.
  In easy flying the engine keeps running, but the 109 still gets its nose down faster.

## History

Dates, places, units and the stories were checked against the English Wikipedia articles on the Kanalkampf, The Hardest Day and Battle of Britain Day,
and battleofbritain1940.com. For the later missions: the articles on Gerhard Schöpfel, Douglas Bader, the Channel Dash, Operation Donnerkeil, the Dieppe Raid,
No. 198 and No. 609 Squadron, the Hawker Typhoon, the Hawker Tempest and the V-1. Where sources disagree, the game says less. Simplified or not checked in a source:

- The numbers in the air are scaled down to about a third or less, and each side has only a few of the units that took part.
- Speeds, climb rates, wing spans and lengths are commonly published values. How the aircraft differ in turning, sturdiness and firepower is tuned for the game.
- The flight schools are invented. The rules after the lessons are quoted from Adolph "Sailor" Malan's Ten Rules for Air Fighting and from the Dicta Boelcke (1916, English translation), as given in the Wikipedia articles on them.
- The objectives, the layout of the radar stations and of the ships, and which unit meets which in the air are made for the game. So is the escape of mission 4, which stands for many such flights.
- Real units did not get their aircraft as a reward, of course; the campaign shows the year from which each type was in service.
- Coasts and towns are placed by approximate coordinates; fields, woods and streets are invented.
- The tail markings of the German aircraft are left out.

## Code

- `sky/history`: aircraft, map and missions, only data
- `sky/flight`: the simulation, without any graphics: aircraft, pilots, battle
- `sky/view`: graphics card, ground, models, effects, cameras and displays
- `sky/scenes`: the screens
- `sky/announcer.py`: the voice

Tests: `python -m unittest`
