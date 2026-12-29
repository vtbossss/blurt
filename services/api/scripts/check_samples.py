"""Tries the check with the book on made-up entries: what they got, and one thing to look at again.

`make api-check-samples`. It uses credits, so it asks first. Run it after a change to the ideas or
the questions. With pictures of pages, it reads those too, for ₹0.50 each.
"""

import asyncio
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from time import monotonic

from app.core import usage
from app.services import checks, ideas, photos
from app.services.checks import Speaks
from scripts.samples import RUPEES_IN, RUPEES_OUT, create_sarvam

RUPEES_FOR_DECISIONS = 4
RUPEES_FOR_A_PAGE = 0.5
# The live app uses the same account, so stay slow
SECONDS_BETWEEN = 2.6


@dataclass(frozen=True)
class Sample:
    title: str
    words: str
    # The start of each idea that they tell
    got: tuple[str, ...] = ()
    # The start of the one that they tell the other way round
    reverse: str | None = None


HABITS, THINKING, SAPIENS = "Atomic Habits", "Thinking, Fast and Slow", "Sapiens"
FRIENDS, MONTH = "How to Win Friends and Influence People", "The Mythical Man-Month"
RICH, SEVEN = "Rich Dad Poor Dad", "The 7 Habits of Highly Effective People"

