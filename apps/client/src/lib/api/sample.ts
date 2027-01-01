import { currentLanguage, i18nFor, languages, texts, type AppLanguage } from '@/lib/i18n';

import type { Entry } from './types';

/**
 * A book for people who want to try Blurt before they add their own. What the reader says about it
 * is ours, in `src/locales`, and nothing is copied from the book. The entries are ready-made, and
 * so is the recap: see `sampleRecaps.ts`, which also decides which book people get.
 *
 * The sample leaves the shelf as soon as there is a real book.
 */
export const SAMPLE_ID = 'sample';

/** Each one has its own texts, and its own folder of recaps */
export type SampleName = 'gandhi' | 'sherlock';

/** People who came before there was a choice have this one */
export const FIRST_SAMPLE: SampleName = 'gandhi';

type Said = Pick<Entry, 'mood' | 'transcript' | 'takeaways'>;
type SampleTexts = { title: string; author: string; said: Said[] };

function textsOf(name: SampleName, language: AppLanguage): SampleTexts {
  const t = i18nFor(language);
  if (name === 'sherlock') {
    return {
      title: t('sherlock.title'),
      author: t('sherlock.author'),
      // From "The Red-Headed League". They never tell how it ends
      said: [
        {
          mood: 'happy',
          transcript: t('sherlock.hairSaid'),
          takeaways: [t('sherlock.hairKept1'), t('sherlock.hairKept2')],
        },
        {
          mood: 'tense',
          transcript: t('sherlock.kneesSaid'),
          takeaways: [
            t('sherlock.kneesKept1'),
            t('sherlock.kneesKept2'),
            t('sherlock.kneesKept3'),
          ],
        },
      ],
    };
  }
  return {
    title: t('sample.title'),
    author: t('sample.author'),
    said: [
      {
        mood: 'happy',
        transcript: t('sample.spellingSaid'),
        takeaways: [t('sample.spellingKept1'), t('sample.spellingKept2')],
      },
      {
        mood: 'sad',
        transcript: t('sample.confessionSaid'),
        takeaways: [
          t('sample.confessionKept1'),
          t('sample.confessionKept2'),
          t('sample.confessionKept3'),
        ],
      },
    ],
  };
}

const DAY_MS = 24 * 60 * 60 * 1000;
const MINUTE_MS = 60 * 1000;

/** The book and its entries, as if they talked about it yesterday, so that today starts a new session */
export function sampleOf(name: SampleName, now: number, language = currentLanguage()) {
  const { title, author, said } = textsOf(name, language);
  const entries: Entry[] = said.map((words, index) => ({
    ...words,
    chapter: '',
    id: `${SAMPLE_ID}-${index + 1}`,
    client_id: `${SAMPLE_ID}-${index + 1}`,
    book_id: SAMPLE_ID,
    language: languages[language].spoken,
    transcript_shown: words.transcript,
    recap_available: true,
    created_at: new Date(now - DAY_MS + index * 10 * MINUTE_MS).toISOString(),
  }));
  return { title, author, entries };
}

/** True for the ready-made entries, and false for what they said themselves */
export const isSampleEntry = (id: string) => id.startsWith(`${SAMPLE_ID}-`);

const sherlockTitles = new Set(
  Object.values(texts).map(({ sherlock }) => sherlock.title),
);

/** It has a cover of its own, in every language */
export const isSherlock = (title: string) => sherlockTitles.has(title);
