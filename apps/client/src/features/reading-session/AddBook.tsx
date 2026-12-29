import { useQuery } from '@tanstack/react-query';
import { useEffect, useRef, useState, type ReactNode, type Ref } from 'react';
import {
  Pressable,
  StyleSheet,
  View,
  type ScrollViewInstance,
  type StyleProp,
  type TextInputInstance,
  type ViewStyle,
} from 'react-native';

import { BookCover, CoverSkeleton } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Expand } from '@/components/Expand';
import { FadingScroll } from '@/components/FadingScroll';
import { Field } from '@/components/Field';
import { GlassButton } from '@/components/GlassButton';
import { IconButton } from '@/components/IconButton';
import { Notice } from '@/components/Notice';
import { SkeletonLines } from '@/components/Skeleton';
import { Text } from '@/components/Text';
import { MIN_SEARCH_LETTERS, searchBooks } from '@/lib/api/books';
import type { BookMatch } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { useAddBook } from '@/lib/queries';
import { radius, space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

/** Books we do not have yet can take seconds, so do not search on each letter */
const INTERVAL_MS = 500;
const LONGEST_SEARCH = 200;
/** How many places to show while the books are on their way */
const PLACES = { wide: 5, phone: 4 };

/**
 * What to search for while someone types: the first letters that are enough at once, and then the
 * newest text at most once in each interval. The last text always follows, so the books match it.
 * The second value searches now.
 */
function useSearchText(text: string): [string, () => void] {
  const [searched, setSearched] = useState(text);
  const last = useRef(-Infinity);
  useEffect(() => {
    if (text === searched) return;
    const search = () => {
      // Too short to search for, so the next letter does not have to wait
      last.current = text.length < MIN_SEARCH_LETTERS ? -Infinity : Date.now();
      setSearched(text);
    };
    const wait = Math.max(0, last.current + INTERVAL_MS - Date.now());
    const timer = setTimeout(search, text.length < MIN_SEARCH_LETTERS ? 0 : wait);
    return () => clearTimeout(timer);
  }, [text, searched]);
  return [
    searched,
    () => {
      last.current = Date.now();
      setSearched(text);
    },
  ];
}

type Props = {
  onAdded?: () => void;
  /** On the silk of the first screen, where the books open under the search */
  onSilk?: boolean;
  /** Says when the books open or close, so that the page can make room */
  onOpen?: (open: boolean) => void;
};

/**
 * Search for a book, and add it with one tap. Everything happens in the same place. Only the
 * books scroll, so put it in something with a fixed height
 */
export function AddBook({ onAdded, onSilk = false, onOpen }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
  const field = useRef<TextInputInstance>(null);
  const [query, setQuery] = useState('');
  const [byHand, setByHand] = useState(false);
  const typed = query.trim();
  const [searched, searchNow] = useSearchText(typed);
  const enough = typed.length >= MIN_SEARCH_LETTERS;
  const search = useQuery({
    queryKey: ['book-search', searched],
    queryFn: ({ signal }) => searchBooks(searched, signal),
    enabled: searched.length >= MIN_SEARCH_LETTERS,
    placeholderData: (before) => before,
  });
  const add = useAddBook();
  // A second tap can come before the page shows that the first one works
  const adding = useRef(false);
  const books = useRef<ScrollViewInstance>(null);

  // Other books start at the top again
  useEffect(() => {
    books.current?.scrollTo({ y: 0, animated: false });
  }, [searched]);

  const change = (text: string) => {
    setQuery(text);
    onOpen?.(text.trim().length >= MIN_SEARCH_LETTERS);
  };
  const find = () => {
    if (enough) searchNow();
    else field.current?.focus();
  };
  const clear = () => {
    change('');
    field.current?.focus();
  };
  const choose = (match: BookMatch) => {
    if (adding.current) return;
    adding.current = true;
    add.mutate(match, {
      onSuccess: onAdded,
      onSettled: () => {
        adding.current = false;
      },
    });
  };

  if (byHand) {
    const form = (
      <ByHand
        title={typed}
        saving={add.isPending}
        failed={add.isError}
        onSave={choose}
        onBack={() => {
          setByHand(false);
          onOpen?.(enough);
        }}
      />
    );
    return (
      <Box onSilk={onSilk} style={styles.narrow}>
        <View style={onSilk ? styles.inPanel : styles.atEnd}>{form}</View>
      </Box>
    );
  }

  const waiting = typed !== searched || search.isFetching;
  const matches = search.data ?? [];
  const status = waiting
    ? t('book.searching')
    : search.isError
      ? t('book.searchFailed')
      : matches.length === 0
        ? t('book.notFound')
        : null;
  const other = (
    <Button
      kind="soft"
      label={t('book.byHand')}
      onPress={() => {
        setByHand(true);
        onOpen?.(true);
      }}
    />
  );
  const button = enough
    ? ({ icon: 'close', label: t('book.clear'), onPress: clear } as const)
    : ({ icon: 'find', label: t('book.find'), onPress: find } as const);
  return (
    <View style={styles.all}>
      <View style={styles.search}>
        <Field
          ref={field}
          aria-label={t('book.titleOrAuthor')}
          placeholder={t('book.titleOrAuthor')}
          autoFocus={!onSilk}
          autoCorrect={false}
          returnKeyType="search"
          maxLength={LONGEST_SEARCH}
          value={query}
          onChangeText={change}
          onSubmitEditing={find}
          style={[styles.field, onSilk && styles.onSilk]}
        />
        {onSilk ? <GlassButton {...button} iconOnly /> : <IconButton {...button} />}
      </View>
      <Expand
        open={enough}
        above={onSilk ? space.xl : 0}
        scroll={(content) => (
          <Box ref={books} onSilk={onSilk}>
            {content}
          </Box>
        )}
      >
        <View style={[styles.found, onSilk ? styles.inPanel : styles.onPage]}>
          {status !== null && (
            <Text role="status" color={theme.muted} style={styles.centred}>
              {status}
            </Text>
          )}
          {(waiting || matches.length > 0) && (
            <View style={wide ? styles.grid : styles.list}>
              {waiting && matches.length === 0
                ? Array.from(
                    { length: wide ? PLACES.wide : PLACES.phone },
                    (_, index) => <Place key={index} wide={wide} />,
                  )
                : matches.map((match) => (
                    <Match
                      key={match.catalogue_id ?? `${match.title} ${match.author}`}
                      match={match}
                      wide={wide}
                      adding={add.isPending && add.variables === match}
                      faded={waiting || (add.isPending && add.variables !== match)}
                      onChoose={() => choose(match)}
                    />
                  ))}
            </View>
          )}
          {add.isError && <Notice>{t('common.failed')}</Notice>}
          {other}
        </View>
      </Expand>
      {!onSilk && !enough && <View style={[styles.found, styles.onPage]}>{other}</View>}
    </View>
  );
}

type BoxProps = {
  ref?: Ref<ScrollViewInstance>;
  onSilk: boolean;
  style?: StyleProp<ViewStyle>;
  children: ReactNode;
};

/** The part that scrolls. On the silk it is a light panel, and only what is in it fades */
function Box({ ref, onSilk, style, children }: BoxProps) {
  const { theme } = useTheme();
  const wide = useIsWide();
  return (
    <View
      style={[
        styles.box,
        onSilk && [styles.panel, { backgroundColor: theme.background }],
        style,
      ]}
    >
      <FadingScroll
        ref={ref}
        fade={space.xl}
        bar={theme.muted}
        nestedScrollEnabled
        keyboardShouldPersistTaps="handled"
        // The keyboard of a phone covers books
        keyboardDismissMode={wide ? 'none' : 'on-drag'}
        style={styles.boxScroll}
      >
        {children}
      </FadingScroll>
    </View>
  );
}

const WIDTHS = { wide: 176, phone: 72 };
const widthOf = (wide: boolean) => (wide ? WIDTHS.wide : WIDTHS.phone);

type MatchProps = {
  match: BookMatch;
  wide: boolean;
  adding: boolean;
  faded: boolean;
  onChoose: () => void;
};

function Match({ match, wide, adding, faded, onChoose }: MatchProps) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <Pressable
      role="button"
      aria-label={match.author ? `${match.title}, ${match.author}` : match.title}
      aria-busy={adding}
      onPress={onChoose}
      style={({ pressed }) => [
        wide ? styles.card : [styles.row, { borderColor: theme.line }],
        faded && styles.faded,
        pressed && styles.pressed,
      ]}
    >
      <BookCover
        title={match.title}
        url={match.cover_url}
        width={widthOf(wide)}
        stand={wide ? 'bottom' : 'middle'}
      />
      <View style={styles.words}>
        <Text weight="semibold" numberOfLines={3} style={wide && styles.centred}>
          {match.title}
        </Text>
        <Text
          size="small"
          numberOfLines={2}
          color={adding ? theme.accent : theme.muted}
          style={wide && styles.centred}
        >
          {adding ? t('book.adding') : match.author}
        </Text>
      </View>
    </Pressable>
  );
}

