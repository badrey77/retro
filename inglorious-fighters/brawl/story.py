"""What they say to each other. Six people who were all cheated once, and all by somebody who stays in the dark."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class Mood(Enum):
    CALM = auto()
    ANGRY = auto()
    LAUGHS = auto()
    PROUD = auto()
    POINTS = auto()
    SHRUGS = auto()
    BEATEN = auto()
    BOWS = auto()


C, A, L, R, P, S, B, W = Mood


@dataclass(frozen=True)
class Line:
    text: str
    mood: Mood


Pair = tuple[Line, Line]


def _pair(theirs: str, mood: Mood, ours: str, answer: Mood) -> Pair:
    return Line(theirs, mood), Line(ours, answer)


# Before the fight. First whoever is at home, then the visitor (the player).
BEFORE: dict[tuple[str, str], Pair] = {
    ("ren", "mara"): _pair("Shoes off. This is a holy place.", R, "I kick better without them anyway.", P),
    ("ren", "bruno"): _pair("Two hundred steps up here. You sound like a steam engine.", C, "Good. Then you hear what is coming.", A),
    ("ren", "vera"): _pair("In a true art, one uses the whole body.", R, "I only need two fists. The rest is for walking.", S),
    ("ren", "nilo"): _pair("Stand still when you speak to me!", A, "I am standing still. This is me standing still.", L),
    ("ren", "wen"): _pair("I respect your age, madam. I will be gentle.", W, "How kind. I will not.", C),
    ("mara", "ren"): _pair("A belt! Does it hold your trousers or your pride?", L, "It is black. You may count that as a warning.", C),
    ("mara", "bruno"): _pair("You take the lift down. I will show you the short way.", P, "I have been thrown off better roofs.", S),
    ("mara", "vera"): _pair("The judges like you, I hear.", A, "No judges up here. Only you, me and thirty floors.", R),
    ("mara", "nilo"): _pair("Is that a fight or a dance?", S, "Yes.", L),
    ("mara", "wen"): _pair("Granny, the bingo hall is on the second floor.", L, "I have just come from there. I won.", R),
    ("bruno", "ren"): _pair("Saturday, sold out, and they send me a man in pyjamas.", L, "They are not pyjamas!", A),
    ("bruno", "mara"): _pair("I have eaten breakfasts that were bigger than you.", R, "And slower than you? I doubt it.", S),
    ("bruno", "vera"): _pair("The script says that you fall in round one.", C, "I was paid to fall once. Ask them how that went.", P),
    ("bruno", "nilo"): _pair("The ring is square. Stop walking in circles!", A, "The corners are where the big ones get stuck.", L),
    ("bruno", "wen"): _pair("I cannot hit an old lady. My mother is in row three.", S, "Then wave to her, dear. While you can.", C),
    ("vera", "ren"): _pair("Cold? I can warm your ears. Left and right.", P, "Pain is only a thought.", R),
    ("vera", "mara"): _pair("They took your title, I kept my money. Who is the fool?", L, "The one who has to stand in front of me now.", A),
    ("vera", "bruno"): _pair("Big man. More to aim at.", R, "Many have aimed. Look how I cry.", S),
    ("vera", "nilo"): _pair("You will slip on the ice with those tricks.", C, "My friend, slipping is half of my style.", L),
    ("vera", "wen"): _pair("You should not be out here without a coat.", S, "It will not take that long.", C),
    ("nilo", "ren"): _pair("Relax! Sun, sea, and you look like an exam.", L, "And you have not studied for it.", P),
    ("nilo", "mara"): _pair("Dance with me first. The doctor can wait.", R, "I lead.", P),
    ("nilo", "bruno"): _pair("Careful, big man. The planks were made for normal people.", S, "Then I will lay you down on them gently.", L),
    ("nilo", "vera"): _pair("Do your legs only carry the fists around?", L, "Come closer and ask them.", A),
    ("nilo", "wen"): _pair("Madam Wen! Your tea put me to sleep for two days.", C, "That was the friendly tea.", C),
    ("wen", "ren"): _pair("You are late. The tea is cold, and so am I.", C, "I was taught to be patient, madam.", W),
    ("wen", "mara"): _pair("So much noise for such thin legs.", S, "You will hear them, too. Shortly after they arrive.", P),
    ("wen", "bruno"): _pair("If you break one lantern, you will wash dishes until spring.", A, "I like washing dishes. It is quiet.", S),
    ("wen", "vera"): _pair("No gloves at my table, please.", C, "They stay on. You will want them to.", R),
    ("wen", "nilo"): _pair("The last one who jumped about here is part of the pond now.", R, "Do the fish like music?", L),
}

BEATEN: dict[str, tuple[str, str]] = {       # they have lost
    "ren": ("My master said this would happen. I hate it when he is right.", "I will meditate about this. Lying down."),
    "mara": ("Check the judges! Oh. There are none.", "Fine. That one was not stolen."),
    "bruno": ("Now I have lost on a Saturday after all.", "Tell my mother that it was part of the show."),
    "vera": ("And nobody even paid me for it!", "I slipped. On your fist."),
    "nilo": ("The music stopped too early...", "Can we say that it was a draw? For my cousins?"),
    "wen": ("Hm. You may pour your own tea from now on.", "Forty years without a scratch. Come back on Tuesday."),
}
LAUGHS: dict[str, tuple[str, str]] = {        # they have won
    "ren": ("Stand up. Bow. Go home. In this order.", "You have many weaknesses. I counted until nine."),
    "mara": ("Did you see it? No? That was the kick.", "The lift is over there. Do you need a hand?"),
    "bruno": ("Ladies and gentlemen: the shortest show of the season!", "Now you know why the ring has a cushion."),
    "vera": ("Good night. I will turn off the northern lights.", "Counting to ten is free. Take your time."),
    "nilo": ("Next time, move to the music, not against it!", "Water? Coconut? Ambulance?"),
    "wen": ("Drink something warm. And find a quieter hobby.", "Sit down, child. You are doing that already."),
}
REPLIES: dict[str, tuple[str, ...]] = {       # the player after a victory, one for each opponent
    "ren": ("Thank you for the lesson.", "Discipline. And a good elbow.", "I still ask who took the money.", "The mountain is patient. I am not.", "Five fights, and nobody knows who invited us."),
    "mara": ("And that without any judges.", "Next!", "Too slow, but nice to look at.", "Keep the ice. You need it more.", "Now tell me who bought my title."),
    "bruno": ("Nothing personal. I also bow to the audience.", "That was the soft version.", "Somebody help me lift this one up.", "I was meant to lose here, too. I forgot.", "Every hall belonged to the same man. Strange."),
    "vera": ("No refunds.", "You stood well. For a while.", "I send the bill to whoever set this up.", "Hands up, they said. I did.", "Same envelope, same handwriting. Who is paying for all this?"),
    "nilo": ("Beautiful fall! Again?", "You almost had the rhythm.", "I did say that I dance.", "My mother will not believe this.", "And who sent all those wedding invitations?"),
    "wen": ("Mind the step on your way out.", "Good posture. Bad decisions.", "Now, who washes up?", "I knew your kind when you still had hair.", "The men who wanted my money also had such nice paper."),
}
SULKS: dict[str, str] = {        # the player after a defeat
    "ren": "I was... only... testing you.", "mara": "Again. Right now.", "bruno": "That was not in the script.",
    "vera": "I have had worse. Not today, but I have.", "nilo": "Ay. I liked these teeth.", "wen": "My tea is getting cold because of you."}
LETTER = ("All five are beaten. Under the door lies the bill for six arenas. It is paid.", "At the bottom, in the handwriting of the invitation: \"You will do. See you soon.\"")


def before(foe: str, me: str) -> Pair:
    return BEFORE[foe, me]


def after(foe: str, me: str, is_won: bool, stage: int) -> Pair:
    if is_won:
        return Line(BEATEN[foe][stage % 2], Mood.BEATEN), Line(REPLIES[me][stage % len(REPLIES[me])], Mood.BOWS if me in ("ren", "wen") else Mood.PROUD)
    return Line(LAUGHS[foe][stage % 2], Mood.LAUGHS), Line(SULKS[me], Mood.BEATEN)
