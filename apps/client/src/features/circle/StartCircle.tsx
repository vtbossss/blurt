import { useMutation } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Face } from '@/components/Face';
import { Field } from '@/components/Field';
import { Notice } from '@/components/Notice';
import { Option, OptionGroup } from '@/components/Option';
import { Text } from '@/components/Text';
import { Tick } from '@/components/Tick';
import {
  circles,
  LONGEST_CIRCLE_NAME,
  MOST_PEOPLE,
  nameOf,
  sameBook,
  type SharedBook,
} from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { useBooks } from '@/lib/queries';
import { space, useTheme } from '@/lib/theme';
import { start } from '@/lib/together';
import { useIsWide } from '@/lib/useIsWide';

import { goToCircle } from './openCircle';
import { startProblem } from './problems';

type Props = {
  /** The book that is chosen at first. It can be one that only the friend has */
  title?: string;
  friendId?: string;
};

export function StartCircle({ title, friendId }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
  const { friends } = usePersisted(circles);
  const shelf = useBooks().data ?? [];
  const theirs = friends
    .find(({ id }) => id === friendId)
    ?.reading.map(({ book }) => book)
    .filter((book) => !shelf.some((mine) => sameBook(mine, book)));
  const books = [...shelf, ...(theirs ?? [])];
  const [chosen, setChosen] = useState(title);
  const book = books.find((one) => one.title === chosen) ?? books[0];
  const [ticked, setTicked] = useState(() => {
    if (friendId) return [friendId];
    // With one friend there is nothing to choose
    return friends.length === 1 ? friends.map(({ id }) => id) : [];
  });
  // Someone can stop being a friend while this is open
  const picked = ticked.filter((id) => friends.some((friend) => friend.id === id));
  const [name, setName] = useState('');
  const several = picked.length > 1;
  const full = picked.length >= MOST_PEOPLE - 1;

  const begin = useMutation({
    mutationFn: (one: SharedBook) => start(one, picked, name),
    onSuccess: (id) => goToCircle(id, wide),
  });

  if (friends.length === 0) {
    return (
      <Notice
        action={{ label: t('common.back'), onPress: () => router.dismissTo('/circle') }}
      >
        {t('share.nobody')}
      </Notice>
    );
  }
  if (!book) {
    return (
      <Notice action={{ label: t('book.add'), onPress: () => router.push('/add-book') }}>
        {t('journal.noBooks')}
      </Notice>
    );
  }
  return (
    <View style={wide ? styles.beside : styles.part}>
      <View style={[styles.part, wide && styles.half]}>
        <Text role="heading" size="heading" weight="medium">
          {t('circle.whichBook')}
        </Text>
        <OptionGroup label={t('circle.whichBook')}>
          {books.map((one) => (
            <Option
              key={`${one.title} ${one.author}`}
              label={one.title}
              detail={one.author}
              chosen={one === book}
              onChoose={() => setChosen(one.title)}
            >
              <BookCover title={one.title} url={one.cover_url} width={36} />
            </Option>
          ))}
        </OptionGroup>
      </View>
      <View style={[styles.part, wide && styles.half]}>
        <Text role="heading" size="heading" weight="medium">
          {t('circle.withWhom')}
        </Text>
        {friends.map((friend) => {
          const on = picked.includes(friend.id);
          return (
            <Tick
              key={friend.id}
              label={nameOf(friend)}
              ticked={on}
              disabled={full && !on}
              onChange={() =>
                setTicked(
                  on ? picked.filter((id) => id !== friend.id) : [...picked, friend.id],
                )
              }
            >
              <Face name={nameOf(friend)} />
            </Tick>
          );
        })}
        <Text size="small" color={theme.muted}>
          {t('circle.upTo', { count: MOST_PEOPLE })}
        </Text>
        {several && (
          <Field
            aria-label={t('circle.name')}
            placeholder={t('circle.name')}
            maxLength={LONGEST_CIRCLE_NAME}
            value={name}
            onChangeText={setName}
          />
        )}
        {begin.isError && <Text role="alert">{startProblem(begin.error)}</Text>}
        <Button
          saves
          label={t('circle.begin')}
          disabled={picked.length === 0 || (several && !name.trim()) || begin.isPending}
          onPress={() => begin.mutate(book)}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  beside: { flexDirection: 'row', alignItems: 'flex-start', gap: space.xxl * 1.5 },
  half: { flex: 1, minWidth: 0 },
  part: { gap: space.lg },
});
