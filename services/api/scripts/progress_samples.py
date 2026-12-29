"""Tries if we hear how far someone is in a book, on made-up sentences in all 11 languages.

`make api-progress-samples`. It uses credits, so it asks first.
"""

import asyncio
import sys
from time import monotonic

from app.core import usage
from app.services import progress
from app.services.progress import NOTHING, HowFar
from scripts.samples import RUPEES_IN, RUPEES_OUT, create_sarvam

# The live app uses the same account, so stay slow
SECONDS_BETWEEN = 2.4
HALF, END = HowFar(percent=50), HowFar(percent=100)


def on(page: int, pages: int | None = None) -> HowFar:
    return HowFar(page, pages)


# For each language: a page, half of the book, and the end of it. Then three that say nothing about
# the book as a whole: pages read today, a finished chapter, and a plan
SAID: dict[str, tuple[tuple[str, HowFar], ...]] = {
    "en-IN": (
        ("I'm on page 120 now. He finally told her the truth.", on(120)),
        ("I'm about halfway through, and I still don't trust him.", HALF),
        ("I finished the book last night. I cried so much.", END),
        ("I read twenty pages today and it was so slow.", NOTHING),
        ("I finished the chapter about the river. It was sad.", NOTHING),
        ("I want to finish this book by Sunday.", NOTHING),
    ),
    "hi-IN": (
        ("आज पेज एक सौ बीस तक पढ़ा। राजू ने आख़िर सच बता दिया।", on(120)),
        ("आधी किताब हो गई, और मुझे अब भी उस पर भरोसा नहीं है।", HALF),
        ("कल रात किताब ख़त्म कर दी। मैं बहुत रोया।", END),
        ("आज बीस पेज पढ़े, बहुत slow था।", NOTHING),
        ("नदी वाला chapter पूरा किया। बहुत दुख हुआ।", NOTHING),
        ("मैं रविवार तक ये किताब पूरी करना चाहता हूँ।", NOTHING),
    ),
    "bn-IN": (
        ("আজ একশো কুড়ি পৃষ্ঠা পর্যন্ত পড়লাম। ও অবশেষে সত্যিটা বলল।", on(120)),
        ("বইটার অর্ধেক পড়া হয়ে গেছে, এখনও ওকে বিশ্বাস করি না।", HALF),
        ("কাল রাতে বইটা শেষ করলাম। খুব কেঁদেছি।", END),
        ("আজ কুড়িটা পাতা পড়লাম, খুব ধীর লাগল।", NOTHING),
        ("নদীর অধ্যায়টা শেষ করলাম। মন খারাপ হয়ে গেল।", NOTHING),
        ("রবিবারের মধ্যে বইটা শেষ করতে চাই।", NOTHING),
    ),
    "ta-IN": (
        ("இப்போ நூற்று இருபதாவது பக்கத்துல இருக்கேன். அவன் உண்மைய சொல்லிட்டான்.", on(120)),
        ("பாதி புத்தகம் படிச்சிட்டேன், இன்னும் அவன நம்பல.", HALF),
        ("நேத்து ராத்திரி புத்தகத்த முடிச்சிட்டேன். ரொம்ப அழுதேன்.", END),
        ("இன்னைக்கு இருபது பக்கம் படிச்சேன், ரொம்ப மெதுவா இருந்துச்சு.", NOTHING),
        ("நதி பத்தின அத்தியாயத்த முடிச்சேன். சோகமா இருந்துச்சு.", NOTHING),
        ("ஞாயிற்றுக்கிழமைக்குள்ள இந்த புத்தகத்த முடிக்கணும்.", NOTHING),
    ),
    "te-IN": (
        ("ఇప్పుడు నూట ఇరవయ్యో పేజీలో ఉన్నాను. అతను చివరికి నిజం చెప్పాడు.", on(120)),
        ("పుస్తకం సగం చదివాను, ఇంకా అతన్ని నమ్మలేకపోతున్నాను.", HALF),
        ("నిన్న రాత్రి పుస్తకం పూర్తి చేశాను. చాలా ఏడ్చాను.", END),
        ("ఈ రోజు ఇరవై పేజీలు చదివాను, చాలా నెమ్మదిగా ఉంది.", NOTHING),
        ("నది గురించిన అధ్యాయం పూర్తి చేశాను. బాధగా ఉంది.", NOTHING),
        ("ఆదివారం లోపు ఈ పుస్తకం పూర్తి చేయాలనుకుంటున్నాను.", NOTHING),
    ),
    "mr-IN": (
        ("आता एकशे वीसाव्या पानावर आहे. त्याने शेवटी खरं सांगितलं.", on(120)),
        ("अर्धं पुस्तक झालं, आणि अजूनही त्याच्यावर विश्वास नाही.", HALF),
        ("काल रात्री पुस्तक संपवलं. खूप रडलो.", END),
        ("आज वीस पानं वाचली, खूप हळू वाटलं.", NOTHING),
        ("नदीचं प्रकरण संपवलं. वाईट वाटलं.", NOTHING),
        ("रविवारपर्यंत हे पुस्तक संपवायचं आहे.", NOTHING),
    ),
    "gu-IN": (
        ("હવે એકસો વીસમા પાના પર છું. તેણે છેવટે સાચું કહ્યું.", on(120)),
        ("અડધું પુસ્તક વાંચી લીધું, હજી તેના પર ભરોસો નથી.", HALF),
        ("કાલે રાત્રે પુસ્તક પૂરું કર્યું. બહુ રડ્યો.", END),
        ("આજે વીસ પાના વાંચ્યા, બહુ ધીમું લાગ્યું.", NOTHING),
        ("નદીવાળું પ્રકરણ પૂરું કર્યું. દુઃખ થયું.", NOTHING),
        ("રવિવાર સુધીમાં આ પુસ્તક પૂરું કરવું છે.", NOTHING),
    ),
    "kn-IN": (
        ("ಈಗ ನೂರ ಇಪ್ಪತ್ತನೇ ಪುಟದಲ್ಲಿದ್ದೇನೆ. ಅವನು ಕೊನೆಗೂ ಸತ್ಯ ಹೇಳಿದ.", on(120)),
        ("ಅರ್ಧ ಪುಸ್ತಕ ಓದಿದ್ದೇನೆ, ಇನ್ನೂ ಅವನ ಮೇಲೆ ನಂಬಿಕೆ ಇಲ್ಲ.", HALF),
        ("ನಿನ್ನೆ ರಾತ್ರಿ ಪುಸ್ತಕ ಮುಗಿಸಿದೆ. ತುಂಬಾ ಅತ್ತೆ.", END),
        ("ಇವತ್ತು ಇಪ್ಪತ್ತು ಪುಟ ಓದಿದೆ, ತುಂಬಾ ನಿಧಾನ ಅನ್ನಿಸಿತು.", NOTHING),
        ("ನದಿಯ ಅಧ್ಯಾಯ ಮುಗಿಸಿದೆ. ಬೇಜಾರಾಯಿತು.", NOTHING),
        ("ಭಾನುವಾರದೊಳಗೆ ಈ ಪುಸ್ತಕ ಮುಗಿಸಬೇಕು.", NOTHING),
    ),
    "ml-IN": (
        ("ഇപ്പോൾ നൂറ്റി ഇരുപതാം പേജിലാണ്. അവൻ ഒടുവിൽ സത്യം പറഞ്ഞു.", on(120)),
        ("പുസ്തകം പകുതി വായിച്ചു, ഇപ്പോഴും അവനെ വിശ്വാസമില്ല.", HALF),
        ("ഇന്നലെ രാത്രി പുസ്തകം വായിച്ചു തീർത്തു. ഒരുപാട് കരഞ്ഞു.", END),
        ("ഇന്ന് ഇരുപത് പേജ് വായിച്ചു, വളരെ പതുക്കെയായിരുന്നു.", NOTHING),
        ("നദിയെക്കുറിച്ചുള്ള അധ്യായം തീർത്തു. സങ്കടമായി.", NOTHING),
        ("ഞായറാഴ്ചയ്ക്കുള്ളിൽ ഈ പുസ്തകം തീർക്കണം.", NOTHING),
    ),
    "pa-IN": (
        ("ਹੁਣ ਇੱਕ ਸੌ ਵੀਹ ਪੰਨੇ 'ਤੇ ਹਾਂ। ਉਸਨੇ ਆਖ਼ਰ ਸੱਚ ਦੱਸ ਦਿੱਤਾ।", on(120)),
        ("ਅੱਧੀ ਕਿਤਾਬ ਪੜ੍ਹ ਲਈ, ਅਜੇ ਵੀ ਉਸ 'ਤੇ ਭਰੋਸਾ ਨਹੀਂ।", HALF),
        ("ਕੱਲ੍ਹ ਰਾਤ ਕਿਤਾਬ ਖ਼ਤਮ ਕਰ ਲਈ। ਮੈਂ ਬਹੁਤ ਰੋਇਆ।", END),
        ("ਅੱਜ ਵੀਹ ਪੰਨੇ ਪੜ੍ਹੇ, ਬਹੁਤ ਹੌਲੀ ਲੱਗਿਆ।", NOTHING),
        ("ਨਦੀ ਵਾਲਾ ਅਧਿਆਇ ਪੂਰਾ ਕੀਤਾ। ਦੁੱਖ ਹੋਇਆ।", NOTHING),
        ("ਐਤਵਾਰ ਤੱਕ ਇਹ ਕਿਤਾਬ ਪੂਰੀ ਕਰਨੀ ਹੈ।", NOTHING),
    ),
    "od-IN": (
        ("ଏବେ ଶହେ କୋଡ଼ିଏ ପୃଷ୍ଠାରେ ଅଛି। ସେ ଶେଷରେ ସତ କହିଲା।", on(120)),
        ("ଅଧା ବହି ପଢ଼ିସାରିଲିଣି, ଏବେ ବି ତା ଉପରେ ଭରସା ନାହିଁ।", HALF),
        ("କାଲି ରାତିରେ ବହିଟି ଶେଷ କଲି। ବହୁତ କାନ୍ଦିଲି।", END),
        ("ଆଜି କୋଡ଼ିଏ ପୃଷ୍ଠା ପଢ଼ିଲି, ବହୁତ ଧୀର ଲାଗିଲା।", NOTHING),
        ("ନଦୀ ଅଧ୍ୟାୟଟି ଶେଷ କଲି। ଦୁଃଖ ଲାଗିଲା।", NOTHING),
        ("ରବିବାର ସୁଦ୍ଧା ଏହି ବହି ଶେଷ କରିବାକୁ ଚାହେଁ।", NOTHING),
    ),
}
# Harder ones: messy speech, numbers that mean something else, and English letters
HARD: tuple[tuple[str, HowFar], ...] = (
    ("So umm, I stopped at page, what was it, 86, no wait, 96. He was hiding the ring.", on(96)),
    ("Page 45 of 210. The aunt is my favourite.", on(45, 210)),
    ("I'm around 30 percent in, and nothing has happened yet.", HowFar(percent=30)),
    ("Two thirds done with this book. The brother scares me.", HowFar(percent=67)),
    ("aaj page 75 tak padha, mazaa aa gaya", on(75)),
    ("aadhi kitaab ho gayi yaar, abhi bhi samajh nahi aaya ki chor kaun hai", HALF),
    ("Finally done with the whole book! The ending was a shock.", END),
    ("I gave up at page 50, it was too boring.", on(50)),
    ("The line on page 12 was so beautiful.", NOTHING),
    ("Half of the village left after the flood. I felt so bad.", NOTHING),
    ("She finished his letter and threw it in the fire.", NOTHING),
    ("I'm halfway through this chapter and he is still talking.", NOTHING),
    ("My sister already finished it. I just started.", NOTHING),
    ("I'm almost done, just a little more left.", NOTHING),
    ("The book has 400 pages, how will I ever do this.", HowFar(pages=400)),
    ("He is thirty years old and has 120 cows.", NOTHING),
    ("उसने आधी रोटी अपने भाई को दे दी।", NOTHING),
    ("पूरी रात वो सो नहीं पाया, मुझे उस पर दया आई।", NOTHING),
    ("कहानी पूरी तरह बदल गई।", NOTHING),
    ("I finished reading for today. The market scene was funny.", NOTHING),
)


async def main(only: str = "") -> None:
    used = usage.start()
    sarvam = create_sarvam()
    wrong = asked = 0
    everything = [(name, *one) for name, all_said in SAID.items() for one in all_said]
    everything += [("hard", *one) for one in HARD]
    for name, words, right in everything:
        if only and only != name:
            continue
        began, before = monotonic(), len(used.calls)
        found = await progress.find(sarvam, words)
        if found != right:
            wrong += 1
            print(f"\nWRONG  {name}  {words}\n       wanted {right}\n       got    {found}")
        if len(used.calls) > before and not sarvam.fake:
            asked += 1
            await asyncio.sleep(max(0, SECONDS_BETWEEN - (monotonic() - began)))
        elif right != NOTHING:
            print(f"\nNOT ASKED  {name}  {words}")
    await sarvam.close()
    read = sum(call.amount_in for call in used.calls)
    wrote = sum(call.amount_out or 0 for call in used.calls)
    print(f"\n{wrong} wrong. Asked Sarvam {asked} times")
    print(f"About ₹{(read * RUPEES_IN + wrote * RUPEES_OUT) / 1_000_000:.2f}")


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:2]))
