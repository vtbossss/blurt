import type { Circle, Friend, Member, SharedBook, Thought } from '@/lib/circles';
import { t } from '@/lib/i18n';

import { sampleOf } from './sample';
import { newestSample } from './sampleRecaps';

/**
 * Friends to try the Circle with. They are not people, and the screens say so. All their words
 * are ours, in `src/locales`. Nothing here is copied from a book.
 */
const EXAMPLE = 'example';
const HOUR_MS = 60 * 60 * 1000;
const DAY_MS = 24 * HOUR_MS;

const drawn = { cover_url: null, catalogue_id: null };

function sampleBook(): SharedBook {
  const { title, author } = sampleOf(newestSample, 0);
  return { title, author, ...drawn };
}

/** In the language of the app, and always in this order */
export const exampleBooks = (): [
  sample: SharedBook,
  godan: SharedBook,
  malgudi: SharedBook,
] => [
  sampleBook(),
  { title: t('example.godan'), author: t('example.premchand'), ...drawn },
  { title: t('example.malgudi'), author: t('example.narayan'), ...drawn },
];

const before = (since: string, ms: number) =>
  new Date(Date.parse(since) - ms).toISOString();

/** Without a book of their own, the first friend reads the sample book too */
export function exampleFriends(since: string, own: SharedBook | null): Friend[] {
  const [sample, godan, malgudi] = exampleBooks();
  const reads = (book: SharedBook, days: number) => ({
    book,
    last_read_at: before(since, days * DAY_MS + HOUR_MS),
  });
  return [
    {
      id: `${EXAMPLE}-asha`,
      name: t('example.asha'),
      reading: [reads(own ?? sample, 0), reads(malgudi, 3)],
    },
    {
      id: `${EXAMPLE}-kabir`,
      name: t('example.kabir'),
      reading: own ? [reads(sample, 0)] : [reads(sample, 0), reads(godan, 4)],
    },
    {
      id: `${EXAMPLE}-meera`,
      name: t('example.meera'),
      reading: [reads(godan, 1), reads(sample, 2), reads(malgudi, 5)],
    },
  ];
}

export function exampleCircles(since: string, own: SharedBook | null): Circle[] {
  const [sample] = exampleBooks();
  const names: Record<string, string> = {
    asha: t('example.asha'),
    kabir: t('example.kabir'),
    meera: t('example.meera'),
  };
  const friend = (who: string): Member => ({
    id: `${EXAMPLE}-${who}`,
    name: names[who] ?? '',
  });
  const said = (
    id: string,
    who: string,
    text: string,
    days: number,
    hidden = false,
  ): Thought => ({
    id: `${EXAMPLE}-${id}`,
    author_id: friend(who).id,
    author_name: friend(who).name,
    text,
    hidden,
    entry_id: null,
    created_at: before(since, days * DAY_MS + HOUR_MS),
  });
  const seen_at = before(since, 1.5 * DAY_MS);
  return [
    {
      id: `${EXAMPLE}-pair`,
      name: null,
      book: own ?? sample,
      started_by_me: true,
      members: [friend('asha')],
      seen_at,
      // These fit any book, because it is the reader's own
      thoughts: [
        said('ending', 'asha', t('example.guess'), 0, true),
        said('twice', 'asha', t('example.twice'), 2),
        said('slow', 'asha', t('example.slow'), 5),
      ],
    },
    {
      id: `${EXAMPLE}-group`,
      name: t('example.group'),
      book: sample,
      started_by_me: true,
      members: [friend('kabir'), friend('meera')],
      seen_at,
      thoughts:
        newestSample === 'sherlock'
          ? [
              said('knees', 'kabir', t('sherlock.friendKnees'), 0),
              said('money', 'meera', t('sherlock.friendMoney'), 1),
              said('hair', 'kabir', t('sherlock.friendHair'), 4),
            ]
          : [
              said('letter', 'kabir', t('example.letter'), 0),
              said('father', 'meera', t('example.father'), 1),
              said('kettle', 'kabir', t('example.kettle'), 4),
            ],
    },
  ];
}
