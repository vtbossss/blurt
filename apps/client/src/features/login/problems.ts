import { ApiError } from '@/lib/api/client';
import { t } from '@/lib/i18n';

/** Why it did not work, and what to do */
export function problemOf(error: unknown): string {
  switch (error instanceof ApiError ? error.code : null) {
    case 'code_wrong':
      return t('login.wrong');
    case 'invalid_input':
      return t('login.badEmail');
    case 'daily_limit':
      return t('login.limit');
    case 'email_unavailable':
      return t('login.noEmails');
    default:
      return t('common.failed');
  }
}
