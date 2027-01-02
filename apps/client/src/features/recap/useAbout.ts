import type { RecapAsk } from '@/lib/api/recaps';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { useEntries } from '@/lib/queries';
import { groupIntoSessions, lastTold, sessionStarts, sessionTitle } from '@/lib/sessions';

/** What a recap tells, such as "Today's session". It follows what we asked for, not the answer */
export function useAbout(book: Book, ask: RecapAsk): string | undefined {
  const { t } = useTranslation();
  const entries = useEntries(book.id).data ?? [];
  const starts = usePersisted(sessionStarts);
  if (ask.scope === 'whole_book') return t('recap.whole');
  const sessions = groupIntoSessions(entries, ({ client_id }) =>
    starts.includes(client_id),
  );
  const session =
    ask.scope === 'session'
      ? sessions.find((one) => one.some(({ id }) => id === ask.entry_id))
      : lastTold(sessions);
  const first = session?.[0];
  return first && sessionTitle(first.created_at);
}
