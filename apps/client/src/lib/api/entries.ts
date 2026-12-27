import { attachRecording } from '@/lib/recordings';

import { answerOf, api, doneOf } from './client';
import { asReader } from './reader';
import type { Entry } from './types';

export type NewEntry = {
  bookId: string;
  chapter: string;
  /** Names the kept recording too. Sending the same one twice saves one entry, and is free */
  clientId: string;
};

/** Turns a kept recording into a journal entry. Takes several seconds */
export const createEntry = ({ bookId, chapter, clientId }: NewEntry): Promise<Entry> =>
  asReader(async (headers) => {
    const form = new FormData();
    form.append('client_id', clientId);
    form.append('chapter', chapter);
    await attachRecording(form, 'audio', clientId);
    return answerOf(
      api.POST('/v1/books/{book_id}/entries', {
        headers,
        params: { path: { book_id: bookId } },
        body: { client_id: clientId, chapter, audio: '' },
        // The generated type says text, but a form needs the file itself
        bodySerializer: () => form,
      }),
    );
  });

/** Newest first */
export const listEntries = (bookId: string): Promise<Entry[]> =>
  asReader((headers) =>
    answerOf(
      api.GET('/v1/books/{book_id}/entries', {
        headers,
        params: { path: { book_id: bookId } },
      }),
    ),
  );

export type EntryChange = Partial<Pick<Entry, 'takeaways' | 'chapter'>>;

/** Leave one out to keep it */
export const updateEntry = (id: string, change: EntryChange): Promise<Entry> =>
  asReader((headers) =>
    answerOf(
      api.PATCH('/v1/entries/{entry_id}', {
        headers,
        params: { path: { entry_id: id } },
        body: change,
      }),
    ),
  );

export const deleteEntry = (id: string): Promise<void> =>
  asReader((headers) =>
    doneOf(
      api.DELETE('/v1/entries/{entry_id}', {
        headers,
        params: { path: { entry_id: id } },
      }),
    ),
  );
