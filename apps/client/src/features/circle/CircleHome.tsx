import { router, useIsFocused } from 'expo-router';
import { useState } from 'react';
import { ScrollView, StyleSheet, useWindowDimensions, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Button } from '@/components/Button';
import { Text } from '@/components/Text';
import { addExamples, circles, removeExamples, sameBook } from '@/lib/circles';
import { SAMPLE_ID } from '@/lib/api/sample';
import { useFreshFriends } from '@/lib/friends';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { useCurrentBook } from '@/lib/queries';
import { radius, space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { CircleCard } from './CircleCard';
import { EmptyCircle } from './EmptyCircle';
import { FriendCard } from './FriendCard';
import { InviteSheet } from './InviteSheet';
import { openCircle } from './openCircle';
import { SeenBooks } from './SeenBooks';

/** From here, the circles and the friends stand beside each other */
const BESIDE_FROM = 1600;
/** From here, the covers of friends are larger */
const LARGE_FROM = 2200;

/** Who they read with, and what their friends read now */
export function CircleHome() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const wide = useIsWide();
  const { width } = useWindowDimensions();
  const { circles: all, friends, example } = usePersisted(circles);
  const { book, books } = useCurrentBook();
  const shelf = books.data ?? [];
  const [inviting, setInviting] = useState(false);
  const [choosing, setChoosing] = useState(false);
  useFreshFriends(useIsFocused());
  // Someone can stop being a friend, and still be in a circle
  const nobody = friends.length + all.length === 0;
  const beside = width >= BESIDE_FROM;
  const start = () => router.push('/read-together');
  const edge = wide ? space.xxl : space.xl;

  return (
    <ScrollView
      style={{ backgroundColor: theme.background }}
      contentContainerStyle={{
        paddingTop: insets.top + edge,
        paddingHorizontal: edge,
        paddingBottom: space.xxl * 2,
      }}
    >
      <View style={styles.page}>
        <View style={styles.header}>
          <Text
            role="heading"
            size={wide ? 'display' : 'title'}
            weight="medium"
            style={styles.title}
          >
            {t('circle.title')}
          </Text>
          {!nobody && (
            <Button
              kind="soft"
              icon="plus"
              label={t('circle.addFriend')}
              onPress={() => setInviting(true)}
            />
          )}
        </View>
        {nobody ? (
          <EmptyCircle
            onInvite={() => setInviting(true)}
            onExample={() =>
              void addExamples(book && book.id !== SAMPLE_ID ? book : null)
            }
          />
        ) : (
          <>
            {example && (
              <View style={[styles.note, { backgroundColor: theme.tint }]}>
                <Text size="small" style={styles.noteWords}>
                  {t('circle.exampleNote')}
                </Text>
                <Button
                  kind="plain"
                  label={t('circle.removeExamples')}
                  onPress={() => void removeExamples()}
                />
              </View>
            )}
            <View style={beside ? styles.beside : styles.below}>
              <View style={[styles.part, beside && styles.circles]}>
                <Text role="heading" size="heading" weight="medium">
                  {t('circle.together')}
                </Text>
                {all.length === 0 && (
                  <Text color={theme.muted}>{t('circle.emptyText')}</Text>
                )}
                <View style={styles.cards}>
                  {all.map((circle) => (
                    <CircleCard
                      key={circle.id}
                      circle={circle}
                      friends={friends}
                      onOpen={() => openCircle(circle.id, wide)}
                    />
                  ))}
                </View>
                {friends.length > 0 && (
                  <View style={styles.start}>
                    <Button icon="plus" label={t('circle.start')} onPress={start} />
                  </View>
                )}
              </View>
              <View style={[styles.part, beside && styles.friends]}>
                <Text role="heading" size="heading" weight="medium">
                  {t('circle.friends')}
                </Text>
                <View style={wide ? styles.covers : styles.rows}>
                  {friends.map((friend) => (
                    <FriendCard
                      key={friend.id}
                      friend={friend}
                      tall={wide}
                      large={width >= LARGE_FROM}
                      same={shelf.some(
                        (mine) =>
                          friend.reading[0] !== undefined &&
                          sameBook(mine, friend.reading[0].book),
                      )}
                      onOpen={() =>
                        router.push({ pathname: '/friend', params: { id: friend.id } })
                      }
                    />
                  ))}
                </View>
                {!example && (
                  <View style={styles.start}>
                    <Button
                      kind="soft"
                      icon="eye"
                      label={t('circle.theySee')}
                      onPress={() => setChoosing(true)}
                    />
                  </View>
                )}
              </View>
            </View>
          </>
        )}
      </View>
      {choosing && <SeenBooks onClose={() => setChoosing(false)} />}
      {inviting && <InviteSheet onClose={() => setInviting(false)} />}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { width: '100%', gap: space.lg },
  header: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    gap: space.md,
  },
  below: { gap: space.lg },
  beside: { flexDirection: 'row', alignItems: 'flex-start', gap: space.xxl * 1.5 },
  part: { gap: space.lg },
  circles: { flex: 4, minWidth: 0 },
  friends: { flex: 3, minWidth: 0 },
  title: { flexGrow: 1 },
  note: {
    paddingLeft: space.lg,
    paddingVertical: space.xs,
    borderRadius: radius.lg,
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
  },
  noteWords: { flexGrow: 1, flexShrink: 1, flexBasis: 220, paddingVertical: space.sm },
  cards: { flexDirection: 'row', flexWrap: 'wrap', gap: space.lg },
  start: { alignItems: 'flex-start', marginBottom: space.md },
  rows: { gap: space.md },
  covers: { flexDirection: 'row', flexWrap: 'wrap', gap: space.xl },
});
