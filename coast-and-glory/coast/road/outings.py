"""What there is to do along the way: one outing in every stage, and something great at every ending."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Outing:
    wish: str        # goes on after "I want to"
    caption: str     # below the photo
    sign: str = ""   # on the board where it is; the endings have more than a board


OUTINGS = {
    "Azure Coast": Outing("have an ice cream on the Azure Coast", "Ice cream by the sea", "Ice Cream"),
    "Red Canyon": Outing("see the great Red Canyon", "On the edge of the Red Canyon", "Canyon View"),
    "Silver Pass": Outing("eat fondue up on Silver Pass", "Fondue at the mountain hut", "Mountain Hut"),
    "Dune Sea": Outing("ride a camel in the Dune Sea", "Two camels and a lot of sand", "Camel Rides"),
    "Lavender Hills": Outing("have a picnic in the Lavender Hills", "Picnic in the lavender", "Picnic Meadow"),
    "Pine Fjord": Outing("have a coffee at the harbour in Pine Fjord", "Coffee at the harbour", "Harbour Cafe"),
    "Salt Flats": Outing("jump on the mirror of the Salt Flats", "Walking on the sky", "The Mirror"),
    "Autumn Vale": Outing("throw leaves in the air in Autumn Vale", "It rained leaves", "Maple Park"),
    "Cherry Valley": Outing("drink tea under the trees of Cherry Valley", "Tea under the cherry trees", "Tea Garden"),
    "Glacier Road": Outing("build a snowman on Glacier Road", "Our friend with the carrot", "Snowman Field"),
    "Golden Prairie": Outing("fly a kite over the Golden Prairie", "It nearly took you with it", "Kite Hill"),
    "Coral Keys": Outing("go diving with the turtles of Coral Keys", "A turtle came to say hello", "Dive Shop"),
    "Emerald Highlands": Outing("feed the sheep in the Emerald Highlands", "They liked you better", "Sheep Farm"),
    "Misty Jungle": Outing("paddle to the waterfall in the Misty Jungle", "We only got a little wet", "Canoes"),
    "Crystal Lake": Outing("go ice skating on Crystal Lake", "Nobody fell. Almost nobody.", "Ice Rink"),

    "Neon City": Outing("dance all night in Neon City", "Dancing until the lights went out"),
    "Cosmos Bay": Outing("see a rocket fly to the stars at Cosmos Bay", "Three, two, one ..."),
    "Sunset Beach": Outing("sing by the fire on Sunset Beach", "One guitar, one fire, one sunset"),
    "Carnival Harbour": Outing("ride the big wheel at Carnival Harbour", "At the very top of the wheel"),
    "Moonlit Vineyards": Outing("have dinner in the Moonlit Vineyards", "Dinner under the moon"),
    "Starlight Castle": Outing("go to the ball at Starlight Castle", "The last waltz was ours"),
    "Ember Island": Outing("roast marshmallows on Ember Island", "The biggest campfire in the world"),
    "Lost Temple": Outing("find the treasure of the Lost Temple", "It was real after all"),
    "Northern Lights": Outing("see the Northern Lights", "The night the sky danced"),
    "Cloud Summit": Outing("fly in a balloon above Cloud Summit", "Higher than any road"),
}
