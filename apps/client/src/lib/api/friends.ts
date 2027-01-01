import type { components } from '@blurt/api-client';

import type { Friend } from '@/lib/circles';

import { answerOf, api, doneOf } from './client';
import { asReader } from './reader';

/** Newest first. Of each one, a name and the books that they read, and nothing else */
export const listFriends = (): Promise<Friend[]> =>
  asReader((headers) => answerOf(api.GET('/v1/friends', { headers })));

export const removeFriend = (id: string): Promise<void> =>
  asReader((headers) =>
    doneOf(
      api.DELETE('/v1/friends/{friend_id}', {
        headers,
        params: { path: { friend_id: id } },
      }),
    ),
  );

/** Friends see this name. Call it only after someone has said yes to that */
export const saveName = async (name: string): Promise<void> => {
  // The backend keeps what is left out, but the generated type asks for everything
  const body = { name } as components['schemas']['ProfileChange'];
  await asReader((headers) => answerOf(api.PATCH('/v1/me/profile', { headers, body })));
};

/** The code of a new invite. The backend shows it only this once */
export const makeInvite = async (circleId?: string): Promise<string> => {
  const { code } = await asReader((headers) =>
    answerOf(api.POST('/v1/invites', { headers, body: { circle_id: circleId } })),
  );
  return code;
};

export type Invite = components['schemas']['InviteResponse'];

/** Who it is from, and the circle if it is for one. This changes nothing yet */
export const openInvite = (code: string): Promise<Invite> =>
  asReader((headers) =>
    answerOf(api.POST('/v1/invites/open', { headers, body: { code } })),
  );

/** Gives the circle that they are in now, if the invite was for one */
export const acceptInvite = async (code: string): Promise<string | null> => {
  const { circle_id } = await asReader((headers) =>
    answerOf(api.POST('/v1/invites/accept', { headers, body: { code } })),
  );
  return circle_id;
};
