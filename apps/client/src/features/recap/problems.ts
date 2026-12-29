import type { ErrorCode } from '@/lib/api/client';

const messages = {
  nothing_to_recap: 'recap.empty',
  language_not_supported: 'recap.cannotSpeak',
  daily_limit: 'recap.dailyLimit',
  offline: 'recap.offline',
} as const satisfies Partial<Record<ErrorCode, string>>;

/** Plain words for each reason why there is no recap */
export const messageForRecap = (code: ErrorCode | null) =>
  code !== null && code in messages
    ? messages[code as keyof typeof messages]
    : 'recap.failed';

/** The same answer each time, until they talk or choose another language */
const FINAL: ErrorCode[] = ['nothing_to_recap', 'language_not_supported'];

/** Asking again costs nothing after a daily limit, and we can start it again during the day */
export const canPlayLater = (code: ErrorCode | null) =>
  code === null || !FINAL.includes(code);
