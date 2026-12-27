import { known, saveRecording } from '@/lib/journal';
import { persisted, usePersisted } from '@/lib/persisted';
import { refreshJournal } from '@/lib/queries';
import { keepOnly, keepRecording, removeRecording } from '@/lib/recordings';

import { createOutbox, type Unsent } from './createOutbox';

export { canRetry, type Unsent } from './createOutbox';

const list = persisted<Unsent[]>('outbox', []);

export const useUnsent = (bookId: string | undefined) =>
  usePersisted(list).filter((item) => item.book_id === bookId);

export const {
  say,
  send,
  discard,
  open: openOutbox,
  empty: emptyOutbox,
} = createOutbox({
  list,
  recordings: { keep: keepRecording, remove: removeRecording, keepOnly },
  save: ({ id, book_id, chapter }) =>
    saveRecording({ clientId: id, bookId: book_id, chapter }),
  // The entry is on the screen already, so there is nothing to wait for
  refresh: async () => void refreshJournal(),
});

/**
 * The backend can save a recording while its answer gets lost. Once the entry shows up in the
 * journal, the recording is not needed. If it stayed, deleting the entry would bring it back.
 */
known.subscribe(() => {
  const stuck = list.get().filter(({ problem }) => problem !== null);
  if (stuck.length === 0) return;
  const saved = new Set(
    Object.values(known.get().entries).flatMap((entries) =>
      entries.map((entry) => entry.client_id),
    ),
  );
  for (const { id } of stuck) if (saved.has(id)) void discard(id);
});