/** The place of a book that is on its way */
function Place({ wide }: { wide: boolean }) {
  const { theme } = useTheme();
  const width = widthOf(wide);
  return (
    <View style={wide ? styles.card : [styles.row, { borderColor: theme.line }]}>
      <CoverSkeleton width={width} stand={wide ? 'bottom' : 'middle'} />
      <View style={[styles.words, wide ? { width } : styles.fill]}>
        <SkeletonLines lines={2} />
      </View>
    </View>
  );
}

type ByHandProps = {
  title: string;
  saving: boolean;
  failed: boolean;
  onSave: (match: BookMatch) => void;
  onBack: () => void;
};

function ByHand({ title: typed, saving, failed, onSave, onBack }: ByHandProps) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [title, setTitle] = useState(typed);
  const [author, setAuthor] = useState('');
  // Some people do not know the author
  const ready = title.trim() !== '';
  const save = () => {
    if (!ready) return;
    onSave({
      title: title.trim(),
      author: author.trim(),
      cover_url: null,
      catalogue_id: null,
    });
  };
  return (
    <View style={styles.content}>
      <Text size="small" weight="semibold" color={theme.muted}>
        {t('book.title')}
      </Text>
      <Field
        aria-label={t('book.title')}
        autoFocus
        value={title}
        maxLength={500}
        onChangeText={setTitle}
      />
      <Text size="small" weight="semibold" color={theme.muted}>
        {t('book.author')}
      </Text>
      <Field
        aria-label={t('book.author')}
        value={author}
        maxLength={500}
        onChangeText={setAuthor}
        onSubmitEditing={save}
      />
      <Button
        label={saving ? t('book.adding') : t('book.addThis')}
        disabled={saving || !ready}
        onPress={save}
      />
      <Button kind="plain" label={t('common.back')} disabled={saving} onPress={onBack} />
      {failed && <Notice>{t('common.failed')}</Notice>}
    </View>
  );
}

