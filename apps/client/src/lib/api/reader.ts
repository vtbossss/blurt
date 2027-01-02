import { storage } from '@/lib/storage';

import { answerOf, api, ApiError, doneOf } from './client';

const TOKEN_KEY = 'blurt.reader-token';
/** The first version of the app made up its own tokens. The backend does not know them */
const MADE_UP = 'fake-';

let pending: Promise<string> | null = null;

/**
 * The private token of this phone or browser. Made on first open, then kept, so there is
 * no sign in. Many callers at once share one request, so only one reader is made.
 */
export function getReaderToken(): Promise<string> {
  pending ??= loadOrCreate().catch((error: unknown) => {
    pending = null;
    throw error;
  });
  return pending;
}

async function savedToken(): Promise<string | null> {
  const saved = await storage.get(TOKEN_KEY);
  return saved && !saved.startsWith(MADE_UP) ? saved : null;
}

/** False on first open, so then there is nothing on the backend either */
export const hasReader = async () => (await savedToken()) !== null;

const loadOrCreate = async () => (await savedToken()) ?? createReader();

async function createReader(): Promise<string> {
  const { token } = await answerOf(api.POST('/v1/readers'));
  await storage.set(TOKEN_KEY, token);
  return token;
}

/**
 * Deletes this reader and everything of theirs from the backend, for good. Not with `asReader`:
 * `unauthorized` means that it is done already, and that must not make somebody new.
 */
export const deleteReader = (): Promise<void> =>
  endReader((headers) => doneOf(api.DELETE('/v1/me', { headers })));

/** Runs a call after which the token no longer works. If it stopped already, that is fine too */
export async function endReader(
  call: (headers: { Authorization: string }) => Promise<void>,
): Promise<void> {
  const token = await savedToken();
  if (token === null) return;
  try {
    await call({ Authorization: `Bearer ${token}` });
  } catch (error) {
    if (!(error instanceof ApiError) || error.code !== 'unauthorized') throw error;
  }
}

/** The next call starts as somebody new */
export async function forgetReader(): Promise<void> {
  await storage.remove(TOKEN_KEY);
  pending = null;
}

/** Runs a call as this reader. If the backend no longer knows them, starts again as new */
export async function asReader<T>(
  call: (headers: { Authorization: string }) => Promise<T>,
): Promise<T> {
  const token = await getReaderToken();
  try {
    return await call({ Authorization: `Bearer ${token}` });
  } catch (error) {
    if (!(error instanceof ApiError) || error.code !== 'unauthorized') throw error;
  }
  // Another call may have replaced the token already. Then use that one
  if ((await getReaderToken()) === token) {
    pending = createReader().catch((error: unknown) => {
      pending = null;
      throw error;
    });
  }
  return call({ Authorization: `Bearer ${await getReaderToken()}` });
}
