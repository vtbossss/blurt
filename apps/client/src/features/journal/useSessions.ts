import { useMemo } from 'react';

import { t } from '@/lib/i18n';
import { useUnsent } from '@/lib/outbox';
import { usePersisted } from '@/lib/persisted';
import { useCurrentBook, useEntries } from '@/lib/queries';
import { sessionStarts } from '@/lib/sessions';
import { dayOf, nearDay } from '@/lib/time';

import { NEW_SESSION, sessionKey, sessionsOf } from './journalItems';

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
  const starts = usePersisted(sessionStarts);
  const sessions = useMemo(
    () => sessionsOf(entries.data ?? [], unsent, starts),
    [entries.data, unsent, starts],
  );
  /** They asked for a new session, and have not said anything in it yet */
  const starting = at === NEW_SESSION;
  const open = sessions.find((session) => sessionKey(session) === at) ?? sessions[0];
  return {
    book,
    books: books.data ?? [],
    sessions,
    open,
    starting,
    title: starting ? t('journal.new') : open ? sessionTitle(sessionKey(open)) : '',
    loading: books.isPending || (book !== undefined && entries.isPending),
    failed: books.isError || entries.isError,
    retry: () => {
      books.refetch();
      if (book) entries.refetch();
    },
  };
}
