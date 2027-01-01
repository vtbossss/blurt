import { answerOf, ApiError, apiUrl, doneOf } from './client';
import { asReader, endReader } from './reader';

/** `email` is shortened, such as "as…@gmail.com". Null for a guest */
export type Login = { email: string | null };

export type LoggedIn = {
  email: string;
  /** This email had a journal already, and what was said here is now a part of it */
  joined: boolean;
  /** Books that were in both journals. The one from here is gone, so use the other ID */
  moved_books: { from: string; to: string }[];
  /** Nothing happened yet: the same call with `join` adds this many books from here to the journal */
  needs_yes: { books: number } | null;
};

type Path = '/v1/me/login' | '/v1/me/login/code' | '/v1/me/login/others';

/**
 * The backend does not have these yet, so the generated client does not know them. Once it does,
 * use `api` here, as the other files do. The shapes are in docs/api-contract.md, under "Login".
 */
async function request<T>(method: string, path: Path, headers: object, body?: object) {
  const response = await fetch(
    new Request(apiUrl + path, {
      method,
      headers: { ...headers, 'Content-Type': 'application/json' },
      body: body && JSON.stringify(body),
    }),
  );
  const answer: unknown = response.status === 204 ? undefined : await response.json();
  return response.ok ? { data: answer as T, response } : { error: answer, response };
}

/** Null if this backend has no login yet */
export async function getLogin(): Promise<Login | null> {
  try {
    return await asReader((headers) =>
      answerOf(request<Login>('GET', '/v1/me/login', headers)),
    );
  } catch (error) {
    if (error instanceof ApiError && error.code === 'not_found') return null;
    throw error;
  }
}

/** Sends an email with a 6-digit code. `language` is for the words in it */
export const sendCode = (email: string, language: string): Promise<void> =>
  asReader((headers) =>
    doneOf(request('POST', '/v1/me/login/code', headers, { email, language })),
  );

/**
 * The token of this device stays the same. From now on it opens the journal of this email. What was
 * said here moves there too, but only with `join`: nobody can undo that, so the app asks first
 */
export const logIn = (email: string, code: string, join: boolean): Promise<LoggedIn> =>
  asReader((headers) =>
    answerOf(request<LoggedIn>('POST', '/v1/me/login', headers, { email, code, join })),
  );

/** Only the token of this device stops working. The journal stays, also on other devices */
export const endLogin = (): Promise<void> =>
  endReader((headers) => doneOf(request('DELETE', '/v1/me/login', headers)));

/** For a lost phone: every other device starts again as a guest */
export const endOtherLogins = (): Promise<void> =>
  asReader((headers) => doneOf(request('DELETE', '/v1/me/login/others', headers)));
