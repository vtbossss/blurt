import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { Notice } from '@/components/Notice';
import { Text } from '@/components/Text';
import { searchBooks } from '@/lib/api/books';
import type { BookMatch } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { useAddBook } from '@/lib/queries';
import { space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

const PAUSE_MS = 300;

/** The text, once someone stops typing for a moment */
function usePaused(text: string) {
  const [paused, setPaused] = useState(text);
  useEffect(() => {
    const timer = setTimeout(() => setPaused(text), PAUSE_MS);
    return () => clearTimeout(timer);
  }, [text]);
  return paused;
}

type Props = { initialQuery?: string; onAdded: () => void };

export function AddBook({ initialQuery = '', onAdded }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
  const [query, setQuery] = useState(initialQuery);
  const [byHand, setByHand] = useState(false);
  const paused = usePaused(query.trim());
  const search = useQuery({
    queryKey: ['book-search', paused],
    queryFn: () => searchBooks(paused),
    enabled: paused.length > 1,
    placeholderData: (before) => before,
  });
  const add = useAddBook();
  const choose = (match: BookMatch) => {
    if (!add.isPending) add.mutate(match, { onSuccess: onAdded });
  };

  if (byHand) {
    return <ByHand title={query.trim()} saving={add.isPending} onSave={choose} />;
  }

  const matches = paused.length > 1 ? (search.data ?? []) : [];
  const nothing = paused.length > 1 && search.isSuccess && matches.length === 0;
  return (
    <View style={styles.content}>
      <Field
        aria-label={t('book.titleOrAuthor')}
        placeholder={t('book.titleOrAuthor')}
        autoFocus
        autoCorrect={false}
        returnKeyType="search"
        value={query}
        onChangeText={setQuery}
      />
      {(nothing || search.isError) && (
        <Text role="status" color={theme.muted}>
          {search.isError ? t('book.searchFailed') : t('book.notFound')}
        </Text>
      )}
      <View style={wide ? styles.grid : styles.list}>
        {matches.map((match) => (
          <Pressable
            key={match.catalogue_id ?? `${match.title} ${match.author}`}
            role="button"
            aria-label={`${match.title}, ${match.author}`}
            onPress={() => choose(match)}
            style={({ pressed }) => [
              wide ? styles.card : [styles.row, { borderColor: theme.line }],
              pressed && styles.pressed,
            ]}
          >
            <BookCover
              title={match.title}
              url={match.cover_url}
              width={wide ? 150 : 48}
            />
            <View style={styles.words}>
              <Text weight="semibold">{match.title}</Text>
              <Text size="small" color={theme.muted}>
                {match.author}
              </Text>
            </View>
          </Pressable>
        ))}
      </View>
      {add.isError && <Notice>{t('common.failed')}</Notice>}
      <View style={wide && styles.start}>
        <Button kind="soft" label={t('book.byHand')} onPress={() => setByHand(true)} />
      </View>
    </View>
  );
}

type ByHandProps = {
  title: string;
  saving: boolean;
  onSave: (match: BookMatch) => void;
};

function ByHand({ title: typed, saving, onSave }: ByHandProps) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [title, setTitle] = useState(typed);
  const [author, setAuthor] = useState('');
  const save = () => {
    if (!title.trim()) return;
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
        onChangeText={setTitle}
      />
      <Text size="small" weight="semibold" color={theme.muted}>
        {t('book.author')}
      </Text>
      <Field
        aria-label={t('book.author')}
        value={author}
        onChangeText={setAuthor}
        onSubmitEditing={save}
      />
      <Button
        label={t('book.addThis')}
        disabled={saving || !title.trim()}
        onPress={save}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  content: { gap: space.lg },
  list: {},
  start: { alignItems: 'flex-start' },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: space.xl },
  row: {
    paddingVertical: space.md,
    borderBottomWidth: 2,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.lg,
  },
  card: { width: 160, gap: space.md },
  words: { flexShrink: 1, gap: 2 },
  pressed: { opacity: 0.7 },
});
