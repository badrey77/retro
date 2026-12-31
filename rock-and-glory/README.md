# Rock & Glory

You are the drummer. The band is in front of you, the crowd behind the band, and the notes fly over their heads onto your drums.
Python, pygame, moderngl and numpy; there are no asset files, everything you see and hear is made by the code.

The record has no drums on it: what you hear of them is what you play. If you miss a stroke, it is missing in the song.

![Title screen](media/screenshots/01-title.png)

## See it in action

[Watch the gameplay video](media/rock-and-glory.mp4) (63 seconds, with sound; the computer is drumming)

| | |
|---|---|
| ![The set list](media/screenshots/03-songs.png) | ![The count-in](media/screenshots/04-count-in.png) |
| ![Glory in Paper Crowns](media/screenshots/06-glory.png) | ![Iron Weather on Hard](media/screenshots/07-iron-weather.png) |
| ![Relaxed mode, with one hand](media/screenshots/08-relaxed.png) | ![Five stars](media/screenshots/12-result.png) |

## Songs

| Song | | Tempo |
|---|---|---|
| **Paper Crowns** | Pop rock, wide open | 116 |
| **Harbour Lights Out** | A slow one, for the lighters | 74 |
| **Static Heart** | Punk with a hook | 138 |
| **Neon Coast** | Dance rock, four on the floor | 122 |
| **Slow Thunder** | A heavy shuffle in threes | 92 |
| **Loose Change** | Funk, and the gaps count too | 102 |
| **Salt and Wire** | Surf guitar in a storm | 156 |
| **Iron Weather** | Metal, and it does not wait | 150 |

All eight were written for this game. The singer sings vowels, no words.

Levels: *Easy* takes one hand and one foot, *Medium* both hands, *Hard* is the whole drum part. On the lower levels the record plays the strokes that are left out.

## Modes

- **Show**: one song, and a crowd that wants to be pleased.
- **Relaxed**: one hand is enough, left or right. Four drums, one note at a time, wider timing, and nobody boos. The record plays everything else, the foot too.
- **Training**: the notes of one part of a song, at 60 %, 80 % and then normal speed. The next speed comes when 70 % of the notes were hit; after two failures it gets slower again. Left and right change the speed by hand.
- **Practice**: any whole song at 50 to 90 % of its speed. Nobody boos, and no points are written down.
- **Three strikes**: the third miss ends the song.
- **Whole concert**: all eight songs in a row. Points, streak and crowd go on from one to the next.

Every mode but Training and Practice has its own best results.

## Drum school

*Tutorials* on the title screen has six lessons: the kit, the first notes, the rock beat, crash and fills, crowd and glory, and playing with one hand. A step is done when 70 % of its notes are hit; otherwise it comes again.

## Play

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python main.py

| | Keyboard | Gamepad (Xbox names) |
|---|---|---|
| Hi-hat | S | LB |
| Crash | D | LT |
| Snare | F | X |
| Tom | J | Y |
| Ride | K | RB |
| Floor tom | L | B |
| Kick | Space | A or RT |
| Pause | Esc | Menu |

In the relaxed mode either hand reaches everything:

| | Left hand | Right hand | Gamepad, left or right half |
|---|---|---|---|
| Hi-hat | S | J | LB or RB |
| Crash | D | K | LT or RT |
| Snare | F | L | D-pad right or X |
| Tom | Space | Space | D-pad down or A |

The keys lie from left to right like the drums. *Soundcheck* on the title screen is for trying them out without a song.
In the menus, M switches the sound off; F11 fills the screen everywhere.

The songs are recorded when the game starts, in the background. The first one needs some seconds.

## Rules

- Hit a drum when its note lands on the ring. Discs are drums, rings are cymbals, white bars are the foot.
- Up to 40 ms early or late is perfect (100 points), 80 ms good (70), 120 ms OK (40).
- Ten hits in a row raise the multiplier, up to four times. A miss ends the row.
- Strokes that nobody asked for annoy the crowd and end the row, too, but not on Easy.
- The blue bar fills with good hits. When it is full, the next crash starts the glory: ten seconds of double points.
- The crowd likes hits and minds misses. When its bar is empty, the show is over.
- Up to five stars, for the share of the drum part that you played, and how well.

## Timing

Wireless headphones and some televisions are late. If you hit too late or too early all the time, the result screen says by how much and corrects it with one key. *Timing* on the title screen does the same by hand.

The best results, the finished lessons and the timing are kept in `rock-and-glory-scores.json` next to the game.

## How it is made

- `rock/game`: the rules, without graphics or sound. `songs.py` has the eight songs in a notation of its own, `chart.py` turns the drum part into notes for each level, `session.py` judges the strokes. `modes.py` has the modes, `lessons.py` the drum school, `training.py` the parts of a song.
- `rock/synth.py`: the instruments, from formulas. `rock/record.py` lets the band play a song.
- `rock/audio.py`: the sound card, and the clock that everything follows.
- `rock/view`: the pictures. `kit.py` drums, sticks and notes, `band.py` musicians and crowd, `show.py` hall and lights, `stage.py` the graphics card.
- `rock/scenes.py`: title, songs, soundcheck, playing, result.

A new song is one more entry in `songs.py`; the tests check that every bar is full and that nobody needs three hands.

Tests: `python -m unittest`. One portable file: `pip install -r requirements-build.txt`, then `python build.py`.
