import { answerOf, api } from './client';
import { asReader } from './reader';
import type { Book, BookMatch } from './types';

/** The backend finds nothing for less than this */
export const MIN_SEARCH_LETTERS = 3;

/** Can take 5 seconds. Empty also when the catalogue is slow or down */
export const searchBooks = (query: string, signal?: AbortSignal): Promise<BookMatch[]> =>
  asReader((headers) =>
    answerOf(
      api.GET('/v1/books/search', { headers, params: { query: { q: query } }, signal }),
    ),
  );

/** Last read first */
export const listBooks = (): Promise<Book[]> =>
  asReader((headers) => answerOf(api.GET('/v1/books', { headers })));

/** Safe to send twice. The same book gives back the one they already have */
export const addBook = (book: BookMatch): Promise<Book> =>
  asReader((headers) => answerOf(api.POST('/v1/books', { headers, body: book })));
