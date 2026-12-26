/** The answer to `POST /v1/readers`, from docs/api-contract.md */
export type NewReader = { reader_id: string; token: string };

const FAKE_PREFIX = 'fake-';

/**
 * FAKE until the backend has `POST /v1/readers`. Then call it here through `api`. Tokens
 * made here start with `fake-`, and `isUsableToken` must then refuse them, so that people
 * who opened the app before get a real one.
 */
export async function createReader(): Promise<NewReader> {
  const id = Math.random().toString(36).slice(2);
  return { reader_id: `${FAKE_PREFIX}${id}`, token: `${FAKE_PREFIX}${id}` };
}

export const isUsableToken = (token: string | null): token is string => Boolean(token);
