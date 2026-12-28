import type { Language as SpokenLanguage } from '@/lib/api/settings';

type LanguageInfo = {
  /** Its name in its own letters */
  own: string;
  /** "In Hindi", in Hindi itself */
  spokenIn: string;
  english: string;
  /** Sarvam's code. For Odia it is not the usual one */
  spoken: SpokenLanguage;
};

/** English, and the 10 Indian languages that Sarvam can both hear and speak */
export const languages = {
  hi: { own: 'हिन्दी', spokenIn: 'हिन्दी में', english: 'Hindi', spoken: 'hi-IN' },
  bn: { own: 'বাংলা', spokenIn: 'বাংলায়', english: 'Bengali', spoken: 'bn-IN' },
  mr: { own: 'मराठी', spokenIn: 'मराठीत', english: 'Marathi', spoken: 'mr-IN' },
  te: { own: 'తెలుగు', spokenIn: 'తెలుగులో', english: 'Telugu', spoken: 'te-IN' },
  ta: { own: 'தமிழ்', spokenIn: 'தமிழில்', english: 'Tamil', spoken: 'ta-IN' },
  gu: { own: 'ગુજરાતી', spokenIn: 'ગુજરાતીમાં', english: 'Gujarati', spoken: 'gu-IN' },
  kn: { own: 'ಕನ್ನಡ', spokenIn: 'ಕನ್ನಡದಲ್ಲಿ', english: 'Kannada', spoken: 'kn-IN' },
  or: { own: 'ଓଡ଼ିଆ', spokenIn: 'ଓଡ଼ିଆରେ', english: 'Odia', spoken: 'od-IN' },
  ml: { own: 'മലയാളം', spokenIn: 'മലയാളത്തിൽ', english: 'Malayalam', spoken: 'ml-IN' },
  pa: { own: 'ਪੰਜਾਬੀ', spokenIn: 'ਪੰਜਾਬੀ ਵਿੱਚ', english: 'Punjabi', spoken: 'pa-IN' },
  en: { own: 'English', spokenIn: 'in English', english: 'English', spoken: 'en-IN' },
} as const satisfies Record<string, LanguageInfo>;

export type AppLanguage = keyof typeof languages;

export const languageIds = Object.keys(languages) as AppLanguage[];

export const isLanguage = (id: unknown): id is AppLanguage =>
  languageIds.some((known) => known === id);
