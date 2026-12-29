import type { Entry } from '@/lib/api/types';
import { t } from '@/lib/i18n';
import type { Unsent } from '@/lib/outbox';
import { groupIntoSessions } from '@/lib/sessions';

export type JournalItem = ({ kind: 'entry' } & Entry) | ({ kind: 'unsent' } & Unsent);

export type Session = JournalItem[];

export function sessionsOf(
  entries: Entry[],
  unsent: Unsent[],
  starts: string[] = [],
): Session[] {
  // For a moment, a recording is both saved and not yet dropped. Show it once
  const saved = new Set(entries.map((entry) => entry.client_id));
  return groupIntoSessions<JournalItem>(
    [
      ...entries.map((entry) => ({ kind: 'entry' as const, ...entry })),
      ...unsent
        .filter(({ id }) => !saved.has(id))
        .map((item) => ({ kind: 'unsent' as const, ...item })),
    ],
    (item) => starts.includes(item.kind === 'entry' ? item.client_id : item.id),
  );
}

/** In an address, in place of a session that exists */
export const NEW_SESSION = 'new';

/** Names a session in an address */
export const sessionKey = (session: Session) => session[0]?.created_at ?? '';

export const countOf = (session: Session) => t('entry.count', { count: session.length });
