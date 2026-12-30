import { router, useIsFocused } from 'expo-router';
import { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, useWindowDimensions, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BookCover } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Faces } from '@/components/Face';
import { IconButton } from '@/components/IconButton';
import { Text } from '@/components/Text';
import {
  circles,
  isFull,
  nameOf,
  newIn,
  sameBook,
  titleOf,
  type Circle,
} from '@/lib/circles';
import { columnsIn, scrollBar } from '@/lib/columns';
import { useFreshFriends } from '@/lib/friends';
import { goBack } from '@/lib/goBack';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { useAddBook, useBooks } from '@/lib/queries';
import { menuWidth, space, useTheme } from '@/lib/theme';
import { dayOf } from '@/lib/time';
import { see } from '@/lib/together';
import { useIsWide } from '@/lib/useIsWide';

import { InviteSheet } from './InviteSheet';
import { ManageSheet } from './ManageSheet';
import { PickSheet } from './PickSheet';
import { ThoughtView } from './ThoughtView';
import { Week } from './Week';
import { byDay } from './days';

/** The part about the circle, on a wide screen */
const SIDE = { share: 0.22, least: 340, most: 520 };
/** Days stand beside each other when each can be this wide */
const DAY = { least: 420, most: 760 };

/** Two to five people with one book, and the thoughts that they chose to share */
export function CircleView({ circle }: { circle: Circle }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const wide = useIsWide();
  const { width } = useWindowDimensions();
  const side = Math.min(SIDE.most, Math.max(SIDE.least, Math.round(width * SIDE.share)));
  const days = byDay(circle.thoughts);
  const room = width - menuWidth - side - 2 * space.xl - scrollBar;
  const column = columnsIn(room, DAY.least, space.xxl, days.length);
  const dayWidth = wide ? Math.min(DAY.most, column.width) : '100%';
  const { example } = usePersisted(circles);
  const names = circle.members.map(nameOf);
  useFreshFriends(useIsFocused());
  const books = useBooks();
  const mine = books.data?.find((book) => sameBook(book, circle.book));
  const addBook = useAddBook();
  const [sheet, setSheet] = useState<'pick' | 'manage' | 'invite' | null>(null);
  const close = () => setSheet(null);
  // They stay marked as new until this screen closes
  const [seenBefore] = useState(circle.seen_at);
  const fresh = new Set(newIn({ ...circle, seen_at: seenBefore }).map(({ id }) => id));
  const { id } = circle;
  // More can arrive while they look
  const unseen = newIn(circle).length > 0;
  useEffect(() => {
    if (unseen) see(id);
  }, [id, unseen]);

  const back = () => (wide ? router.setParams({ open: '' }) : goBack());

  const buttons = (
    <View style={styles.buttons}>
      <IconButton icon="back" label={t('common.back')} onPress={back} />
      <IconButton
        icon="more"
        label={t('circle.manage')}
        onPress={() => setSheet('manage')}
      />
    </View>
  );
  const about = (
    <>
      <View style={wide ? styles.aboutWide : styles.about}>
        <BookCover
          title={circle.book.title}
          url={circle.book.cover_url}
          width={wide ? Math.round(side * 0.44) : 88}
        />
        <View style={!wide && styles.fill}>
          <Text role="heading" size={wide ? 'display' : 'title'} weight="medium">
            {titleOf(circle)}
          </Text>
          {titleOf(circle) !== circle.book.title && (
            <Text color={theme.muted}>{circle.book.title}</Text>
          )}
        </View>
      </View>
      <View style={styles.people}>
        <Faces names={names} size={44} />
        <Text size="small" color={theme.muted} style={styles.fill}>
          {[t('menu.you'), ...names].join(', ')}
        </Text>
        {!isFull(circle) && (
          <IconButton
            icon="plus"
            label={t(example ? 'circle.addFriend' : 'circle.inviteHere')}
            onPress={() => setSheet('invite')}
          />
        )}
      </View>
      {mine ? (
        <Button
          icon="share"
          label={t('circle.fromJournal')}
          onPress={() => setSheet('pick')}
        />
      ) : (
        !books.isPending && (
          <Button
            icon="plus"
            label={t('circle.addBook')}
            disabled={addBook.isPending}
            onPress={() => addBook.mutate(circle.book)}
          />
        )
      )}
      {addBook.isError && <Text role="alert">{t('common.failed')}</Text>}
      <Week circle={circle} />
    </>
  );
  const thoughts =
    circle.thoughts.length === 0 ? (
      <Text color={theme.muted}>
        {/* Who joined later does not see what was shared before */}
        {t(circle.started_by_me ? 'circle.beFirst' : 'circle.fromNowOn')}
      </Text>
    ) : (
      days.map((day) => (
        <View key={day[0].id} style={[styles.day, { width: dayWidth }]}>
          <Text role="heading" size="heading" weight="medium">
            {dayOf(day[0].created_at)}
          </Text>
          {day.map((thought) => (
            <ThoughtView
              key={thought.id}
              thought={thought}
              author={
                thought.author_id === null
                  ? undefined
                  : nameOf({ name: thought.author_name ?? '' })
              }
              fresh={fresh.has(thought.id)}
              circleId={id}
            />
          ))}
        </View>
      ))
    );

  return (
    <View
      role={wide ? undefined : 'main'}
      style={[styles.screen, { backgroundColor: theme.background }]}
    >
      {wide ? (
        <View style={styles.wide}>
          <ScrollView
            style={[styles.side, { width: side }]}
            contentContainerStyle={styles.content}
          >
            {buttons}
            {about}
          </ScrollView>
          <ScrollView style={styles.fill} contentContainerStyle={styles.content}>
            <View style={styles.thoughts}>{thoughts}</View>
          </ScrollView>
        </View>
      ) : (
        <ScrollView
          contentContainerStyle={[
            styles.phone,
            {
              paddingTop: insets.top + space.lg,
              paddingBottom: insets.bottom + space.xxl,
            },
          ]}
        >
          {buttons}
          {about}
          {thoughts}
        </ScrollView>
      )}
      {sheet === 'pick' && mine && (
        <PickSheet circle={circle} book={mine} onClose={close} />
      )}
      {sheet === 'manage' && (
        <ManageSheet circle={circle} onLeft={back} onClose={close} />
      )}
      {sheet === 'invite' && (
        <InviteSheet circle={example ? undefined : circle} onClose={close} />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  fill: { flex: 1, minWidth: 0 },
  phone: { paddingHorizontal: space.xl, gap: space.lg },
  wide: { flex: 1, flexDirection: 'row' },
  side: { flexGrow: 0, flexShrink: 0 },
  content: { padding: space.xl, gap: space.lg },
  thoughts: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'flex-start',
    columnGap: space.xxl,
    rowGap: space.xl,
  },
  buttons: { flexDirection: 'row', justifyContent: 'space-between' },
  about: { flexDirection: 'row', alignItems: 'center', gap: space.lg },
  aboutWide: { gap: space.lg },
  people: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  day: { gap: space.lg },
});
