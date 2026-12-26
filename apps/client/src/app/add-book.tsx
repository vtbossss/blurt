import { router, useLocalSearchParams } from 'expo-router';

import { Screen } from '@/components/Screen';
import { AddBook } from '@/features/reading-session';
import { useTranslation } from '@/lib/i18n';

export default function AddBookScreen() {
  const { t } = useTranslation();
  const { q } = useLocalSearchParams<{ q?: string }>();
  return (
    <Screen title={t('home.question')} back>
      <AddBook initialQuery={q} onAdded={() => router.dismissTo('/')} />
    </Screen>
  );
}
