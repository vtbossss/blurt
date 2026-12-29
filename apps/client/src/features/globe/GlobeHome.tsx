import { useQuery } from '@tanstack/react-query';
import { router, useIsFocused } from 'expo-router';
import { useState } from 'react';
import { Pressable, StyleSheet, useWindowDimensions, View } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Icon } from '@/components/Icon';
import { Notice } from '@/components/Notice';
import { Screen } from '@/components/Screen';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import type { Blurt } from '@/lib/api/blurts';
import { popularBooks } from '@/lib/api/books';
import type { BookMatch } from '@/lib/api/types';
import { sameBook } from '@/lib/circles';
import { columnsIn, scrollBar } from '@/lib/columns';
import { currentBookId } from '@/lib/currentBook';
import { showWaiting, useFeed, type Feed } from '@/lib/globe';
import { useTranslation } from '@/lib/i18n';
import { useAddBook, useBooks } from '@/lib/queries';
import { menuWidth, radius, space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { BlurtView } from './BlurtView';
import { MoreSheet } from './MoreSheet';
import { LEAST_SIDE, PopularBooks } from './PopularBooks';
import { emptyDraft, PostSheet, RulesLink } from './PostSheet';

/** From this many blurts, they carry the page. With fewer, the books do */
const ENOUGH = 5;
/** On a wide screen, how much of the page the books fill */
const BOOKS_SHARE = { few: 0.5, enough: 0.28 };
/** Blurts stand in columns when each can be this wide */
const LEAST_BLURT = 460;
const COLUMN_GAP = space.xxl * 1.5;

/** For everyone who uses Blurt: short public thoughts, and the books that many people read */
export function GlobeHome() {
  const { t } = useTranslation();
  const wide = useIsWide();
  const { width } = useWindowDimensions();
  const shelf = useBooks().data ?? [];
  const popular = useQuery({ queryKey: ['popular'], queryFn: popularBooks });
  const { data: feed, isPending, dataUpdatedAt } = useFeed(useIsFocused());
  const [chosen, setChosen] = useState<BookMatch | null>(null);
  const [more, setMore] = useState<Blurt | null>(null);
  const [writing, setWriting] = useState(false);
  const [draft, setDraft] = useState(emptyDraft);

  const open = (book: BookMatch) => {
    const mine = shelf.find((own) => sameBook(own, book));
    if (!mine) return setChosen(book);
    void currentBookId.set(() => mine.id);
    router.navigate('/');
  };

  const full = !!feed && feed.shown.length >= ENOUGH;
  const beside = wide && !!feed;
  const page = width - menuWidth - 2 * space.xxl - scrollBar;
  const share = full ? BOOKS_SHARE.enough : BOOKS_SHARE.few;
  const side = Math.max(LEAST_SIDE, Math.round((page - COLUMN_GAP) * share));
  const look = beside ? 'side' : full ? 'row' : 'grid';
  const books =
    popular.isError && !popular.data ? (
      <Notice
        action={{ label: t('common.tryAgain'), onPress: () => void popular.refetch() }}
      >
        {t('globe.failed')}
      </Notice>
    ) : (
      // Where the books go depends on the blurts, so nothing jumps when those arrive
      <PopularBooks
        books={isPending ? undefined : popular.data}
        look={look}
        room={side}
        onOpen={open}
      />
    );
  const blurts = feed && (
    <Blurts
      feed={feed}
      room={beside ? page - COLUMN_GAP - side : undefined}
      now={dataUpdatedAt}
      onBook={(book) => open(book)}
      onMore={setMore}
    />
  );
  return (
    <Screen title={t('menu.globe')} spread={wide}>
      {feed && <Text>{t('globe.line')}</Text>}
      <View style={beside && styles.columns}>
        <View style={[styles.main, beside && styles.fill]}>
          {feed && <Write onPress={() => setWriting(true)} />}
          {full && !beside && books}
          {blurts}
          {!full && !beside && books}
        </View>
        {beside && books}
      </View>
      {chosen && <AddSheet book={chosen} onClose={() => setChosen(null)} />}
      {more && <MoreSheet blurt={more} onClose={() => setMore(null)} />}
      {writing && (
        <PostSheet draft={draft} onDraft={setDraft} onClose={() => setWriting(false)} />
      )}
    </Screen>
  );
}

/** Opens the place to write. All of it is one button, also for a screen reader */
function Write({ onPress }: { onPress: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <Pressable
      role="button"
      onPress={onPress}
      style={({ pressed }) => [
        styles.write,
        { backgroundColor: theme.card, borderColor: theme.accent },
        pressed && styles.pressed,
      ]}
    >
      <View style={[styles.plus, { backgroundColor: theme.accent }]}>
        <Icon name="plus" size={20} color={theme.onAccent} />
      </View>
      <Text color={theme.muted} style={styles.invite}>
        {t('globe.write')}
      </Text>
      <View style={[styles.post, { backgroundColor: theme.tint }]}>
        <Text weight="semibold" color={theme.accent}>
          {t('globe.post')}
        </Text>
      </View>
    </Pressable>
  );
}

type BlurtsProps = {
  feed: Feed;
  /** Undefined on a phone, where they stand in one column */
  room?: number;
  now: number;
  onBook: (book: BookMatch) => void;
  onMore: (blurt: Blurt) => void;
};

function Blurts({ feed: { shown, waiting }, room, now, onBook, onMore }: BlurtsProps) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  if (shown.length === 0) return <Text color={theme.muted}>{t('globe.empty')}</Text>;
  const { count, width } = columnsIn(room ?? 0, LEAST_BLURT, space.xxl, shown.length);
  return (
    <View style={styles.main}>
      <View style={styles.header}>
        <Text role="heading" size="heading" weight="medium">
          {t('globe.fresh')}
        </Text>
        <RulesLink />
      </View>
      {waiting.length > 0 && (
        <Button
          kind="soft"
          label={t('globe.new', { count: waiting.length })}
          onPress={showWaiting}
        />
      )}
      <View role="list" style={styles.list}>
        {shown.map((blurt) => (
          <BlurtView
            key={blurt.id}
            width={count > 1 ? width : '100%'}
            blurt={blurt}
            now={now}
            onBook={() => onBook(blurt.book)}
            onMore={() => onMore(blurt)}
          />
        ))}
      </View>
    </View>
  );
}

