import type { components } from '@blurt/api-client';

import { answerOf, api, doneOf } from './client';
import { asReader } from './reader';
import type { Recap } from './types';

/**
 * Asks for the recap of a book. A new one takes 3 to 6 seconds, and a saved one comes at once.
 * The backend decides which, so ask each time someone opens the recap.
 */
export const openRecap = (bookId: string, scope: Recap['scope']): Promise<Recap> =>
  asReader((headers) =>
    answerOf(
      api.POST('/v1/books/{book_id}/recaps', {
        headers,
        params: { path: { book_id: bookId } },
        body: { scope },
      }),
    ),
  );

export type RecapFault = components['schemas']['RecapFeedbackRequest']['reason'];

/** We save only the reason. Never who said it, or what the recap said */
export const sendRecapFeedback = (recapId: string, reason: RecapFault): Promise<void> =>
  asReader((headers) =>
    doneOf(
      api.POST('/v1/recaps/{recap_id}/feedback', {
        headers,
        params: { path: { recap_id: recapId } },
        body: { reason },
      }),
    ),
  );
