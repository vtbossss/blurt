import type { components } from '@blurt/api-client';

import { answerOf, api, doneOf } from './client';
import { asReader } from './reader';

/** One short public thought about a book. It never says who wrote it, only `mine` */
export type Blurt = components['schemas']['BlurtResponse'];
export type NewBlurt = components['schemas']['NewBlurt'];
export type BlurtWindow = components['schemas']['WindowResponse'];
export type ReportReason = 'rude' | 'spoiler' | 'private' | 'other';

export const LONGEST_BLURT = 200;

/** The newest ones. With `after`, only what changed since that answer */
export const readBlurts = (after?: string, signal?: AbortSignal): Promise<BlurtWindow> =>
  asReader((headers) =>
    answerOf(api.GET('/v1/blurts', { headers, params: { query: { after } }, signal })),
  );

/** Safe to send twice with the same `client_id` */
export const postBlurt = (blurt: NewBlurt): Promise<Blurt> =>
  asReader((headers) => answerOf(api.POST('/v1/blurts', { headers, body: blurt })));

const at = (id: string) => ({ path: { blurt_id: id } });

export const deleteBlurt = (id: string): Promise<void> =>
  asReader((headers) =>
    doneOf(api.DELETE('/v1/blurts/{blurt_id}', { headers, params: at(id) })),
  );

export const reportBlurt = (id: string, reason: ReportReason): Promise<void> =>
  asReader((headers) =>
    doneOf(
      api.POST('/v1/blurts/{blurt_id}/reports', {
        headers,
        params: at(id),
        body: { reason },
      }),
    ),
  );

/** Gives back what to take off the screen. That person never knows */
export const hidePerson = async (id: string): Promise<string[]> => {
  const { gone } = await asReader((headers) =>
    answerOf(api.POST('/v1/blurts/{blurt_id}/hide-person', { headers, params: at(id) })),
  );
  return gone;
};
