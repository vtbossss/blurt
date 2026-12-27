import { useMemo } from 'react';

import { t } from '@/lib/i18n';
import { useUnsent } from '@/lib/outbox';
import { useCurrentBook, useEntries } from '@/lib/queries';
import { dayOf, nearDay } from '@/lib/time';

import { sessionKey, sessionsOf } from './journalItems';

const sessionTitle = (startedAt: string) =>
  ({
    today: t('journal.sessionToday'),
    yesterday: t('journal.sessionYesterday'),
    earlier: t('journal.sessionOf', { day: dayOf(startedAt) }),
  })[nearDay(startedAt)];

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
  return {
    book,
    books: books.data ?? [],
    sessions,
    open,
    title: open ? sessionTitle(sessionKey(open)) : '',
    loading: books.isPending || (book !== undefined && entries.isPending),
    failed: books.isError || entries.isError,
    retry: () => {
      books.refetch();
      if (book) entries.refetch();
    },
  };
}
