import { router } from 'expo-router';

import { BackendCard } from '@/components/BackendCard';
import { Screen } from '@/components/Screen';
import { AppLanguage, ThemeSetting, VoiceSettings, YourData } from '@/features/settings';
import { useTranslation } from '@/lib/i18n';

export default function You() {
  const { t } = useTranslation();
  return (
    <Screen title={t('menu.you')}>
      <AppLanguage />
      <VoiceSettings />
      <ThemeSetting />
      <YourData onDeleted={() => router.navigate('/')} />
      {__DEV__ && <BackendCard />}
    </Screen>
  );
}
