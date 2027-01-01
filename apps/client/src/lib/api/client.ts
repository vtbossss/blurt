import { createBlurtClient, type components } from '@blurt/api-client';

/** Where the backend is. `make config` writes this into apps/client/.env */
export const apiUrl = process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000';

export const api = createBlurtClient(apiUrl);

/** Agreed for login, but not in the generated client yet */
type LoginCode = 'code_wrong' | 'email_unavailable';
/** `offline` is ours: the backend did not answer at all */
export type ErrorCode =
  components['schemas']['ErrorDetail']['code'] | LoginCode | 'offline';

export class ApiError extends Error {
  constructor(
    readonly code: ErrorCode,
    message: string,
    readonly retry: boolean,
  ) {
    super(message);
  }
}

type Answer<T> = { data?: T; error?: unknown; response: Response };

/** Gives the data, or throws an ApiError that the screens know how to show */
export async function answerOf<T>(call: Promise<Answer<T>>): Promise<T> {
  const { data } = await successOf(call);
  if (data === undefined) throw broken();
  return data;
}

/** For an answer with nothing in it */
export async function doneOf(call: Promise<Answer<unknown>>): Promise<void> {
  await successOf(call);
}

async function successOf<T>(call: Promise<Answer<T>>): Promise<Answer<T>> {
  let answer: Answer<T>;
  try {
    answer = await call;
  } catch {
    throw new ApiError('offline', 'The backend did not answer.', true);
  }
  if (answer.response.ok) return answer;
  const detail = (answer.error as components['schemas']['ErrorResponse'] | undefined)
    ?.error;
  if (!detail) throw broken();
  throw new ApiError(detail.code, detail.message, detail.retry);
}

const broken = () => new ApiError('server_error', 'Something went wrong.', true);
