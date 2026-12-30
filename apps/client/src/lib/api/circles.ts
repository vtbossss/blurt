import type { Circle, Picked, SharedBook } from '@/lib/circles';

import { answerOf, api, doneOf } from './client';
import { asReader } from './reader';

/** The one with the newest thought first */
export const listCircles = (): Promise<Circle[]> =>
  asReader((headers) => answerOf(api.GET('/v1/circles', { headers })));

/** The same people with the same book get the circle that they already have */
export const openCircle = (
  { title, author, cover_url, catalogue_id }: SharedBook,
  memberIds: string[],
  name: string | null,
): Promise<Circle> =>
  asReader((headers) =>
    answerOf(
      api.POST('/v1/circles', {
        headers,
        body: {
          book: { title, author, cover_url, catalogue_id },
          member_ids: memberIds,
          name,
        },
      }),
    ),
  );

const at = (circleId: string) => ({ path: { circle_id: circleId } });

export const saveCircleName = (circleId: string, name: string): Promise<Circle> =>
  asReader((headers) =>
    answerOf(
      api.PATCH('/v1/circles/{circle_id}', {
        headers,
        params: at(circleId),
        body: { name },
      }),
    ),
  );

/** `me` is to leave */
export const takeOut = (circleId: string, memberId: string): Promise<void> =>
  asReader((headers) =>
    doneOf(
      api.DELETE('/v1/circles/{circle_id}/members/{member_id}', {
        headers,
        params: { path: { circle_id: circleId, member_id: memberId } },
      }),
    ),
  );

export const markSeen = (circleId: string): Promise<void> =>
  asReader((headers) =>
    doneOf(api.POST('/v1/circles/{circle_id}/seen', { headers, params: at(circleId) })),
  );

/** Without `hidden`, Blurt looks for spoilers, and hides the ones that it finds */
export const sendThoughts = (
  circleId: string,
  picked: Picked[],
  hidden: true | undefined,
): Promise<Circle> =>
  asReader((headers) =>
    answerOf(
      api.POST('/v1/circles/{circle_id}/thoughts', {
        headers,
        params: at(circleId),
        body: {
          thoughts: picked.map(({ text, entryId }) => ({ text, entry_id: entryId })),
          hidden,
        },
      }),
    ),
  );

const thoughtAt = (circleId: string, thoughtId: string) => ({
  path: { circle_id: circleId, thought_id: thoughtId },
});

export const coverThought = (
  circleId: string,
  thoughtId: string,
  hidden: boolean,
): Promise<Circle> =>
  asReader((headers) =>
    answerOf(
      api.PATCH('/v1/circles/{circle_id}/thoughts/{thought_id}', {
        headers,
        params: thoughtAt(circleId, thoughtId),
        body: { hidden },
      }),
    ),
  );

export const deleteThought = (circleId: string, thoughtId: string): Promise<void> =>
  asReader((headers) =>
    doneOf(
      api.DELETE('/v1/circles/{circle_id}/thoughts/{thought_id}', {
        headers,
        params: thoughtAt(circleId, thoughtId),
      }),
    ),
  );
