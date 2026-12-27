import type { Entry } from '@/lib/api/types';
import { t } from '@/lib/i18n';
import type { Unsent } from '@/lib/outbox';
import { chapterLabel } from '@/lib/place';
import { groupIntoSessions } from '@/lib/sessions';

export type JournalItem = ({ kind: 'entry' } & Entry) | ({ kind: 'unsent' } & Unsent);

export type Session = JournalItem[];

export function sessionsOf(entries: Entry[], unsent: Unsent[]): Session[] {
  // For a moment, a recording is both saved and not yet dropped. Show it once
  const saved = new Set(entries.map((entry) => entry.client_id));
  return groupIntoSessions<JournalItem>([
    ...entries.map((entry) => ({ kind: 'entry' as const, ...entry })),
    ...unsent
      .filter(({ id }) => !saved.has(id))
      .map((item) => ({ kind: 'unsent' as const, ...item })),
  ]);
}

/** Names a session in an address */
export const sessionKey = (session: Session) => session[0]?.created_at ?? '';

/** "Chapter 7", "Chapters 5 to 6", or nothing if they never said */
export function chaptersOf(session: Session): string {
  const chapters = [...new Set(session.map(({ chapter }) => chapter).filter(Boolean))];
  const [first] = chapters;
  if (first === undefined) return '';
  if (chapters.length === 1) return chapterLabel(first);
  if (chapters.every((chapter) => /^\d+$/.test(chapter))) {
    const numbers = chapters.map(Number);
    return t('place.chapters', {
      first: Math.min(...numbers),
      last: Math.max(...numbers),
    });
  }
  return chapters.map(chapterLabel).join(', ');
}

export const countOf = (session: Session) => t('entry.count', { count: session.length });
