import type { components } from '@blurt/api-client';

import { answerOf, api } from './client';
import { asReader } from './reader';

export type Check = components['schemas']['CheckResponse'];

/** What the book says about one entry, or about everything they said. Nothing of it is saved */
export const checkWithBook = (bookId: string, entryId?: string): Promise<Check> =>
  asReader((headers) =>
    answerOf(
      api.POST('/v1/books/{book_id}/checks', {
        headers,
        params: { path: { book_id: bookId } },
        body: entryId ? { entry_id: entryId } : {},
      }),
    ),
  );
