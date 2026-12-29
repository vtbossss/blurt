import type { ReactNode } from 'react';

import { Notice } from '@/components/Notice';
import { Text } from '@/components/Text';
import type { Settings } from '@/lib/api/settings';
import { useTranslation } from '@/lib/i18n';
import { useChangeSettings, useSettings } from '@/lib/queries';

type Props = {
  children: (settings: Settings, change: (to: Partial<Settings>) => void) => ReactNode;
};

/** For the settings that the backend keeps. Says so when they do not load, or are not saved */
export function SavedSettings({ children }: Props) {
  const { t } = useTranslation();
  const { data, isError, refetch } = useSettings();
  const change = useChangeSettings();

  if (data) {
    return (
      <>
        {change.isError && <Notice>{t('settings.notSaved')}</Notice>}
        {children(data, change.mutate)}
      </>
    );
  }
  if (!isError) return <Text role="status">{t('settings.loading')}</Text>;
  return (
    <Notice action={{ label: t('common.tryAgain'), onPress: () => void refetch() }}>
      {t('settings.loadFailed')}
    </Notice>
  );
}
