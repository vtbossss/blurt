import { t } from '@/lib/i18n';
import { persisted } from '@/lib/persisted';
import { dayOf, nearDay } from '@/lib/time';

/** A new reading session starts by itself after this long without an entry */
export const SESSION_GAP_MS = 3 * 60 * 60 * 1000;

/**
 * The `client_id` of each entry that began a session because someone asked for a new one. The backend
 * hears it with the entry, for its recaps, but does not send it back.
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

/** Names a session by its day */
export const sessionTitle = (startedAt: string) =>
  ({
    today: t('journal.sessionToday'),
    yesterday: t('journal.sessionYesterday'),
    earlier: t('journal.sessionOf', { day: dayOf(startedAt) }),
  })[nearDay(startedAt)];

/**
 * The session that the recap of the last time is about, out of these, newest first. The backend
 * goes back one session if they only talked about other things
 */
export const lastTold = <T extends object>(sessions: T[][]): T[] | undefined =>
  sessions.find((session) =>
    session.some(
      (item) => 'takeaways' in item && (item.takeaways as string[]).length > 0,
    ),
  ) ?? sessions[0];

const gapBetween = (earlier: string, later: string) =>
  Date.parse(later) - Date.parse(earlier);