function AddSheet({ book, onClose }: { book: BookMatch; onClose: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const add = useAddBook();
  return (
    <Sheet title={book.title} open onClose={onClose}>
      <View style={styles.chosen}>
        <BookCover title={book.title} url={book.cover_url} width={130} />
        {book.author !== '' && <Text color={theme.muted}>{book.author}</Text>}
      </View>
      {add.isError && <Text role="alert">{t('common.failed')}</Text>}
      <Button
        label={add.isPending ? t('book.adding') : t('book.addThis')}
        disabled={add.isPending}
        onPress={() =>
          add.mutate(book, {
            onSuccess: () => {
              onClose();
              router.navigate('/');
            },
          })
        }
      />
    </Sheet>
  );
}

const styles = StyleSheet.create({
  columns: { flexDirection: 'row', alignItems: 'flex-start', gap: COLUMN_GAP },
  main: { gap: space.xl },
  fill: { flex: 1, minWidth: 0 },
  header: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: -space.md,
  },
  list: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    columnGap: space.xxl,
    rowGap: space.xl,
  },
  write: {
    minHeight: 54,
    padding: space.sm,
    borderWidth: 2,
    borderRadius: radius.md,
    flexDirection: 'row',
    // In a language with long words, "Post" goes below them on a small phone
    flexWrap: 'wrap',
    alignItems: 'center',
    gap: space.md,
  },
  invite: { flexGrow: 1, flexShrink: 1, flexBasis: 150 },
  plus: {
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: 'center',
    justifyContent: 'center',
  },
  post: {
    minHeight: 36,
    marginLeft: 'auto',
    paddingHorizontal: space.md,
    borderRadius: radius.sm,
    justifyContent: 'center',
  },
  chosen: { alignItems: 'center', gap: space.md },
  pressed: { opacity: 0.7 },
});
