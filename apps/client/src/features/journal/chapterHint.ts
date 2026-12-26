/** The word for chapter, as people say it in English and in each Indian script */
const WORDS =
  'chapter चैप्टर चॅप्टर अध्याय চ্যাপ্টার অধ্যায় ਚੈਪਟਰ ਅਧਿਆਇ ચેપ્ટર પ્રકરણ ଅଧ୍ୟାୟ சாப்டர் அத்தியாயம் చాప్టర్ అధ్యాయం ಚಾಪ್ಟರ್ ಅಧ್ಯಾಯ ചാപ്റ്റർ അധ്യായം';
// Some letters can be written in two ways that look the same. NFC picks one
const CHAPTER = new RegExp(
  `(?:${WORDS.normalize('NFC').split(' ').join('|')})\\s*(\\p{Nd}{1,3})`,
  'iu',
);

/** Every script's digits come in blocks of ten that start at a zero */
const ZEROS = [0x30, 0x966, 0x9e6, 0xa66, 0xae6, 0xb66, 0xbe6, 0xc66, 0xce6, 0xd66];

const toLatinDigits = (digits: string) =>
  [...digits]
    .map((digit) => {
      const code = digit.codePointAt(0)!;
      const zero = ZEROS.find((start) => code >= start && code < start + 10);
      return zero === undefined ? '' : String(code - zero);
    })
    .join('');

/**
 * The chapter someone says they have reached. Only later ones: people often talk about an
 * earlier chapter without going back to it.
 */
export function chapterHint(transcript: string, current: string): string | null {
  const said = CHAPTER.exec(transcript.normalize('NFC'))?.[1];
  if (!said) return null;
  const chapter = Number(toLatinDigits(said));
  const now = /^\d+$/.test(current) ? Number(current) : 0;
  return chapter > now ? String(chapter) : null;
}
