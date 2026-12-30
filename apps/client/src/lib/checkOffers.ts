import type { Entry } from '@/lib/api/types';
import { persisted } from '@/lib/persisted';
import { nearDay } from '@/lib/time';

/** After this many times without a tap, never offer it again for that book */
const IGNORED_ENOUGH = 2;

type Offers = {
  /** The last entry with the line under it, and when that was. At most one a day */
  last: { entryId: string; at: string } | null;
  /** How many times they left the line alone, for each book */
  ignored: Record<string, number>;
};

export const checkOffers = persisted<Offers>('check-offers', {
  last: null,
  ignored: {},
});

type Told = Pick<Entry, 'id' | 'book_id' | 'has_idea' | 'created_at'>;

/** Only under a new entry that tells an idea, and never pushy */
export function mayOffer({ last, ignored }: Offers, entry: Told, now = new Date()) {
  if (!entry.has_idea || nearDay(entry.created_at, now) !== 'today') return false;
  if (last?.entryId === entry.id) return true;
  if (last && nearDay(last.at, now) === 'today') return false;
  return (ignored[entry.book_id] ?? 0) < IGNORED_ENOUGH;
}

/** It counts as ignored from the moment they see it, until they tap it */
export function offerSeen({ id, book_id }: Told, now = new Date()): void {
  if (checkOffers.get().last?.entryId === id) return;
  void checkOffers.set(({ ignored }) => ({
    last: { entryId: id, at: now.toISOString() },
    ignored: { ...ignored, [book_id]: (ignored[book_id] ?? 0) + 1 },
  }));
}

export const offerTaken = ({ book_id }: Told) =>
  void checkOffers.set((old) => ({ ...old, ignored: { ...old.ignored, [book_id]: 0 } }));
