import type { components } from '@blurt/api-client';

export type Book = components['schemas']['BookResponse'];

export type Entry = components['schemas']['EntryResponse'];
export type Mood = Entry['mood'];

/** A book to add. One added by hand has no cover and no catalogue ID */
export type BookMatch = Pick<Book, 'title' | 'author' | 'cover_url' | 'catalogue_id'>;

export type Recap = components['schemas']['RecapResponse'];
