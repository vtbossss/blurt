import { attachRecording } from '@/lib/recordings';
import { sessionStarts } from '@/lib/sessions';

import { answerOf, api, doneOf } from './client';
import { asReader } from './reader';
import type { Entry } from './types';

/** The API has a chapter for each entry, but Blurt does not ask for it */
const NO_CHAPTER = '';

export type NewEntry = {
  bookId: string;
  /** Names the kept recording too. Sending the same one twice saves one entry, and is free */
  clientId: string;
  /** What they typed. Without it, the kept recording is sent */
  text?: string;
};

/** The backend refuses anything longer. See docs/api-contract.md */
export const MAX_TYPED = 3000;

/** Turns a kept recording or typed words into a journal entry. Takes several seconds */
export const createEntry = ({ bookId, clientId, text }: NewEntry): Promise<Entry> =>
  asReader(async (headers) => {
    const form = new FormData();
    form.append('client_id', clientId);
    form.append('chapter', NO_CHAPTER);
    // Then the recap of the last time starts here too. Kept on the disk, so a later try says it as well
    if (sessionStarts.get().includes(clientId)) form.append('new_session', 'true');
    if (text === undefined) await attachRecording(form, 'audio', clientId);
    else form.append('text', text);
    return answerOf(
      api.POST('/v1/books/{book_id}/entries', {
        headers,
        params: { path: { book_id: bookId } },
        body: { client_id: clientId, chapter: NO_CHAPTER },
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

export type EntryChange = Partial<Pick<Entry, 'takeaways' | 'page' | 'percent'>>;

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
