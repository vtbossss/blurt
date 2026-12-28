import { onlySample } from '@/lib/journal';
import { persisted, usePersisted } from '@/lib/persisted';
import { useCurrentBook } from '@/lib/queries';

/**
 * `new` until Home has shown the first steps, and `open` until they reach the end of them.
 * Settings opens them again. It goes back to `new` with "Delete my data"
 */
export const firstSteps = persisted<'new' | 'open' | 'done'>('first-steps', 'new');

export const openFirstSteps = () => firstSteps.set(() => 'open');
export const finishFirstSteps = () => firstSteps.set(() => 'done');

/** True while Home shows the first steps. Someone who has their own book knows Blurt already */
export function useFirstSteps(): boolean {
  const state = usePersisted(firstSteps);
  const { book, books } = useCurrentBook();
  if (books.isPending || books.isError) return false;
  return !book || state === 'open' || (state === 'new' && onlySample(book.id));
}
