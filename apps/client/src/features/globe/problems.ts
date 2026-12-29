import { ApiError } from '@/lib/api/client';
import { t } from '@/lib/i18n';

/** Why it did not work, in words that say what to do */
export function problemOf(error: Error): string {
  switch (error instanceof ApiError ? error.code : null) {
    case 'blurt_rude':
      return t('globe.rude');
    case 'blurt_private':
      return t('globe.private');
    case 'blurt_off_topic':
      return t('globe.offTopic');
    case 'daily_limit':
      return t('globe.limit');
    case 'sarvam_unavailable':
      return t('globe.notNow');
    default:
      return t('common.failed');
  }
}
