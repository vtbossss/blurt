import type { components } from '@blurt/api-client';

import { ApiError, api, doneOf } from './client';
import { asReader } from './reader';

type Feedback = components['schemas']['FeedbackRequest'];
export type Feeling = NonNullable<Feedback['feeling']>;

/** What they think of Blurt. Send it once: the backend saves every call as a new answer */
export async function sendFeedback(feedback: Feedback): Promise<void> {
  try {
    await asReader((headers) =>
      doneOf(api.POST('/v1/feedback', { headers, body: feedback })),
    );
  } catch (error) {
    // They told us enough times today, so there is nothing for them to do about it
    if (!(error instanceof ApiError) || error.code !== 'daily_limit') throw error;
  }
}
