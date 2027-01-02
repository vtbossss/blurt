import type { components } from '@blurt/api-client';

import { answerOf, api, ApiError, doneOf } from './client';
import { asReader, endReader } from './reader';

/** `email` is shortened, such as "as…@gmail.com". Null for a guest */
export type Login = components['schemas']['LoginResponse'];
/**
 * With `joined`, this email had a journal already, and what was said here is now a part of it.
 * `moved_books` were in both journals: the one from here is gone, so use the other ID
 */
export type LoggedIn = components['schemas']['LoggedInResponse'];
type AppLanguage = components['schemas']['AppLanguage'];

/** Null if this backend has no login yet */
export async function getLogin(): Promise<Login | null> {
  try {
    return await asReader((headers) => answerOf(api.GET('/v1/me/login', { headers })));
  } catch (error) {
    if (error instanceof ApiError && error.code === 'not_found') return null;
    throw error;
  }
}

/** Sends an email with a 6-digit code. `language` is for the words in it */
export const sendCode = (email: string, language: AppLanguage): Promise<void> =>
  asReader((headers) =>
    doneOf(api.POST('/v1/me/login/code', { headers, body: { email, language } })),
  );

/**
 * The token of this device stays the same. From now on it opens the journal of this email. What was
 * said here moves there too, but only with `join`: nobody can undo that, so the app asks first
 */
export const logIn = (email: string, code: string, join: boolean): Promise<LoggedIn> =>
  asReader((headers) =>
    answerOf(api.POST('/v1/me/login', { headers, body: { email, code, join } })),
  );

/** Only the token of this device stops working. The journal stays, also on other devices */
export const endLogin = (): Promise<void> =>
  endReader((headers) => doneOf(api.DELETE('/v1/me/login', { headers })));

/** For a lost phone: every other device starts again as a guest */
export const endOtherLogins = (): Promise<void> =>
  asReader((headers) => doneOf(api.DELETE('/v1/me/login/others', { headers })));
