import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { BookCover } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { Option, OptionGroup } from '@/components/Option';
import { Text } from '@/components/Text';
import { MIN_SEARCH_LETTERS, searchBooks } from '@/lib/api/books';
import type { BookMatch } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { useTheme } from '@/lib/theme';
import { useSearchText } from '@/lib/useSearchText';

const MOST = 5;

/** Finds a book that is not on their shelf. It does not go onto the shelf */
export function PickBook({ onPick }: { onPick: (book: BookMatch) => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [query, setQuery] = useState('');
  const typed = query.trim();
  const [searched, searchNow] = useSearchText(typed);
  const enough = searched.length >= MIN_SEARCH_LETTERS;
  const search = useQuery({
    queryKey: ['book-search', searched],
    queryFn: ({ signal }) => searchBooks(searched, signal),
    enabled: enough,
    placeholderData: (before) => before,
  });
  const matches = enough ? (search.data ?? []) : [];
  const status = search.isFetching
    ? t('book.searching')
    : search.isError
      ? t('book.searchFailed')
      : matches.length === 0
        ? t('book.notFound')
        : null;
  return (
    <>
      <Field
        aria-label={t('book.titleOrAuthor')}
        placeholder={t('book.titleOrAuthor')}
        autoFocus
        autoCorrect={false}
        returnKeyType="search"
        maxLength={200}
        value={query}
        onChangeText={setQuery}
        onSubmitEditing={searchNow}
      />
      {enough && status !== null && (
        <Text role="status" size="small" color={theme.muted}>
          {status}
        </Text>
      )}
      <OptionGroup label={t('circle.whichBook')}>
        {matches.slice(0, MOST).map((match) => (
          <Option
            key={match.catalogue_id ?? `${match.title} ${match.author}`}
            label={match.title}
            detail={match.author}
            chosen={false}
            onChoose={() => onPick(match)}
          >
            <BookCover title={match.title} url={match.cover_url} width={32} />
          </Option>
        ))}
      </OptionGroup>
      {enough && !search.isFetching && (
        <Button
          kind="plain"
          label={t('book.byHand')}
          onPress={() =>
            onPick({ title: typed, author: '', cover_url: null, catalogue_id: null })
          }
        />
      )}
    </>
  );
}
