import { persisted } from '@/lib/persisted';

/** A new reading session starts by itself after this long without an entry */
export const SESSION_GAP_MS = 3 * 60 * 60 * 1000;

/**
 * The `client_id` of each entry that began a session because someone asked for a new one. Only this
 * device knows it: the backend sees nothing but the time between entries.
 */
export const sessionStarts = persisted<string[]>('session-starts', []);

export const startSessionAt = (clientId: string): Promise<void> =>
  sessionStarts.set((all) => [...all, clientId]);

/** When the first entry of a session is deleted, the rest must not move into the session before it */
export function passStartOn(from: string, to: string | undefined): void {
  if (!sessionStarts.get().includes(from)) return;
  void sessionStarts.set((all) => [
    ...all.filter((id) => id !== from),
    ...(to === undefined ? [] : [to]),
  ]);
}

/**
 * Groups things said into reading sessions, because the backend saves only entries.
 * Newest session first. Inside a session, oldest first, like a chat.
 */
export function groupIntoSessions<T extends { created_at: string }>(
  items: T[],
  startsNew: (item: T) => boolean = () => false,
): T[][] {
  const sessions: T[][] = [];
  const oldestFirst = [...items].sort((a, b) => gapBetween(b.created_at, a.created_at));
  for (const item of oldestFirst) {
    const session = sessions.at(-1);
    const last = session?.at(-1);
    if (
      session &&
      last &&
      !startsNew(item) &&
      gapBetween(last.created_at, item.created_at) <= SESSION_GAP_MS
    ) {
      session.push(item);
    } else {
      sessions.push([item]);
    }
  }
  return sessions.reverse();
}

const gapBetween = (earlier: string, later: string) =>
  Date.parse(later) - Date.parse(earlier);
