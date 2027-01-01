"""The email with a login code. Short, without links or pictures, so that it is less likely to
end up in spam."""

from typing import Literal

# The languages of the app, in its own codes
type AppLanguage = Literal["bn", "en", "gu", "hi", "kn", "ml", "mr", "or", "pa", "ta", "te"]

# The subject, the line with the code, and what else to know
_TEXTS: dict[AppLanguage, tuple[str, str, str]] = {
    "bn": (
        "{code} আপনার Blurt কোড",
        "Blurt-এ লগ ইন করার জন্য আপনার কোড: {code}",
        "এটি {minutes} মিনিট কাজ করবে। আপনি এটি না চেয়ে থাকলে এই ইমেলটি উপেক্ষা করুন। "
        "এই কোডটি কাউকে বলবেন না।",
    ),
    "en": (
        "{code} is your Blurt code",
        "Your code to log in to Blurt: {code}",
        "It works for {minutes} minutes. If you did not ask for this, ignore this email. "
        "Never share this code with anyone.",
    ),
    "gu": (
        "{code} તમારો Blurt કોડ છે",
        "Blurt માં લૉગ ઇન કરવા માટે તમારો કોડ: {code}",
        "તે {minutes} મિનિટ સુધી કામ કરશે. જો તમે આ માંગ્યો ન હોય, તો આ ઈમેલને અવગણો. આ કોડ કોઈને કહેશો નહીં.",
    ),
    "hi": (
        "{code} आपका Blurt कोड है",
        "Blurt में लॉग इन करने का आपका कोड: {code}",
        "यह {minutes} मिनट तक काम करेगा। अगर आपने यह नहीं माँगा था, तो इस ईमेल को अनदेखा करें। "
        "यह कोड किसी को न बताएँ।",
    ),
    "kn": (
        "{code} ನಿಮ್ಮ Blurt ಕೋಡ್",
        "Blurt ಗೆ ಲಾಗಿನ್ ಆಗಲು ನಿಮ್ಮ ಕೋಡ್: {code}",
        "ಇದು {minutes} ನಿಮಿಷ ಕೆಲಸ ಮಾಡುತ್ತದೆ. ನೀವು ಇದನ್ನು ಕೇಳಿಲ್ಲದಿದ್ದರೆ, ಈ ಇಮೇಲ್ ಅನ್ನು ನಿರ್ಲಕ್ಷಿಸಿ. "
        "ಈ ಕೋಡ್ ಅನ್ನು ಯಾರಿಗೂ ಹೇಳಬೇಡಿ.",
    ),
    "ml": (
        "{code} നിങ്ങളുടെ Blurt കോഡ് ആണ്",
        "Blurt-ൽ ലോഗിൻ ചെയ്യാനുള്ള നിങ്ങളുടെ കോഡ്: {code}",
        "ഇത് {minutes} മിനിറ്റ് പ്രവർത്തിക്കും. നിങ്ങൾ ഇത് ആവശ്യപ്പെട്ടിട്ടില്ലെങ്കിൽ, ഈ ഇമെയിൽ അവഗണിക്കുക. "
        "ഈ കോഡ് ആരോടും പറയരുത്.",
    ),
    "mr": (
        "{code} हा तुमचा Blurt कोड आहे",
        "Blurt मध्ये लॉग इन करण्यासाठी तुमचा कोड: {code}",
        "तो {minutes} मिनिटे चालेल. तुम्ही हा मागितला नसेल, तर या ईमेलकडे दुर्लक्ष करा. "
        "हा कोड कोणालाही सांगू नका.",
    ),
    "or": (
        "{code} ଆପଣଙ୍କ Blurt କୋଡ୍",
        "Blurt ରେ ଲଗ୍ ଇନ୍ କରିବା ପାଇଁ ଆପଣଙ୍କ କୋଡ୍: {code}",
        "ଏହା {minutes} ମିନିଟ୍ କାମ କରିବ। ଯଦି ଆପଣ ଏହା ମାଗି ନାହାଁନ୍ତି, ତେବେ ଏହି ଇମେଲ୍‌କୁ ଅଣଦେଖା କରନ୍ତୁ। ଏହି କୋଡ୍ କାହାକୁ କୁହନ୍ତୁ ନାହିଁ।",
    ),
    "pa": (
        "{code} ਤੁਹਾਡਾ Blurt ਕੋਡ ਹੈ",
        "Blurt ਵਿੱਚ ਲੌਗ ਇਨ ਕਰਨ ਲਈ ਤੁਹਾਡਾ ਕੋਡ: {code}",
        "ਇਹ {minutes} ਮਿੰਟ ਕੰਮ ਕਰੇਗਾ। ਜੇ ਤੁਸੀਂ ਇਹ ਨਹੀਂ ਮੰਗਿਆ ਸੀ, ਤਾਂ ਇਸ ਈਮੇਲ ਨੂੰ ਅਣਡਿੱਠ ਕਰੋ। ਇਹ ਕੋਡ ਕਿਸੇ ਨੂੰ ਨਾ ਦੱਸੋ।",
    ),
    "ta": (
        "{code} உங்கள் Blurt குறியீடு",
        "Blurt-இல் உள்நுழைய உங்கள் குறியீடு: {code}",
        "இது {minutes} நிமிடங்கள் வேலை செய்யும். நீங்கள் இதைக் கேட்கவில்லை என்றால், இந்த மின்னஞ்சலைப் "
        "புறக்கணியுங்கள். இந்தக் குறியீட்டை யாரிடமும் சொல்லாதீர்கள்.",
    ),
    "te": (
        "{code} మీ Blurt కోడ్",
        "Blurt లో లాగిన్ అవ్వడానికి మీ కోడ్: {code}",
        "ఇది {minutes} నిమిషాలు పనిచేస్తుంది. మీరు దీన్ని అడగకపోతే, ఈ ఇమెయిల్‌ను పట్టించుకోకండి. ఈ కోడ్‌ను ఎవరికీ చెప్పకండి.",
    ),
}


def write(language: AppLanguage, code: str, minutes: int) -> tuple[str, str]:
    """The subject and the text."""
    subject, line, more = (part.format(code=code, minutes=minutes) for part in _TEXTS[language])
    return subject, f"{line}\n\n{more}\n"
