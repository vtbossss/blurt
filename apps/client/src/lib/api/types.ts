import type { components } from '@blurt/api-client';

export type Book = components['schemas']['BookResponse'];

export type Entry = components['schemas']['EntryResponse'];
export type Mood = Entry['mood'];

/** A book to add. One added by hand has no cover and no catalogue ID */
export type BookMatch = Pick<Book, 'title' | 'author' | 'cover_url' | 'catalogue_id'>;

/** Agreed in docs/api-contract.md. Use the generated one once it exists */
export type Recap = {
  id: string;
  book_id: string;
  scope: 'recent' | 'whole_book';
  language: string | null;
  text_shown: string;
  /** Null until the backend can speak */
  audio_url: string | null;
  seconds: number;
};
