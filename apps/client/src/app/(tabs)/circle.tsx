import { ComingSoon } from '@/components/ComingSoon';
import { Screen } from '@/components/Screen';
import { useTranslation } from '@/lib/i18n';

export default function Circle() {
  const { t } = useTranslation();
  return (
    <Screen title={t('circle.title')}>
      <ComingSoon>{t('circle.text')}</ComingSoon>
    </Screen>
  );
}