const styles = StyleSheet.create({
  all: { width: '100%', flexShrink: 1, minHeight: 0, alignItems: 'center' },
  content: { gap: space.lg },
  fill: { flex: 1 },
  centred: { textAlign: 'center' },
  search: {
    width: '100%',
    maxWidth: 640,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
  },
  field: { flex: 1 },
  onSilk: { backgroundColor: '#FFFFFF', color: '#2B1512', borderColor: '#FFFFFF' },
  found: { width: '100%', alignItems: 'center', gap: space.xl },
  box: { width: '100%', flexShrink: 1, minHeight: 0 },
  boxScroll: { flexGrow: 0 },
  panel: { borderRadius: radius.xl, overflow: 'hidden' },
  inPanel: { padding: space.xl },
  onPage: { paddingVertical: space.xl },
  atEnd: { paddingVertical: space.xl },
  narrow: { maxWidth: 560, alignSelf: 'center' },
  list: { width: '100%' },
  grid: {
    width: '100%',
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'center',
    gap: space.xl,
  },
  row: {
    paddingVertical: space.md,
    borderBottomWidth: 2,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.lg,
  },
  card: { width: WIDTHS.wide, alignItems: 'center', gap: space.md },
  words: { flexShrink: 1, gap: 2 },
  faded: { opacity: 0.4 },
  pressed: { opacity: 0.7 },
});
