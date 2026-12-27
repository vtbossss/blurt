import { router } from 'expo-router';

import { BackendCard } from '@/components/BackendCard';
import { Button } from '@/components/Button';
import { Screen } from '@/components/Screen';
import { showTourAgain } from '@/features/onboarding';
import { AppLanguage, ThemeSetting, VoiceSettings, YourData } from '@/features/settings';
import { useTranslation } from '@/lib/i18n';
import { useCurrentBook } from '@/lib/queries';
import { closeRecap } from '@/lib/stage';

export default function You() {
  const { t } = useTranslation();
  const { book } = useCurrentBook();
  const showAround = () => {
    void showTourAgain();
    closeRecap();
    router.navigate('/');
  };
  return (
    <Screen title={t('menu.you')}>
      <AppLanguage />
      <VoiceSettings />
      <ThemeSetting />
      {/* The tour points at things that are there only with a book */}
      {book && <Button kind="soft" label={t('settings.tour')} onPress={showAround} />}
      <YourData onDeleted={() => router.navigate('/')} />
      {__DEV__ && <BackendCard />}
    </Screen>
  );
}
