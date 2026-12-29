import { router } from 'expo-router';

import { BackendCard } from '@/components/BackendCard';
import { Button } from '@/components/Button';
import { Screen } from '@/components/Screen';
import { showTourAgain } from '@/features/onboarding';
import {
  AppLanguage,
  Credits,
  Feedback,
  ThemeSetting,
  VoiceSettings,
  YourData,
} from '@/features/settings';
import { useTranslation } from '@/lib/i18n';
import { useCurrentBook } from '@/lib/queries';
import { closeRecap } from '@/lib/stage';

export default function Settings() {
  const { t } = useTranslation();
  const { book } = useCurrentBook();
  const goHome = () => router.dismissTo('/');
  const showAround = () => {
    void showTourAgain();
    closeRecap();
    goHome();
  };
  return (
    <Screen title={t('settings.title')} back>
      <AppLanguage />
      <VoiceSettings />
      <ThemeSetting />
      {/* The tour points at things that are there only with a book */}
      {book && <Button kind="soft" label={t('settings.tour')} onPress={showAround} />}
      <Feedback />
      <YourData onDeleted={goHome} />
      <Credits />
      {__DEV__ && <BackendCard />}
    </Screen>
  );
}
