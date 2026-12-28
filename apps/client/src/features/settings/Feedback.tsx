import { FeedbackForm } from '@/components/Feedback';
import { useTranslation } from '@/lib/i18n';

import { Setting } from './Setting';

/** Always there, for people who want to tell us something */
export function Feedback() {
  const { t } = useTranslation();
  return (
    <Setting title={t('feedback.tell')} value="">
      <FeedbackForm />
    </Setting>
  );
}
