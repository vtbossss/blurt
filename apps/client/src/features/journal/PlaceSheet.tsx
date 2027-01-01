import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import type { Book, Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { digitsOf, numberOf } from '@/lib/pages';
import { useSavePlace } from '@/lib/queries';
import { space, useTheme } from '@/lib/theme';

type Props = { book: Book; entry: Entry; onClose: () => void };

/** The page they are on, out of all pages of their copy. Show it only while someone edits */
export function PlaceSheet({ book, entry, onClose }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const save = useSavePlace();
  const [page, setPage] = useState(String(entry.page ?? ''));
  const [pages, setPages] = useState(String(book.pages ?? ''));
  // Our number of pages was too low for their copy. We ask for theirs once
  const [ask, setAsk] = useState(false);

  const at = numberOf(page);
  const all = numberOf(pages);
  const ready = at !== null && (pages === '' || all !== null) && !save.isPending;

  const submit = () => {
    if (!ready) return;
    save.mutate(
      { book, entry, page: at, pages: all },
      {
        onSuccess: (known) => {
          if (known !== null || all === null) return onClose();
          setPages('');
          setAsk(true);
        },
      },
    );
  };

  const number = {
    inputMode: 'numeric',
    enterKeyHint: 'done',
    maxLength: 5,
    onSubmitEditing: submit,
    style: styles.number,
  } as const;
  return (
    <Sheet title={t('place.title')} open onClose={onClose}>
      <View style={styles.row}>
        <View style={styles.half}>
          <Text size="small" weight="semibold" color={theme.muted}>
            {t('place.page')}
          </Text>
          <Field
            {...number}
            aria-label={t('place.page')}
            autoFocus
            value={page}
            onChangeText={(text) => setPage(digitsOf(text))}
          />
        </View>
        <View style={styles.half}>
          <Text size="small" weight="semibold" color={theme.muted}>
            {t('place.pages')}
          </Text>
          <Field
            {...number}
            aria-label={t('place.pages')}
            value={pages}
            onChangeText={(text) => setPages(digitsOf(text))}
          />
        </View>
      </View>
      {ask && <Text role="status">{t('place.ask')}</Text>}
      {save.isError && <Text role="alert">{t('common.failed')}</Text>}
      <Button saves label={t('common.save')} disabled={!ready} onPress={submit} />
      {(entry.page ?? entry.percent) != null && !ask && (
        <Button
          kind="plain"
          label={t('place.remove')}
          disabled={save.isPending}
          onPress={() =>
            save.mutate({ book, entry, page: null, pages: null }, { onSuccess: onClose })
          }
        />
      )}
    </Sheet>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'flex-end', gap: space.md },
  half: { flex: 1, minWidth: 0, gap: space.xs },
  number: { textAlign: 'center' },
});
