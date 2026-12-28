import { Redirect, useLocalSearchParams } from 'expo-router';

import { Screen } from '@/components/Screen';
import { FriendBooks } from '@/features/circle';
import { circles } from '@/lib/circles';
import { usePersisted } from '@/lib/persisted';

export default function FriendScreen() {
  const { id } = useLocalSearchParams<{ id?: string }>();
  const friend = usePersisted(circles).friends.find((one) => one.id === id);
  if (!friend) return <Redirect href="/circle" />;
  return (
    <Screen title={friend.name} back>
      <FriendBooks friend={friend} />
    </Screen>
  );
}
