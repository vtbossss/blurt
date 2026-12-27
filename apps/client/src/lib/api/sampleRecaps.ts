import recaps from '@sample-recaps/recaps.json';

import { currentLanguage, languages } from '@/lib/i18n';

type Spoken = keyof typeof recaps;

/** Only the one that plays is loaded. The Android app has all of them inside */
const sounds: Record<Spoken, number> = {
  'bn-IN': require('@sample-recaps/bn-IN.mp3'),
  'en-IN': require('@sample-recaps/en-IN.mp3'),
  'gu-IN': require('@sample-recaps/gu-IN.mp3'),
  'hi-IN': require('@sample-recaps/hi-IN.mp3'),
  'kn-IN': require('@sample-recaps/kn-IN.mp3'),
  'ml-IN': require('@sample-recaps/ml-IN.mp3'),
  'mr-IN': require('@sample-recaps/mr-IN.mp3'),
  'od-IN': require('@sample-recaps/od-IN.mp3'),
  'pa-IN': require('@sample-recaps/pa-IN.mp3'),
  'ta-IN': require('@sample-recaps/ta-IN.mp3'),
  'te-IN': require('@sample-recaps/te-IN.mp3'),
};

export type SampleRecap = {
  id: string;
  text_shown: string;
  seconds: number;
  /** A file inside the app */
  sound: number;
};

/** The ready recap of the sample book, in the language of the app. It needs no backend */
export function sampleRecap(): SampleRecap {
  const { spoken } = languages[currentLanguage()];
  const { text, seconds } = recaps[spoken];
  return { id: `sample-${spoken}`, text_shown: text, seconds, sound: sounds[spoken] };
}
