import gandhi from '@sample-recaps/recaps.json';
import sherlock from '@sample-recaps/sherlock/recaps.json';

import { languages, type AppLanguage } from '@/lib/i18n';

import type { SampleName } from './sample';

type Spoken = keyof typeof gandhi;
type Recaps = Record<Spoken, { text: string; seconds: number | null }>;

/** Only the one that plays is loaded. The Android app has all of them inside */
const gandhiSounds: Record<Spoken, number> = {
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

/** No sounds yet means that nobody gets the book yet */
const samples: Record<
  SampleName,
  { recaps: Recaps; sounds: Record<Spoken, number> | null }
> = {
  // To show it: `make` its sounds, and list them here like the others
  sherlock: { recaps: sherlock, sounds: null },
  gandhi: { recaps: gandhi, sounds: gandhiSounds },
};

/** The first one with a sound in every language is the book that new people get */
export const newestSample = (Object.keys(samples) as SampleName[]).find(
  (name) => samples[name].sounds !== null,
)!;

export type SampleRecap = {
  id: string;
  text_shown: string;
  seconds: number;
  /** A file inside the app */
  sound: number;
};

/** The ready recap of a sample book. It needs no backend */
export function sampleRecap(name: SampleName, language: AppLanguage): SampleRecap {
  const { spoken } = languages[language];
  const { recaps, sounds } = samples[name];
  const { text, seconds } = recaps[spoken];
  if (!sounds || seconds === null) throw new Error(`${name} has no sound yet`);
  return { id: `${name}-${spoken}`, text_shown: text, seconds, sound: sounds[spoken] };
}
