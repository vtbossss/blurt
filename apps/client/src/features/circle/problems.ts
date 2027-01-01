import { ApiError } from '@/lib/api/client';
import { MOST_PEOPLE } from '@/lib/circles';
import { t } from '@/lib/i18n';

/** Why an invite did not work, in words that say what to do */
export function problemOf(error: Error): string {
  switch (error instanceof ApiError ? error.code : null) {
    case 'not_found':
      return t('circle.deadLink');
    case 'invalid_input':
      return t('circle.ownLink');
    case 'circle_full':
      return t('circle.full', { count: MOST_PEOPLE });
    case 'daily_limit':
      return t('globe.limit');
    default:
      return t('common.failed');
  }
}

/** Everything that they can choose is valid, so what is left is too many circles */
export const startProblem = (error: Error): string =>
  error instanceof ApiError && error.code === 'invalid_input'
    ? t('circle.tooMany')
    : t('common.failed');
