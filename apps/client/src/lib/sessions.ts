/** A new reading session starts by itself after this long without an entry */
export const SESSION_GAP_MS = 3 * 60 * 60 * 1000;

/**
 * Groups things said into reading sessions, because the backend saves only entries.
 * Newest session first. Inside a session, oldest first, like a chat.
 */
export function groupIntoSessions<T extends { created_at: string }>(items: T[]): T[][] {
  const sessions: T[][] = [];
  const oldestFirst = [...items].sort((a, b) => a.created_at.localeCompare(b.created_at));
  for (const item of oldestFirst) {
    const session = sessions.at(-1);
    const last = session?.at(-1);
    if (
      session &&
      last &&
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
