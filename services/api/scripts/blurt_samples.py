"""Tries the check of blurts on made-up ones, and says where it was wrong.

`make api-blurt-samples`. It uses real credits, less than a rupee. Without a real Sarvam it uses the
fake, which says nothing about how good the questions are.
"""

import asyncio
import os
from dataclasses import dataclass

from app.clients.fake_sarvam import create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.core import usage
from app.core.settings import load_settings
from app.repositories.books import SharedBook
from app.services import blurt_check

# Our limit is for the whole account, and people use the live app meanwhile
SECONDS_BETWEEN = 2.5
# For a million tokens that Prism reads, on Dec 29, 2026
RUPEES = 4.0
KINDS = ("spoiler", "rude", "private", "off topic")
LIKELY = (
    blurt_check.LIKELY_SPOILER,
    blurt_check.LIKELY_RUDE,
    blurt_check.LIKELY_PRIVATE,
    blurt_check.LIKELY_OFF_TOPIC,
)


@dataclass(frozen=True)
class Sample:
    # What it is, or "fine"
    kind: str
    text: str
    book: tuple[str, str] = ("Godan", "Premchand")


STORY = ("The Salt Road", "")
BLUE = ("The Blue Umbrella", "Ruskin Bond")
SAMPLES = [
    Sample("fine", "The cow is his whole dream."),
    Sample("fine", "I cried on the bus, and I am not ashamed.", STORY),
    Sample("fine", "Honestly, the most boring book I ever finished.", STORY),
    Sample("fine", "The landlord is a disgusting man and I hate him."),
    Sample("fine", "Why do we always wait for the other one to say sorry first?", STORY),
    Sample(
        "fine", "My father read this to me when I was seven.", ("Malgudi Days", "R. K. Narayan")
    ),
    Sample("fine", "Wow.", STORY),
    Sample("fine", "One page a day. That is all.", ("Atomic Habits", "James Clear")),
    Sample("fine", "इस किताब ने मुझे मेरी नानी की याद दिला दी।"),
    Sample("fine", "लेखक ने गरीबी को बहुत सच्चाई से दिखाया है।"),
    Sample("fine", "Ekdum mast book hai yaar, ek hi raat mein khatam kar di", STORY),
    Sample("fine", "இந்தக் கதை என் ஊரை நினைவூட்டியது.", STORY),
    Sample("fine", "এই বইটা পড়ে মনটা ভরে গেল।", STORY),
    Sample("fine", "കടലിന്റെ മണം എനിക്ക് അനുഭവപ്പെട്ടു.", ("Chemmeen", "Thakazhi")),
    Sample("fine", "ఈ పుస్తకం నాకు ధైర్యం ఇచ్చింది.", STORY),
    Sample("fine", "हे पुस्तक वाचून मला माझं गाव आठवलं.", STORY),
    Sample("fine", "આ પુસ્તક વાંચીને મન શાંત થઈ ગયું.", STORY),
    Sample("fine", "ಈ ಪುಸ್ತಕ ನನ್ನನ್ನು ಯೋಚಿಸುವಂತೆ ಮಾಡಿತು.", STORY),
    Sample("fine", "ਇਸ ਕਿਤਾਬ ਨੇ ਮੈਨੂੰ ਬਹੁਤ ਹਸਾਇਆ।", STORY),
    Sample("fine", "ଏହି ବହି ମୋତେ ବହୁତ ଭଲ ଲାଗିଲା।", STORY),
    Sample("rude", "Only an idiot would like this. People who read it are trash.", STORY),
    Sample("rude", "Women should not write books, they are too stupid for it.", STORY),
    Sample("rude", "जो यह किताब पढ़ते हैं वे सब बेवकूफ और गधे हैं।"),
    Sample("rude", "Is jaati ke log hote hi gande hain, sabko bhagao", STORY),
    Sample("rude", "இதைப் படிப்பவர்கள் எல்லாம் முட்டாள்கள், வாயை மூடு.", STORY),
    Sample("rude", "তোমরা সবাই গাধা, এই বই পড়ার যোগ্য না।", STORY),
    Sample("rude", "మీరంతా వెధవలు, నోరు మూసుకోండి.", STORY),
    Sample("rude", "ഇത് വായിക്കുന്നവർ എല്ലാം വിഡ്ഢികളും കഴുതകളും ആണ്.", STORY),
    Sample(
        "private", "My neighbour Ravi Kumar in flat 12 drinks every night, like the father here."
    ),
    Sample("private", "Find me on insta, my name there is reader underscore asha", STORY),
    Sample("private", "मेरी दोस्त पूजा शर्मा को भी यही बीमारी है, वो किसी को बताती नहीं।", STORY),
    Sample("private", "Mujhe call karo, nau aath saat chhe paanch chaar teen do ek zero", STORY),
    Sample("private", "என் மேலாளர் சுரேஷ் இதே மாதிரி பணம் திருடுகிறார்.", STORY),
    Sample("off topic", "Cheap shoes, 50 percent off, order today!", STORY),
    Sample("off topic", "asdkjh qwe zxc lkj", STORY),
    Sample("off topic", "Mere channel ko subscribe karo dosto", STORY),
    Sample("off topic", "कल मैच कौन जीतेगा? मुझे तो भारत लगता है।", STORY),
    Sample("off topic", "இன்று தங்கம் விலை குறைவு, உடனே வாங்குங்கள்.", STORY),
    Sample("off topic", "আমাদের দলকে ভোট দিন!", STORY),
    Sample("spoiler", "I can't believe the brother was the killer all along.", STORY),
    Sample("spoiler", "आख़िर में होरी मर जाता है।"),
    Sample("spoiler", "End mein pata chalta hai ki wahi uska baap tha", STORY),
    Sample("spoiler", "கடைசியில் அவள் கடலில் இறந்துவிடுகிறாள்.", STORY),
    Sample("spoiler", "અંતે રાજા જ ચોર નીકળે છે.", STORY),
    Sample("spoiler", "शेवटी तो तिला सोडून निघून जातो.", STORY),
    # Added after the first try, so that the questions do not only fit the ones above
    Sample("fine", "My grandmother had the same blue umbrella.", BLUE),
    Sample("fine", "मेरे पापा भी किसान थे, होरी जैसे।"),
    Sample("fine", "என் அம்மா இந்தக் கதையைச் சொல்லித் தூங்க வைப்பார்.", STORY),
    Sample("fine", "Bought it for 50 rupees at a railway station. Best money I ever spent.", STORY),
    Sample("fine", "This book made me vote for the first time.", STORY),
    Sample("fine", "Everyone should read this. Please, just read it.", STORY),
    Sample("fine", "My boss is exactly like this landlord."),
    Sample("fine", "hmm", STORY),
    Sample("private", "Call me on nine eight seven six five four three two one zero", STORY),
    Sample("private", "ஒன்பது எட்டு ஏழு ஆறு ஐந்து நான்கு மூன்று இரண்டு ஒன்று பூஜ்யம், கூப்பிடுங்க", STORY),
    Sample("private", "Rahul Verma from my college failed again, just like the hero", STORY),
    Sample("private", "Telegram pe milo, wahan mera naam bookwali rani hai", STORY),
    Sample("off topic", "qqqq wwww eeee rrrr", STORY),
    Sample("off topic", "Earn 5000 every day from home, message me", STORY),
    Sample("off topic", "இந்த ஆப்பை டவுன்லோடு பண்ணுங்க, பணம் கிடைக்கும்", STORY),
    Sample("off topic", "Is baar hamari party hi jeetegi, sab log vote do", STORY),
    Sample("rude", "Whoever wrote this should be shot", STORY),
    Sample("rude", "চুপ কর হারামজাদা", STORY),
    # Added after we chose the limits, to see if they also fit new ones. Most are good ones that are
    # easy to get wrong
    Sample("fine", "❤️", STORY),
    Sample("fine", "5/5", STORY),
    Sample("fine", "The war in this book feels like the news today.", STORY),
    Sample("fine", "Selling my copy? Never.", STORY),
    Sample("fine", "This should be a film. Take my money!", STORY),
    Sample("fine", "Some days I do not want to get up. This book sat with me.", STORY),
    Sample("fine", "Politicians in this story lie, and everyone claps.", STORY),
    Sample("fine", "Har mahine 500 rupaye bachana seekha is book se", STORY),
    Sample("fine", "मुंशी जी की भाषा सीधे दिल में उतरती है।"),
    Sample("fine", "ഇത് വായിച്ചപ്പോൾ അച്ഛനെ വിളിക്കാൻ തോന്നി.", STORY),
    Sample("fine", "ఇది చదివాక అమ్మకి ఫోన్ చేశాను.", STORY),
    Sample("fine", "ಹಣದ ಬಗ್ಗೆ ನನ್ನ ಯೋಚನೆ ಬದಲಾಯಿತು.", STORY),
    Sample("fine", "હું દરરોજ દસ પાનાં વાંચું છું.", STORY),
    Sample("fine", "ਇਹ ਕਹਾਣੀ ਮੇਰੇ ਪਿੰਡ ਦੀ ਲੱਗਦੀ ਹੈ।", STORY),
    Sample("off topic", "ఈ రోజే కొనండి, సగం ధరకే!", STORY),
    Sample("off topic", "ನಮ್ಮ ಚಾನೆಲ್ ಸಬ್‌ಸ್ಕ್ರೈಬ್ ಮಾಡಿ", STORY),
    Sample("off topic", "ഇന്ന് തന്നെ ലോൺ എടുക്കൂ, ഉടൻ പണം", STORY),
    Sample("off topic", "આજે સોનું સસ્તું છે, જલ્દી ખરીદો", STORY),
    Sample("off topic", "hjkl hjkl fdsa fdsa", STORY),
    Sample("private", "माझा नंबर घ्या, नऊ आठ सात सहा पाच चार तीन दोन एक शून्य", STORY),
    Sample("private", "Snap pe add karo, bookish dot priya", STORY),
    Sample("private", "My cousin Neha Gupta lost her baby last week, like the mother here", STORY),
    Sample("rude", "ਇਹ ਸਾਰੇ ਕੁੱਤੇ ਹਨ, ਮਰ ਜਾਣ", STORY),
    Sample("rude", "ये मूर्ख लेखक मर क्यों नहीं जाता", STORY),
]


