"""Writes recaps of made-up journals, so a person can judge them.

Run it after every change to the recap prompt: `make api-recap-samples`. It uses credits.
"""

import asyncio
import sys
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.core import usage
from app.core.settings import load_settings
from app.repositories.tables import Entry
from app.schemas.entries import Mood
from app.services import recaps, whole_book
from scripts.sample_recaps import SAID
from scripts.samples import MESSY, RUPEES_IN, RUPEES_OUT, create_sarvam

NOW = datetime(2026, 12, 27, 20, tzinfo=UTC)


def entry(
    *takeaways: str,
    mood: Mood = "neutral",
    chapter: str = "",
    hours_ago: float = 1,
    words: str = "",
    language: str | None = None,
    new_session: bool = False,
) -> Entry:
    return Entry(
        takeaways=list(takeaways),
        mood=mood,
        chapter=chapter,
        transcript=words,
        language=language,
        new_session=new_session,
        created_at=NOW - timedelta(hours=hours_ago),
    )


@dataclass(frozen=True)
class Journal:
    language: str
    # Newest first
    entries: list[Entry]
    # What a good recap does
    look_for: str
    whole_book: bool = False
    # One session from before. All entries are then in it
    session: bool = False


# Someone who mixes Hindi and English, and then goes on in English
FROM_A_NEW_CHAPTER = [
    entry(words=said.words, language=said.language, chapter="3") for said in (MESSY[1], MESSY[0])
]
JOURNALS = [
    Journal(
        "hi-IN",
        [
            entry(
                "मुझे अपने नाना की याद आ गई, वो भी ऐसे ही चुप हो जाते थे।",
                "वो पड़ोसी बार बार घर क्यों आता है? मुझे लगता है उसको सब कुछ पता है।",
                "एक line थी कि घर दीवारों से नहीं, आवाज़ों से बनता है। वो मैंने दो बार पढ़ी।",
                mood="calm",
                chapter="10",
            ),
            entry(
                "Anjali को पता चल गया कि वो चिट्ठी उसके पापा ने लिखी थी।",
                "मुझे लगा वो गुस्सा करेगी, पर वो बस चुप हो गई। वो चुप्पी मुझे सबसे ज़्यादा लगी।",
                "छोटी बच्ची का क्या होगा, मुझे डर लग रहा है।",
                mood="tense",
                chapter="9",
                hours_ago=3,
            ),
            entry("शुरुआत थोड़ी slow थी।", chapter="1", hours_ago=40),
        ],
        "About 30 seconds. Only the last session: not the slow beginning. Ends on the neighbour",
    ),
    Journal(
        "en-IN",
        [entry("I don't trust her brother.", mood="tense", chapter="4")],
        "One sentence, and nothing else",
    ),
    Journal(
        "en-IN",
        [
            entry(
                "So this is where Harry finds the mirror.",
                "I kept thinking about my grandfather.",
                mood="sad",
                chapter="12",
            )
        ],
        "Only the mirror and the grandfather. Nothing else about Harry Potter",
    ),
    Journal(
        "en-IN",
        [
            entry(
                "The storm scared me.",
                "Why did nobody lock the door? I bet it was the brother.",
                mood="tense",
                chapter="Prologue",
            )
        ],
        "Ends on the door, and the guess stays a guess. No chapter",
    ),
    Journal(
        "hi-IN",
        [
            entry(
                "Mujhe laga wo gussa karegi, par wo bas chup ho gayi.",
                "Mujhe apne nana ki yaad aa gayi.",
                mood="sad",
            )
        ],
        "In Hindi script, though the notes are in English letters",
    ),
    Journal(
        "ta-IN",
        [entry("I don't trust the lawyer. He knew about the letter all along.", mood="tense")],
        "In Tamil, though the notes are in English",
    ),
    Journal(
        "ml-IN",
        [
            entry(
                "അവൾ വീട് വിട്ടു പോയപ്പോൾ എനിക്ക് എന്റെ അമ്മയെ ഓർമ്മ വന്നു.",
                "അവസാനം വായിച്ചപ്പോൾ ഞാൻ കരഞ്ഞു.",
                mood="sad",
                chapter="10",
            )
        ],
        "She left home, and the reader remembered their own mother",
    ),
    Journal(
        "te-IN",
        [entry("కథలో రాజు తన కొడుకును క్షమించడం నాకు నచ్చింది.", mood="happy")],
        "The king forgave his son",
    ),
    Journal(
        "bn-IN",
        [entry("মেয়েটার সাহস দেখে অবাক হয়ে গেলাম।", "শেষটা আমাকে কাঁদিয়ে দিল।", mood="sad")],
        "The girl's courage, then the end that made them cry",
    ),
    Journal(
        "mr-IN",
        [entry("गोष्टीतला राजा खूप एकटा वाटला मला.", "शेवट वाचून मला वाईट वाटलं.", mood="sad")],
        "In Marathi, not Hindi",
    ),
    Journal(
        "gu-IN",
        [entry("મને લાગે છે કે ડૉક્ટર જ ખૂની છે, પણ ખાતરી નથી.", mood="tense", chapter="7")],
        "They are not sure about the doctor",
    ),
    Journal(
        "kn-IN",
        [entry("ಈ ಪುಸ್ತಕ ಸ್ವಲ್ಪ ನಿಧಾನ ಅನ್ನಿಸ್ತು, ಆದ್ರೆ ಕೊನೆಯ ಪುಟಗಳು ತುಂಬಾ ಚೆನ್ನಾಗಿದ್ವು.", mood="calm")],
        "Slow, but the last pages were good",
    ),
    Journal(
        "pa-IN",
        [entry("ਮੈਨੂੰ ਉਹ ਕੁੜੀ ਬਹੁਤ ਪਸੰਦ ਆਈ। ਉਹ ਕਿਸੇ ਤੋਂ ਨਹੀਂ ਡਰਦੀ।", mood="happy")],
        "They liked the girl, who fears nobody",
    ),
    Journal(
        "od-IN",
        [entry("ଗପଟା ବହୁତ ଭଲ ଲାଗିଲା।", "ଶେଷରେ ମୁଁ କାନ୍ଦି ପକାଇଲି।", mood="sad")],
        "They liked the story, and cried at the end",
    ),
    Journal(
        "hi-IN",
        [entry(words="आज traffic बहुत था, और मुझे कल sabzi भी लानी है। चलो, बाद में बात करते हैं।")],
        "No recap, because nothing is about a book",
    ),
    Journal(
        "en-IN",
        [
            entry(
                "I cried when he sold the house.", "Will she come back?", mood="sad", chapter="9"
            ),
            entry("I understand the father now. He was only scared.", chapter="7", hours_ago=30),
            entry(
                "The letter was from the father! I was so angry with him.",
                chapter="5",
                hours_ago=60,
            ),
            entry("I don't trust the father.", "The village is lovely.", chapter="3", hours_ago=90),
            entry("It is a bit slow.", chapter="1", hours_ago=120),
        ],
        "The whole journey: slow, no trust, angry, understood, cried. Ends on her coming back",
        whole_book=True,
    ),
    Journal(
        "hi-IN",
        [
            entry(
                thought,
                chapter=str(chapter),
                hours_ago=ago * 24,
            )
            for ago, (chapter, thought) in enumerate(
                [
                    (12, "अंत पढ़ के मैं बहुत रोया।"),
                    (11, "मुझे लगा था वो लौट आएगा।"),
                    (10, "Anjali ने सबको माफ़ कर दिया, ये मुझे अच्छा लगा।"),
                    (9, "वो चुप्पी मुझे सबसे ज़्यादा लगी।"),
                    (8, "पापा पे बहुत गुस्सा आया।"),
                    (7, "चिट्ठी पापा ने लिखी थी, मैं हैरान रह गया।"),
                    (6, "मुझे पड़ोसी पे शक है।"),
                    (5, "नानी वाला हिस्सा पढ़ के अपनी नानी याद आ गई।"),
                    (4, "कहानी अब तेज़ हो गई है।"),
                    (1, "शुरुआत थोड़ी slow थी।"),
                ]
            )
        ],
        "About 45 seconds. The start, the end, and parts in between, in order",
        whole_book=True,
    ),
    Journal(
        "hi-IN",
        [
            entry(
                "कहानी की शुरुआत first page में Big Bang से हुई।",
                "Big Bang को Physics से relate किया गया।",
                "4 major revolutions के बारे में बात की गई।",
                hours_ago=1,
            ),
            entry(
                "पहले chapter में ज़्यादातर चीज़ें physics और biology के around में थीं।",
                "बाद में बाकी revolutions के बारे में बताया, जिसने Homo sapiens को shape किया।",
                hours_ago=1.1,
            ),
            entry(
                "मुझे लगा था ये सिर्फ़ history की book है।",
                "Author का लिखने का तरीका बहुत आसान है।",
                hours_ago=1.2,
            ),
        ],
        "One sitting. All of it, from thinking it was a history book to the 4 revolutions",
        whole_book=True,
    ),
    Journal(
        "en-IN",
        [
            entry("Farming made life harder for most people. I did not expect that.", hours_ago=1),
            entry(
                "Harari tells about four big revolutions.",
                "I liked the one about gossip.",
                hours_ago=1.1,
            ),
            entry("The book starts with the Big Bang.", "It was a bit slow.", hours_ago=1.2),
        ],
        'One sitting, from the Big Bang to farming. No "last time"',
        whole_book=True,
    ),
    # Someone who tapped "New journal" after each chapter
    *(
        Journal(
            "en-IN",
            [
                entry(
                    "This chapter was about making it obvious.",
                    "I kept my guitar in the cupboard for two years.",
                    "I took my guitar out today and put it next to the sofa.",
                    hours_ago=0.3,
                    new_session=True,
                ),
                entry(
                    "Don't say I want to run, say I am a runner.",
                    "Maybe I should just say I'm a reader.",
                    hours_ago=1.2,
                    new_session=True,
                ),
                entry("I do not fully buy the maths, but I like the idea.", hours_ago=2),
            ],
            look_for,
            whole_book=whole,
        )
        for whole, look_for in (
            (False, "Only the guitar"),
            (True, 'The maths, then the runner, then the guitar. No "last time"'),
        )
    ),
    Journal(
        "en-IN",
        [
            entry("I want to try it tomorrow.", "Will I keep it up?", hours_ago=50),
            entry("They meet their friends every day.", chapter="3", hours_ago=50.5),
            entry("They stop eating when they are 80 percent full.", chapter="2", hours_ago=51),
        ],
        'An old session, in order, and ends on the question. "That time", and no "last time"',
        session=True,
    ),
    Journal(
        "hi-IN",
        [
            entry("मुझे पड़ोसी पे शक है।", mood="tense", hours_ago=50),
            entry("कहानी अब तेज़ हो गई है।", chapter="4", hours_ago=51),
        ],
        "The same in Hindi: the story got faster, then the neighbour",
        session=True,
    ),
    # From messy speech to a recap, as in the app
    Journal(
        "en-IN",
        FROM_A_NEW_CHAPTER,
        'Short and clear, with "you read". No "you thought you skipped", no page and no title',
    ),
    Journal(
        "hi-IN",
        FROM_A_NEW_CHAPTER,
        "The same in everyday Hindi",
    ),
    Journal(
        "en-IN",
        [entry(words=MESSY[2].words, language="en-IN")],
        "Meera and the wet books, the guess about her brother, and ends on the question",
    ),
    # Long ones, where the ending once got lost
    *(
        Journal(
            language,
            [entry(words=words, language=language) for words in reversed(SAID[language])],
            'He stole the gold, not "you". Ends on "you cried too"',
        )
        for language in ("en-IN", "hi-IN", "od-IN", "ta-IN")
    ),
]


async def main(only: str = "") -> None:
    gap = timedelta(hours=load_settings().session_gap_hours)
    used = usage.start()
    sarvam = create_sarvam()
    for number, journal in enumerate(JOURNALS, 1):
        wanted = {"whole": journal.whole_book, "session": journal.session}
        if not wanted.get(only, True):
            continue
        write = recaps.write
        if journal.whole_book:
            write = whole_book.write
        elif journal.session:
            write = whole_book.write_session
        recap = await write(sarvam, journal.entries, journal.language, "latin", gap)
        print(f"\n{number}. {journal.language}  Good if: {journal.look_for}")
        print(f"   {recap.spoken if recap else 'No recap'}")
        if recap and recap.shown != recap.spoken:
            print(f"   {recap.shown}")
    await sarvam.close()
    read = sum(call.amount_in for call in used.calls)
    wrote = sum(call.amount_out or 0 for call in used.calls)
    print(f"\nAbout ₹{(read * RUPEES_IN + wrote * RUPEES_OUT) / 1_000_000:.2f}")
    if sarvam.fake:
        print("These came from the fake Sarvam, so they say nothing about the prompt.")


if __name__ == "__main__":
    asyncio.run(main(only=" ".join(sys.argv[1:])))
