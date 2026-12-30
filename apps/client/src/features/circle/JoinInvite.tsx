import { useMutation, useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Loading } from '@/components/Loading';
import { Notice } from '@/components/Notice';
import { Screen } from '@/components/Screen';
import { Text } from '@/components/Text';
import { about } from '@/features/profile/about';
import { ApiError } from '@/lib/api/client';
import { openInvite } from '@/lib/api/friends';
import { nameOf } from '@/lib/circles';
import { joinAs } from '@/lib/friends';
import { useTranslation } from '@/lib/i18n';
import { space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { NameField } from './NameField';
import { insteadToCircle } from './openCircle';
import { problemOf } from './problems';

const goHome = () => router.replace('/');

/** What someone sees who opens the link of a friend. Nothing happens until they accept */
export function JoinInvite({ code }: { code: string }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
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
    onSuccess: (circleId, saved) => {
      void about.set((words) => ({ ...words, name: saved }));
      if (circleId) insteadToCircle(circleId, wide);
      else router.replace('/circle');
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
  const { from_name, circle_name, book, people } = invite.data;
  return (
    <Screen
      title={t('circle.joinTitle', { name: nameOf({ name: from_name }) })}
      back
      middle
    >
      {book && (
        <View style={styles.circle}>
          <BookCover title={book.title} url={book.cover_url} width={72} />
          <View style={styles.words}>
            <Text weight="semibold">{circle_name ?? book.title}</Text>
            {circle_name !== null && circle_name !== book.title && (
              <Text size="small">{book.title}</Text>
            )}
            <Text size="small" color={theme.muted}>
              {t('circle.people', { count: people ?? 1 })}
            </Text>
          </View>
        </View>
      )}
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

const styles = StyleSheet.create({
  circle: { flexDirection: 'row', alignItems: 'center', gap: space.lg },
  words: { flex: 1, minWidth: 0 },
});
