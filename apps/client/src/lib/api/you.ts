import type { components } from '@blurt/api-client';

import { answerOf, api, doneOf } from './client';
import { asReader } from './reader';

export type SavedPin = components['schemas']['PinResponse'];
export type NewPin = components['schemas']['NewPin'];
export type Profile = components['schemas']['ProfileResponse'];

export const listPins = (): Promise<SavedPin[]> =>
  asReader((headers) => answerOf(api.GET('/v1/pins', { headers })));

/** Safe to send twice with the same `client_id` */
export const savePin = (pin: NewPin): Promise<SavedPin> =>
  asReader((headers) => answerOf(api.POST('/v1/pins', { headers, body: pin })));

const at = (id: string) => ({ path: { pin_id: id } });

export const updatePin = (id: string, text: string): Promise<SavedPin> =>
  asReader((headers) =>
    answerOf(api.PATCH('/v1/pins/{pin_id}', { headers, params: at(id), body: { text } })),
  );

export const deletePin = (id: string): Promise<void> =>
  asReader((headers) =>
    doneOf(api.DELETE('/v1/pins/{pin_id}', { headers, params: at(id) })),
  );

export const getProfile = (): Promise<Profile> =>
  asReader((headers) => answerOf(api.GET('/v1/me/profile', { headers })));

export const saveProfile = (profile: Profile): Promise<Profile> =>
  asReader((headers) =>
    answerOf(api.PATCH('/v1/me/profile', { headers, body: profile })),
  );
