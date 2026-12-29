import type { Language, Script, Settings, Voice } from '@/lib/api/settings';
import { languageIds, languages, type useTranslation } from '@/lib/i18n';

type Translate = ReturnType<typeof useTranslation>['t'];

/** The first one speaks until they choose */
export const voices: [Voice, ...Voice[]] = ['woman', 'man'];
export const speakerOf = ({ voice }: Settings) => voice ?? voices[0];

const scriptNames = { native: 'ownLetters', latin: 'englishLetters' } as const;
export const scriptName = (script: Script | null, t: Translate) =>
  t(script ? `settings.${scriptNames[script]}` : 'settings.automatic');

export const appLanguageOf = (spoken: Language | null) =>
  languageIds.find((id) => languages[id].spoken === spoken);
export const languageName = (spoken: Language | null, t: Translate) => {
  const id = appLanguageOf(spoken);
  return id ? languages[id].own : t('settings.automatic');
};
