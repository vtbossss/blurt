import { Redirect, useLocalSearchParams } from 'expo-router';

import { Screen } from '@/components/Screen';
import { FriendBooks } from '@/features/circle';
import { circles } from '@/lib/circles';
import { nameOf } from '@/lib/friends';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';

export default function FriendScreen() {
  useTranslation();
  const { id } = useLocalSearchParams<{ id?: string }>();
  const friend = usePersisted(circles).friends.find((one) => one.id === id);
  if (!friend) return <Redirect href="/circle" />;
  return (
    <Screen title={nameOf(friend)} back spread>
      <FriendBooks friend={friend} />
    </Screen>
  );
}