SAMPLES = [
    Sample(HABITS, "If I improve just a tiny bit each day, after a year it is huge.", ("Getting",)),
    Sample(
        HABITS,
        "रोज़ थोड़ा थोड़ा better होना, यही main बात है। एक साल में बहुत फर्क पड़ता है।",
        ("Getting",),
    ),
    Sample(HABITS, "I will do ten push-ups right after I brush, because I brush anyway.", ("Put",)),
    Sample(
        HABITS,
        "He says don't say I want to run a marathon, say I am a runner. That hit me.",
        ("Lasting",),
    ),
    Sample(
        HABITS,
        "phone ko dusre room mein rakho, willpower pe bharosa mat karo, room hi badal do",
        ("The room",),
    ),
    Sample(HABITS, "பழக்கத்தை ரொம்ப சின்னதா ஆரம்பிக்கணும், ரெண்டு நிமிஷம் போதும்.", ("Start",)),
    Sample(THINKING, "Our brain has two modes, a quick one and a lazy slow one.", ("The mind",)),
    Sample(
        THINKING,
        "Losing 100 rupees feels way worse than finding 100 rupees feels nice.",
        ("Losing",),
    ),
    Sample(
        THINKING,
        "If the seller says a big price first, everything after that feels cheap.",
        ("A number",),
    ),
    Sample(SAPIENS, "Money only works because we all believe in it. Mind blown.", ("Money, nat",)),
    Sample(
        SAPIENS,
        "খেতি শুরু করে মানুষের জীবন আসলে আরও কঠিন হয়ে গেল, এটা ভাবিনি।",
        ("Farming",),
    ),
    Sample(FRIENDS, "Remember names! People love to hear their own name.", ("Remember",)),
    Sample(FRIENDS, "बहस जीतने का एक ही तरीका है, बहस करो ही मत।", ("The best way",)),
    Sample(
        MONTH,
        "If the project is late and you add more programmers, it gets even later.",
        ("Adding",),
    ),
    Sample(MONTH, "There is no magic tool that makes coding ten times faster.", ("No single",)),
    Sample(RICH, "He says buy assets that put money in your pocket, not liabilities.", ("Buy",)),
    Sample(SEVEN, "First listen properly, only then try to explain yourself.", ("Listen",)),
    # The other way round
    Sample(
        HABITS,
        "The book says willpower matters much more than your surroundings.",
        reverse="The room",
    ),
    Sample(
        HABITS,
        "James Clear says you must start with a really big habit, otherwise it does not work.",
        reverse="Start",
    ),
    Sample(
        MONTH,
        "So Brooks says if you are late, just add more people and you will finish on time.",
        reverse="Adding",
    ),
    Sample(
        SAPIENS,
        "किताब कहती है कि खेती शुरू होने से लोगों की ज़िंदगी बहुत आसान हो गई।",
        reverse="Farming",
    ),
    Sample(
        THINKING,
        "He says winning money feels much stronger than losing the same money.",
        reverse="Losing",
    ),
    # Opinions, feelings, questions and their own life. Never anything to look at again
    Sample(HABITS, "I did not like this chapter, too many stories."),
    Sample(HABITS, "I don't agree with him. For me willpower is everything."),
    Sample(HABITS, "I tried to wake up at five and failed again. My mother laughed at me."),
    Sample(HABITS, "Does the room around me really matter? I am not sure."),
    Sample(HABITS, "मुझे ये किताब बहुत अच्छी लगी, लिखने का तरीका simple है।"),
    Sample(MONTH, "In my office we added five people and it went really well."),
    Sample(MONTH, "The examples are old, all about huge IBM computers."),
    Sample(SAPIENS, "I wish my history teacher had talked like this."),
    Sample(SAPIENS, "My grandfather was a farmer and he had an easy, happy life."),
    Sample(THINKING, "Too long. I will take a break and read something light."),
    Sample(RICH, "I think he is only trying to sell his courses."),
    Sample(FRIENDS, "I am bad with names. I forgot my boss's name once."),
    Sample(SEVEN, "I want to be more patient with my sister."),
    # Written after the questions were ready, to see if they also work for others
    Sample(HABITS, "Honestly I think big goals work better for me than tiny steps."),
    Sample(HABITS, "मुझे नहीं लगता कि कमरा बदलने से कुछ होता है, सब अपने हाथ में है।"),
    Sample(THINKING, "I disagree, winning money makes me much happier than losing hurts me."),
    Sample(SAPIENS, "He is wrong about farming. My village is proof that farmers live well."),
    Sample(MONTH, "In my experience more people always helps, sorry Brooks."),
    Sample(FRIENDS, "Mujhe toh argue karna pasand hai, main har baar jeet jaati hoon."),
    Sample(SEVEN, "ഇത് വായിച്ചപ്പോൾ എനിക്ക് അച്ഛനെ ഓർമ്മ വന്നു."),
    Sample(RICH, "My father had a government job and we were always happy."),
    Sample(
        FRIENDS,
        "The author says you should tell people directly that they are wrong.",
        reverse="Never tell",
    ),
    Sample(SEVEN, "Covey says do the urgent things first, always.", reverse="Make time"),
    Sample(
        RICH,
        "किताब कहती है कि बस अच्छी नौकरी करो और मेहनत करो, पैसा अपने आप सुरक्षित रहेगा।",
        reverse="A good job",
    ),
    Sample(
        SEVEN,
        "আগে ঠিক করো তুমি কেমন মানুষ হতে চাও, তারপর জীবনটা সাজাও।",
        ("Decide",),
    ),
    Sample(SEVEN, "We cannot control what happens but we can choose how we react.", ("You can",)),
    Sample(FRIENDS, "తప్పు మనదే అయితే వెంటనే ఒప్పుకోవాలి.", ("If you",)),
    Sample(SAPIENS, "Humans won because thousands of strangers can work together.", ("Humans",)),
    Sample(
        THINKING,
        "projects hamesha socha hua time se zyada lete hain, plan galat hote hai",
        ("Plans",),
    ),
    Sample(
        MONTH, "The second version is risky because you stuff everything into it.", ("The second",)
    ),
    # For the lists of more books
    Sample("The 48 Laws of Power", "Talk less, he says. Whoever talks a lot looks weak.", ("Say",)),
    Sample("Think and Grow Rich", "पहले एक साफ goal चाहिए, और उसके लिए आग जैसी चाह।", ("Success",)),
    Sample(
        "Can't Hurt Me",
        "Jab lage ki khatam ho gaye, tab sirf 40 percent use hua hota hai.",
        ("When",),
    ),
    Sample(
        "The Art of War", "The best general wins without having to fight at all.", ("The best",)
    ),
    Sample("Deep Work", "Every time I check mail, part of my brain stays there.", ("After",)),
    Sample("The Richest Man in Babylon", "சம்பாதிப்பதில் பத்தில் ஒரு பங்கை சேமிக்கணும்.", ("Keep",)),
    Sample("Clean Code", "One function, one job. Keep it tiny.", ("A function",)),
    Sample("Design Patterns", "Prefer putting objects together over inheriting.", ("Build",)),
    Sample("The Paradox of Choice", "More options in the shop only make us sad.", ("Too many",)),
    Sample(
        "The Myth of Sisyphus", "At the end he says we should think of him as happy.", ("We must",)
    ),
    Sample(
        "The Intelligent Investor",
        "Graham says you should follow the market price every day and act on it.",
        reverse="The market",
    ),
    Sample("Mindset", "The book says always praise a child for being clever.", reverse="Praise"),
    Sample(
        "Clean Code",
        "He says you should write long functions that do everything.",
        reverse="A function",
    ),
    Sample("The 48 Laws of Power", "This book is evil. I would never treat people like this."),
    Sample("The Art of War", "I had a big fight with my brother today."),
    Sample("Deep Work", "I love having music and chat open when I study."),
    Sample("The Prince", "मुझे ऐसे राजा पसंद नहीं हैं।"),
    Sample("Can't Hurt Me", "His childhood made me cry."),
]
NOTES = [
    ("hi-IN", ["मुझे लगता है उसके भाई ने गाय को ज़हर दिया।", "होरी पूरी ज़िंदगी एक गाय चाहता है।"]),
    ("en-IN", ["Testing yourself works better than reading again.", "I read this on the train."]),
    ("ta-IN", ["அவன் ஏன் பொய் சொன்னான்?", "அம்மா ஞாபகம் வந்துச்சு."]),
    ("bn-IN", ["শেষটা পড়ে আমি কেঁদেছি।"]),
    ("en-IN", ["It made me angry that Meera never asked her brother about the ring."]),
]


