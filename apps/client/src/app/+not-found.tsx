import { router } from 'expo-router';

import { Notice } from '@/components/Notice';
import { Screen } from '@/components/Screen';
import { useTranslation } from '@/lib/i18n';

/** For an old or a wrong link */
export default function NotFound() {
  const { t } = useTranslation();
  return (
    <Screen title={t('problem.lostTitle')} back>
      <Notice action={{ label: t('problem.goHome'), onPress: () => router.replace('/') }}>
        {t('problem.lostText')}
      </Notice>
    </Screen>
  );
}
