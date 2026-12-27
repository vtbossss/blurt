import { router } from 'expo-router';

import { Screen } from '@/components/Screen';
import { AddBook } from '@/features/reading-session';
import { useTranslation } from '@/lib/i18n';

export default function AddBookScreen() {
  const { t } = useTranslation();
  return (
    <Screen title={t('home.question')} back full>
      <AddBook onAdded={() => router.dismissTo('/')} />
    </Screen>
  );
}
