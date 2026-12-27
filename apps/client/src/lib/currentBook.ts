import { persisted } from '@/lib/persisted';

/** The book the app opens on */
export const currentBookId = persisted<string | null>('current-book', null);