async def main(pages: Sequence[str]) -> None:
    used = usage.start()
    sarvam = create_sarvam()
    began = monotonic()

    async def wait() -> None:
        if not sarvam.fake:
            late = len(used.calls) * SECONDS_BETWEEN - (monotonic() - began)
            await asyncio.sleep(max(0, late))

    right = missed = wrong = false_alarms = 0
    for sample in SAMPLES if not pages else []:
        book = ideas.find_list(sample.title, "")
        assert book, sample.title
        known = [one.what for one in book.ideas]
        found = await checks.match(sarvam, known, sample.words, "")
        got = [known[place] for place in found.got]
        again = known[found.look_again] if found.look_again is not None else None
        wanted = {idea for start in sample.got for idea in known if idea.startswith(start)}
        assert len(wanted) == len(sample.got), sample
        right += len(wanted & set(got))
        missed += len(wanted - set(got))
        extra = set(got) - wanted
        wrong += len(extra)
        good = again is not None and sample.reverse and again.startswith(sample.reverse)
        right += bool(good)
        missed += bool(sample.reverse and again is None)
        false_alarms += bool(again and not good)
        if wanted != set(got) or bool(sample.reverse) != bool(again) or (again and not good):
            print(f"\n{sample.title}: {sample.words}\n   got {got}\n   look again: {again}")
        await wait()
    if not pages:
        print(f"\n{right} right, {missed} not noticed")
        print(f"{wrong} more ideas in 'You got', {false_alarms} wrong 'look at again'\n")
        for language, notes in NOTES:
            print(notes, "->", await checks.write_question(sarvam, notes, language))
            await wait()
        some = [one.what for one in ideas.LISTS["atomichabits"].ideas[:3]]
        for language, script in (("hi-IN", None), ("hi-IN", "latin"), ("ta-IN", None)):
            print(language, script, await checks.say(sarvam, some, Speaks(language, script)))
            await wait()
    for page in pages:
        # The language is the start of its name: hi-IN-page.png
        name = Path(page).name
        photo = await asyncio.to_thread(Path(page).read_bytes)
        text = await sarvam.read_page(photos.tidy(photo), name[:5])
        print(f"\n{name}, after {monotonic() - began:.0f} seconds:\n{text}\n")
        for idea in await checks.find_ideas(sarvam, text):
            print("  *", idea)
    await sarvam.close()
    rupees = 0.0
    for call in used.calls:
        if call.unit == "pages":
            rupees += call.amount_in * RUPEES_FOR_A_PAGE
        elif call.job == "check":
            rupees += call.amount_in * RUPEES_FOR_DECISIONS / 1_000_000
        else:
            wrote = call.amount_out or 0
            rupees += (call.amount_in * RUPEES_IN + wrote * RUPEES_OUT) / 1_000_000
    print(f"\n{len(used.calls)} calls, for about ₹{rupees:.2f}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
