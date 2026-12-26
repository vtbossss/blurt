import { router } from 'expo-router';

import { Button } from '@/components/Button';
import { ComingSoon } from '@/components/ComingSoon';
import { Screen } from '@/components/Screen';

export default function Journal() {
  return (
    <Screen title="Journal">
      <ComingSoon phase={2}>
        Your books, and the reading sessions inside each one.
      </ComingSoon>
      <Button
        kind="soft"
        label="Open a session"
        onPress={() => router.push('/session')}
      />
      <Button kind="soft" label="Add a book" onPress={() => router.push('/add-book')} />
    </Screen>
  );
}
