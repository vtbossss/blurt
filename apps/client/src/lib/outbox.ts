import { randomUUID } from 'expo-crypto';
import { AppState, Platform } from 'react-native';

import { askForFeedbackSoon } from '@/lib/feedback';
import { known, saveEntry } from '@/lib/journal';
import { persisted, usePersisted } from '@/lib/persisted';
import { refreshJournal } from '@/lib/queries';
import { keepOnly, keepRecording, removeRecording } from '@/lib/recordings';
import { startSessionAt } from '@/lib/sessions';

import { createOutbox, type Said, type Unsent } from './createOutbox';

export { canRetry, type Unsent } from './createOutbox';

const list = persisted<Unsent[]>('outbox', []);

export const useUnsent = (bookId: string | undefined) =>
  usePersisted(list).filter((item) => item.book_id === bookId);

const {
  say: sayIt,
  send,
  discard,
  open: openOutbox,
  empty: emptyOutbox,
} = createOutbox({
  list,
  recordings: { keep: keepRecording, remove: removeRecording, keepOnly },
  save: async ({ id, book_id, text }) => {
    await saveEntry({ clientId: id, bookId: book_id, text });
    askForFeedbackSoon();
  },
  // The entry is on the screen already, so there is nothing to wait for
  refresh: async () => void refreshJournal(),
});
export { discard, emptyOutbox, openOutbox, send };

/** When this finishes, their words are safe. With `newSession` they begin a session of their own */
export async function say(said: Said, { newSession = false } = {}): Promise<void> {
  if (!newSession) return sayIt(said);
  const id = randomUUID();
  await startSessionAt(id);
  await sayIt({ ...said, id });
}

/** When the internet is back, sends what waited for it. Nobody has to tap "Try again" */
export function sendWhenOnline(): void {
  const sendAll = () => {
    for (const { id, problem } of list.get()) if (problem === 'offline') void send(id);
  };
  // A phone does not tell us, but people come back to the app after they fix their connection
  if (Platform.OS === 'web') window.addEventListener('online', sendAll);
  else AppState.addEventListener('change', (now) => now === 'active' && sendAll());
}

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
