import { router, useLocalSearchParams } from 'expo-router';

import { Screen } from '@/components/Screen';
import { AddBook } from '@/features/reading-session';

export default function AddBookScreen() {
  const { q } = useLocalSearchParams<{ q?: string }>();
  return (
    <Screen title="What are you reading?" back>
      <AddBook initialQuery={q} onAdded={() => router.dismissTo('/')} />
    </Screen>
  );
}
