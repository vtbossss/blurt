import { useLocalSearchParams } from 'expo-router';

import { Screen } from '@/components/Screen';
import { StartCircle } from '@/features/circle';
import { useTranslation } from '@/lib/i18n';

/** Choose a book and who to read it with. A link can bring the title and the friend */
export default function ReadTogetherScreen() {
  const { t } = useTranslation();
  const { title, friend } = useLocalSearchParams<{ title?: string; friend?: string }>();
  return (
    <Screen title={t('circle.start')} back spread>
      <StartCircle title={title} friendId={friend} />
    </Screen>
  );
}
