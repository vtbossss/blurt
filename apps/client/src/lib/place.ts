import type { Book } from '@/lib/api/types';
import { t } from '@/lib/i18n';
import { persisted, usePersisted } from '@/lib/persisted';
import { SESSION_GAP_MS } from '@/lib/sessions';
import { useNow } from '@/lib/useNow';

type Place = { chapter: string; confirmedAt: string };

/** Where the reader is in each book. New entries are saved with this chapter */
const places = persisted<Record<string, Place>>('blurt.places', {});

export function setPlace(bookId: string, chapter: string) {
  const place = { chapter: chapter.trim(), confirmedAt: new Date().toISOString() };
  places.set((all) => ({ ...all, [bookId]: place }));
}

export function chapterOf(book: Book): string {
  return places.get()[book.id]?.chapter ?? book.last_chapter ?? '';
}

/** `ask` is true once in each reading session, until they confirm the chapter or talk */
export function usePlace(book: Book): {
  chapter: string;
  ask: boolean;
  confirmedAt: string | null;
} {
  const now = useNow();
  const place = usePersisted(places)[book.id];
  const lastTime = Math.max(
    Date.parse(place?.confirmedAt ?? '') || 0,
    Date.parse(book.last_read_at ?? '') || 0,
  );
  return {
    chapter: place?.chapter ?? book.last_chapter ?? '',
    ask: now - lastTime > SESSION_GAP_MS,
    confirmedAt: place?.confirmedAt ?? null,
  };
}

const isNumber = (chapter: string) => /^\d+$/.test(chapter);

/** "4" becomes "Chapter 4", and "Prologue" stays as it is */
export const chapterLabel = (chapter: string) =>
  isNumber(chapter) ? t('place.chapter', { number: chapter }) : chapter;

/** "Still chapter 4?" */
export const stillThere = (chapter: string) =>
  isNumber(chapter)
    ? t('place.still', { number: chapter })
    : t('place.stillAt', { name: chapter });
