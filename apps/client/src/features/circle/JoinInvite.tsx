import { useMutation, useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';

import { Button } from '@/components/Button';
import { Loading } from '@/components/Loading';
import { Notice } from '@/components/Notice';
import { Screen } from '@/components/Screen';
import { Text } from '@/components/Text';
import { about } from '@/features/profile/about';
import { ApiError } from '@/lib/api/client';
import { openInvite } from '@/lib/api/friends';
import { joinAs, nameOf } from '@/lib/friends';
import { useTranslation } from '@/lib/i18n';

import { NameField } from './NameField';
import { problemOf } from './problems';

const goHome = () => router.replace('/');

/** What someone sees who opens the link of a friend. Nothing happens until they accept */
export function JoinInvite({ code }: { code: string }) {
  const { t } = useTranslation();
  const [name, setName] = useState(() => about.get().name);
  const invite = useQuery({
    queryKey: ['invite', code],
    queryFn: () => openInvite(code),
    enabled: code !== '',
    retry: false,
    gcTime: 0,
    // It must not go away while they type their name
    staleTime: Infinity,
  });
  const join = useMutation({
    mutationFn: (as: string) => joinAs(as, code),
    onSuccess: (_done, saved) => {
      void about.set((words) => ({ ...words, name: saved }));
      router.replace('/circle');
    },
  });
  const accept = () => {
    if (name.trim() && !join.isPending) join.mutate(name.trim());
  };

  if (code === '' || invite.isError) {
    const dead =
      code === '' ||
      (invite.error instanceof ApiError && invite.error.code === 'not_found');
    return (
      <Screen title={t('circle.title')} back middle>
        <Notice
          action={
            dead
              ? { label: t('problem.goHome'), onPress: goHome }
              : { label: t('common.tryAgain'), onPress: () => void invite.refetch() }
          }
        >
          {dead ? t('circle.deadLink') : t('common.failed')}
        </Notice>
      </Screen>
    );
  }
  if (invite.data === undefined) {
    return <Loading>{t('settings.loading')}</Loading>;
  }
  return (
    <Screen
      title={t('circle.joinTitle', { name: nameOf({ name: invite.data }) })}
      back
      middle
    >
      <Text>{t('circle.inviteText')}</Text>
      <NameField value={name} onChange={setName} onDone={accept} />
      {join.isError && <Text role="alert">{problemOf(join.error)}</Text>}
      <Button
        label={t('circle.accept')}
        disabled={!name.trim() || join.isPending}
        onPress={accept}
      />
      <Button kind="plain" label={t('circle.notNow')} onPress={goHome} />
    </Screen>
  );
}
