import { useMutation } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';

import { Button } from '@/components/Button';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { removeFriend } from '@/lib/api/friends';
import type { Friend } from '@/lib/circles';
import { forgetFriend, nameOf } from '@/lib/friends';
import { useTranslation } from '@/lib/i18n';

/** The way to stop, with a check first */
export function RemoveFriend({ friend }: { friend: Friend }) {
  const { t } = useTranslation();
  const [asking, setAsking] = useState(false);
  const label = t('circle.remove', { name: nameOf(friend) });
  const close = () => setAsking(false);
  const remove = useMutation({
    mutationFn: () => removeFriend(friend.id),
    onSuccess: () => {
      router.dismissTo('/circle');
      void forgetFriend(friend.id);
    },
  });
  return (
    <>
      <Button kind="plain" label={label} onPress={() => setAsking(true)} />
      {asking && (
        <Sheet title={label} open onClose={close}>
          <Text>{t('circle.removeText')}</Text>
          {remove.isError && <Text role="alert">{t('common.failed')}</Text>}
          <Button
            label={label}
            disabled={remove.isPending}
            onPress={() => remove.mutate()}
          />
          <Button kind="soft" label={t('common.cancel')} onPress={close} />
        </Sheet>
      )}
    </>
  );
}
