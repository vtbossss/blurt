import { currentLanguage, languages, t } from '@/lib/i18n';

import type { Entry } from './types';

/**
 * A book for people who want to try Blurt before they add their own: Gandhi's autobiography.
 * It is in print in every language that Blurt speaks, so each one can be tried and shown with
 * the same book. What the reader says about it is ours, in `src/locales`, and nothing is
 * copied from the book. The entries are ready-made, so the recap works at once.
 *
 * The sample leaves the shelf as soon as there is a real book.
 */
export const SAMPLE_ID = 'sample';

/** In the language of the app */
export const sampleBook = () => ({
  id: SAMPLE_ID,
  title: t('sample.title'),
  author: t('sample.author'),
  cover_url: null,
  catalogue_id: 'blurt/sample',
});

const DAY_MS = 24 * 60 * 60 * 1000;
const MINUTE_MS = 60 * 1000;

/** The chapters are the real ones, in part 1 of the book */
const said = (): Pick<Entry, 'chapter' | 'mood' | 'transcript' | 'takeaways'>[] => [
  {
    chapter: '2',
    mood: 'happy',
    transcript: t('sample.spellingSaid'),
    takeaways: [t('sample.spellingKept1'), t('sample.spellingKept2')],
  },
  {
    chapter: '8',
    mood: 'sad',
    transcript: t('sample.confessionSaid'),
    takeaways: [
      t('sample.confessionKept1'),
      t('sample.confessionKept2'),
      t('sample.confessionKept3'),
    ],
  },
];

/** As if they talked about it yesterday, so that today starts a new session */
export const sampleEntries = (now: number) =>
  said().map((words, index) => ({
    ...words,
    id: `${SAMPLE_ID}-${index + 1}`,
    client_id: `${SAMPLE_ID}-${index + 1}`,
    book_id: SAMPLE_ID,
    language: languages[currentLanguage()].spoken,
    transcript_shown: words.transcript,
    recap_available: true,
    created_at: new Date(now - DAY_MS + index * 10 * MINUTE_MS).toISOString(),
  }));

/** True for the ready-made entries, and false for what they said themselves */
export const isSampleEntry = (id: string) => id.startsWith(`${SAMPLE_ID}-`);
