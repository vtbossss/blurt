import { ApiError } from '@/lib/api/client';
import { t } from '@/lib/i18n';

/** Why an invite did not work, in words that say what to do */
export function problemOf(error: Error): string {
  switch (error instanceof ApiError ? error.code : null) {
    case 'not_found':
      return t('circle.deadLink');
    case 'invalid_input':
      return t('circle.ownLink');
    case 'daily_limit':
      return t('globe.limit');
    default:
      return t('common.failed');
  }
}
