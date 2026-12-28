"""Made-up names for people who post blurts, such as "Sleepy Peacock"."""

# A name is saved as a number, and these lists turn it into words. So changing a word also changes
# the name of everyone who has it, and a list must keep its length and its order.
WORDS = (
    *("Sleepy", "Curious", "Gentle", "Quiet", "Sunny", "Dreamy", "Cosy", "Happy"),
    *("Thoughtful", "Cheerful", "Patient", "Kind", "Brave", "Clever", "Bright", "Calm"),
    *("Playful", "Merry", "Wandering", "Starry", "Humming", "Smiling", "Daring", "Friendly"),
    *("Graceful", "Hopeful", "Jolly", "Lively", "Mellow", "Nimble", "Peaceful", "Polite"),
    *("Bookish", "Shy", "Swift", "Warm", "Wise", "Witty", "Golden", "Moonlit"),
)
# None that can be an insult or a touchy subject in India, such as a donkey, a cow or an owl
ANIMALS = (
    *(("Peacock", "🦚"), ("Otter", "🦦"), ("Elephant", "🐘"), ("Tiger", "🐯"), ("Lion", "🦁")),
    *(("Panda", "🐼"), ("Koala", "🐨"), ("Rabbit", "🐰"), ("Fox", "🦊"), ("Bear", "🐻")),
    *(("Deer", "🦌"), ("Parrot", "🦜"), ("Turtle", "🐢"), ("Dolphin", "🐬"), ("Whale", "🐳")),
    *(("Penguin", "🐧"), ("Giraffe", "🦒"), ("Hedgehog", "🦔"), ("Squirrel", "🐿️"), ("Swan", "🦢")),
    *(
        ("Butterfly", "🦋"),
        ("Octopus", "🐙"),
        ("Zebra", "🦓"),
        ("Flamingo", "🦩"),
        ("Kangaroo", "🦘"),
    ),
)
HOW_MANY = len(WORDS) * len(ANIMALS)


def name_and_picture(number: int) -> tuple[str, str]:
    """From `HOW_MANY` on, the names start again."""
    word, animal = divmod(number % HOW_MANY, len(ANIMALS))
    name, picture = ANIMALS[animal]
    return f"{WORDS[word]} {name}", picture
