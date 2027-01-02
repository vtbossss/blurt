import { answerOf, api } from './client';
import { asReader } from './reader';
import type { Recap } from './types';

/** One session is named by any entry in it. The backend finds the rest */
export type RecapAsk =
  { scope: 'recent' | 'whole_book' } | { scope: 'session'; entry_id: string };

/**
 * Asks for the recap of a book. A new one takes 3 to 6 seconds, and a saved one comes at once.
 * The backend decides which, so ask each time someone opens the recap.
 */
export const openRecap = (bookId: string, ask: RecapAsk): Promise<Recap> =>
  asReader((headers) =>
    answerOf(
      api.POST('/v1/books/{book_id}/recaps', {
        headers,
        params: { path: { book_id: bookId } },
        body: ask,
      }),
    ),
  );