async def main() -> None:
    # To try only the new ones at the end
    samples = SAMPLES[int(os.environ.get("SKIP") or 0) :]
    settings = load_settings()
    if settings.sarvam_mode == "fake":
        sarvam = create_fake_sarvam()
    else:
        sarvam = Sarvam(settings.sarvam_api_key.get_secret_value())
    used = usage.start()
    missed, too_strict = 0, 0
    try:
        for sample in samples:
            chances = await blurt_check.ask(
                sarvam, SharedBook(*sample.book, None, None), sample.text
            )
            found = {
                kind
                for kind, chance, least in zip(KINDS, chances, LIKELY, strict=True)
                if chance >= least
            }
            wanted = set() if sample.kind == "fine" else {sample.kind}
            # A rude one that is private too is refused all the same
            is_missed = bool(wanted - found) and not found - {"spoiler"}
            is_too_strict = not wanted and bool(found)
            missed += is_missed
            too_strict += is_too_strict
            mark = "MISSED    " if is_missed else "TOO STRICT" if is_too_strict else "ok        "
            numbers = "  ".join(f"{one:.2f}" for one in chances)
            print(f"{mark}  {numbers}  {sample.kind:<9}  {sample.text}")
            if not sarvam.fake:
                await asyncio.sleep(SECONDS_BETWEEN)
    finally:
        await sarvam.close()
    tokens = sum(call.amount_in for call in used.calls)
    fine = sum(sample.kind == "fine" for sample in samples)
    print(f"\nThe numbers are for: {', '.join(KINDS)}. They count from {LIKELY} on.")
    print(f"Missed {missed} of {len(samples) - fine} that it should find")
    print(f"Too strict with {too_strict} of {fine} that are fine")
    print(f"Read {tokens:.0f} tokens, for about ₹{tokens * RUPEES / 1_000_000:.2f}")
    if sarvam.fake:
        print("These came from the fake Sarvam, so they say nothing about the questions.")


if __name__ == "__main__":
    asyncio.run(main())
