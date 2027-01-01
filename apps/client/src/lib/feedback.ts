import { known, sample } from '@/lib/journal';
import { persisted } from '@/lib/persisted';

/** Enough to have an opinion */
const ENTRIES_FIRST = 3;

/**
 * We ask once what they think of Blurt. `early` until they said enough, `due` until they see the
 * question, and `done` from then on, also if they close it. It goes back to `early` with "Delete
 * my data".
 */
export const feedbackAsk = persisted<'early' | 'due' | 'done'>('feedback-ask', 'early');

export const feedbackDone = () => feedbackAsk.set(() => 'done');

/** Call after each new entry */
export function askForFeedbackSoon(): void {
  if (feedbackAsk.get() === 'early' && entriesSaid() >= ENTRIES_FIRST) {
    void feedbackAsk.set(() => 'due');
  }
}

/** In all their books. What they said about the sample book does not count */
export function entriesSaid(): number {
  const { books, entries } = known.get();
  const practice = sample.get();
  const practiceId = practice?.adopted ? null : practice?.savedAs;
  return (books ?? [])
    .filter(({ id }) => id !== practiceId)
    .reduce(
      // The device may not have opened every book yet, and the count can be a moment old
      (sum, { id, entry_count }) => sum + Math.max(entry_count, entries[id]?.length ?? 0),
      0,
    );
}
