import type { Language as SpokenLanguage } from '@/lib/api/settings';

type LanguageInfo = {
  /** Its name in its own letters */
  own: string;
  english: string;
  /** Sarvam's code. For Odia it is not the usual one */
  spoken: SpokenLanguage;
};

/** English, and the 10 Indian languages that Sarvam can both hear and speak */
export const languages = {
  hi: { own: 'हिन्दी', english: 'Hindi', spoken: 'hi-IN' },
  bn: { own: 'বাংলা', english: 'Bengali', spoken: 'bn-IN' },
  mr: { own: 'मराठी', english: 'Marathi', spoken: 'mr-IN' },
  te: { own: 'తెలుగు', english: 'Telugu', spoken: 'te-IN' },
  ta: { own: 'தமிழ்', english: 'Tamil', spoken: 'ta-IN' },
  gu: { own: 'ગુજરાતી', english: 'Gujarati', spoken: 'gu-IN' },
  kn: { own: 'ಕನ್ನಡ', english: 'Kannada', spoken: 'kn-IN' },
  or: { own: 'ଓଡ଼ିଆ', english: 'Odia', spoken: 'od-IN' },
  ml: { own: 'മലയാളം', english: 'Malayalam', spoken: 'ml-IN' },
  pa: { own: 'ਪੰਜਾਬੀ', english: 'Punjabi', spoken: 'pa-IN' },
  en: { own: 'English', english: 'English', spoken: 'en-IN' },
} as const satisfies Record<string, LanguageInfo>;

export type AppLanguage = keyof typeof languages;

export const languageIds = Object.keys(languages) as AppLanguage[];

export const isLanguage = (id: unknown): id is AppLanguage =>
  languageIds.some((known) => known === id);
