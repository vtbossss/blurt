import { router } from 'expo-router';

import { BackendCard } from '@/components/BackendCard';
import { Button } from '@/components/Button';
import { Screen } from '@/components/Screen';
import { openFirstSteps } from '@/features/onboarding';
import { AppLanguage, ThemeSetting, VoiceSettings, YourData } from '@/features/settings';
import { useTranslation } from '@/lib/i18n';
import { useCurrentBook } from '@/lib/queries';
import { closeRecap } from '@/lib/stage';

export default function Settings() {
  const { t } = useTranslation();
  const { book } = useCurrentBook();
  const goHome = () => router.dismissTo('/');
  const showAround = () => {
    void openFirstSteps();
    closeRecap();
    goHome();
  };
  return (
    <Screen title={t('settings.title')} back>
      <AppLanguage />
      <VoiceSettings />
      <ThemeSetting />
      {book && <Button kind="soft" label={t('settings.tour')} onPress={showAround} />}
      <YourData onDeleted={goHome} />
      {__DEV__ && <BackendCard />}
    </Screen>
  );
}
