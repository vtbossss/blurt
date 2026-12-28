import type { ErrorCode } from '@/lib/api/client';

const messages = {
  nothing_to_recap: 'recap.empty',
  language_not_supported: 'recap.cannotSpeak',
  daily_limit: 'recap.tomorrow',
  offline: 'recap.offline',
} as const satisfies Partial<Record<ErrorCode, string>>;

/** Plain words for each reason why there is no recap */
export const messageForRecap = (code: ErrorCode | null) =>
  code !== null && code in messages
    ? messages[code as keyof typeof messages]
    : 'recap.failed';

/** The others stay the same, however often someone asks today */
export const canPlayLater = (code: ErrorCode | null) =>
  code === null || code === 'offline' || !(code in messages);
