import { randomUUID } from 'expo-crypto';

import { ApiError, type ErrorCode } from '@/lib/api/client';
import { createEntry } from '@/lib/api/entries';
import { persisted, usePersisted } from '@/lib/persisted';
import { refreshJournal } from '@/lib/queries';
import { keepRecording, removeRecording } from '@/lib/recordings';

/** Something said, that the backend has not saved yet */
export type Unsent = {
  id: string;
  book_id: string;
  chapter: string;
  seconds: number;
  created_at: string;
  /** Null while it is being sent */
  problem: ErrorCode | null;
};

const outbox = persisted<Unsent[]>('blurt.outbox', []);

export const useUnsent = (bookId: string | undefined) =>
  usePersisted(outbox).filter((item) => item.book_id === bookId);

type Said = Pick<Unsent, 'book_id' | 'chapter' | 'seconds'> & { uri: string };

/** Keeps the recording on this phone first, and only then sends it */
export async function say({ uri, ...said }: Said): Promise<void> {
  const id = randomUUID();
  const created_at = new Date().toISOString();
  await keepRecording(id, uri);
  outbox.set((all) => [...all, { ...said, id, created_at, problem: null }]);
  // Not awaited: the session screen shows how it goes
  void send(id);
}

const setProblem = (id: string, problem: ErrorCode | null) =>
  outbox.set((all) => all.map((item) => (item.id === id ? { ...item, problem } : item)));

const sending = new Map<string, Promise<void>>();

/** Safe to call twice: the second call joins the first, because sending costs credits */
export function send(id: string): Promise<void> {
  const running = sending.get(id) ?? sendOnce(id).finally(() => sending.delete(id));
  sending.set(id, running);
  return running;
}

async function sendOnce(id: string): Promise<void> {
  const item = outbox.get().find((unsent) => unsent.id === id);
  if (!item) return;
  setProblem(id, null);
  try {
    await createEntry({
      clientId: id,
      bookId: item.book_id,
      chapter: item.chapter,
      createdAt: item.created_at,
    });
  } catch (error) {
    // Anything but the backend's own answer means that the recording cannot be read
    setProblem(id, error instanceof ApiError ? error.code : 'audio_unreadable');
    return;
  }
  // First show the saved entry, then drop this one, so the words never disappear
  await refreshJournal();
  await discard(id);
}

export async function discard(id: string): Promise<void> {
  outbox.set((all) => all.filter((item) => item.id !== id));
  await removeRecording(id);
}

const WORTH_RETRYING: ErrorCode[] = ['offline', 'server_error', 'sarvam_unavailable'];

export const canRetry = (problem: ErrorCode) =>
  WORTH_RETRYING.includes(problem) || problem === 'daily_limit';

/** Runs when the app opens, for anything left from last time */
export function sendWaiting() {
  for (const { id, problem } of outbox.get()) {
    if (problem === null || WORTH_RETRYING.includes(problem)) void send(id);
  }
}
