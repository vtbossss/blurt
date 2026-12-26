import { createBlurtClient, type components } from '@blurt/api-client';

/** Where the backend is. `make config` writes this into apps/client/.env */
export const apiUrl = process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000';

export const api = createBlurtClient(apiUrl);

/** `offline` is ours: the backend did not answer at all */
export type ErrorCode = components['schemas']['ErrorDetail']['code'] | 'offline';

export class ApiError extends Error {
  constructor(
    readonly code: ErrorCode,
    message: string,
    readonly retry: boolean,
  ) {
    super(message);
  }
}

type Answer<T> = { data?: T; error?: unknown };

/** Gives the data, or throws an ApiError that the screens know how to show */
export async function answerOf<T>(call: Promise<Answer<T>>): Promise<T> {
  let answer: Answer<T>;
  try {
    answer = await call;
  } catch {
    throw new ApiError('offline', 'The backend did not answer.', true);
  }
  if (answer.data !== undefined) return answer.data;
  const detail = (answer.error as components['schemas']['ErrorResponse'] | undefined)
    ?.error;
  if (!detail) throw new ApiError('server_error', 'Something went wrong.', true);
  throw new ApiError(detail.code, detail.message, detail.retry);
}
