import type { components } from '@blurt/api-client';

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

/** Books for someone who does not know where to start. It changes, so never keep it */
export const popularBooks = (): Promise<BookMatch[]> =>
  asReader((headers) => answerOf(api.GET('/v1/books/popular', { headers })));

/** Last read first */
export const listBooks = (): Promise<Book[]> =>
  asReader((headers) => answerOf(api.GET('/v1/books', { headers })));

/** Safe to send twice. The same book gives back the one they already have */
export const addBook = (book: BookMatch): Promise<Book> =>
  asReader((headers) => answerOf(api.POST('/v1/books', { headers, body: book })));

/** How many pages their own copy has. It counts only for this reader */
export const setPages = (id: string, pages: number) => changeBook(id, { pages });

/** Works at once. Circles about the book stay */
export const hideBook = (id: string, hidden: boolean) =>
  changeBook(id, { hidden_from_friends: hidden });

type BookChange = components['schemas']['BookChange'];

const changeBook = (id: string, change: Partial<BookChange>): Promise<Book> =>
  asReader((headers) =>
    answerOf(
      api.PATCH('/v1/books/{book_id}', {
        headers,
        params: { path: { book_id: id } },
        // The generated type asks for every field, but one that is left out stays as it is
        body: change as BookChange,
      }),
    ),
  );
