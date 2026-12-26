import { router } from 'expo-router';

import { BackendCard } from '@/components/BackendCard';
import { Button } from '@/components/Button';
import { ComingSoon } from '@/components/ComingSoon';
import { Screen } from '@/components/Screen';

export default function Home() {
  return (
    <Screen title="What stuck with you?">
      <ComingSoon phase={1}>Your last book, its chapter, and one big mic.</ComingSoon>
      <Button
        kind="soft"
        label="Last time, in 30 seconds"
        onPress={() => router.push('/recap')}
      />
      <BackendCard />
    </Screen>
  );
}
