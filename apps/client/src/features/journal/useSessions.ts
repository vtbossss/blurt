import { useMemo } from 'react';

import { t } from '@/lib/i18n';
import { onlySample } from '@/lib/journal';
import { useUnsent } from '@/lib/outbox';
import { usePersisted } from '@/lib/persisted';
import { useCurrentBook, useEntries } from '@/lib/queries';
import { lastTold, sessionStarts, sessionTitle } from '@/lib/sessions';

import { NEW_SESSION, sessionKey, sessionsOf } from './journalItems';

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
    /** The one that "Where you left off" plays */
    recent: lastTold(sessions),
    /** The sample has one ready recap, and a book without takeaways has nothing to tell */
    hasWholeBook:
      book !== undefined &&
      !onlySample(book.id) &&
      (entries.data ?? []).some(({ takeaways }) => takeaways.length > 0),
    title: starting ? t('journal.new') : open ? sessionTitle(sessionKey(open)) : '',
    loading: books.isPending || (book !== undefined && entries.isPending),
    failed: books.isError || entries.isError,
    retry: () => {
      books.refetch();
      if (book) entries.refetch();
    },
  };
}
