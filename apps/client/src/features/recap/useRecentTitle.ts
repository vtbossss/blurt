import type { Book } from '@/lib/api/types';
import { usePersisted } from '@/lib/persisted';
import { useEntries } from '@/lib/queries';
import { groupIntoSessions, lastTold, sessionStarts, sessionTitle } from '@/lib/sessions';

/** Which session the recap of the last time is about, such as "Today's session" */
export function useRecentTitle(book: Book): string | undefined {
  const entries = useEntries(book.id).data ?? [];
  const starts = usePersisted(sessionStarts);
  const sessions = groupIntoSessions(entries, ({ client_id }) =>
    starts.includes(client_id),
  );
  const first = lastTold(sessions)?.[0];
  return first && sessionTitle(first.created_at);
}
