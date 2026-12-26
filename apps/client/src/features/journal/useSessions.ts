import { useMemo } from 'react';

import { useUnsent } from '@/lib/outbox';
import { useCurrentBook, useEntries } from '@/lib/queries';
import { dayOf } from '@/lib/time';

import { sessionKey, sessionsOf } from './journalItems';

/** The sessions of the current book. `at` picks the open one, or else it is the newest */
export function useSessions(at?: string) {
  const { book, books } = useCurrentBook();
  const entries = useEntries(book?.id);
  const unsent = useUnsent(book?.id);
  const sessions = useMemo(
    () => sessionsOf(entries.data ?? [], unsent),
    [entries.data, unsent],
  );
  const open = sessions.find((session) => sessionKey(session) === at) ?? sessions[0];
  const day = open ? dayOf(sessionKey(open)) : '';
  return {
    book,
    books: books.data ?? [],
    sessions,
    open,
    title: /^\d/.test(day) ? `Session of ${day}` : `${day}’s session`,
    loading: books.isPending || (book !== undefined && entries.isPending),
    failed: books.isError || entries.isError,
    retry: () => {
      void books.refetch();
      void entries.refetch();
    },
  };
}
