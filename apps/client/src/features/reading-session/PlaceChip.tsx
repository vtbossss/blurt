import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { IconButton } from '@/components/IconButton';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { chapterLabel, setPlace, stillThere, usePlace } from '@/lib/place';
import { space } from '@/lib/theme';

/** The chapter they are on. Asks once in each session, with one tap to say yes */
export function PlaceChip({ book }: { book: Book }) {
  const { t } = useTranslation();
  const { chapter, ask } = usePlace(book);
  const [open, setOpen] = useState(false);
  const label = chapterLabel(chapter);

  return (
    <View style={styles.row}>
      <Button
        kind="soft"
        label={label ? (ask ? stillThere(chapter) : label) : t('place.which')}
        onPress={() => setOpen(true)}
      />
      {label !== '' && ask && (
        <IconButton
          icon="check"
          label={t('place.yes', { place: label })}
          onPress={() => setPlace(book.id, chapter)}
        />
      )}
      {open && (
        <PlaceSheet
          chapter={chapter}
          onClose={() => setOpen(false)}
          onSave={(value) => {
            setPlace(book.id, value);
            setOpen(false);
          }}
        />
      )}
    </View>
  );
}

type SheetProps = {
  chapter: string;
  onClose: () => void;
  onSave: (chapter: string) => void;
};

function PlaceSheet({ chapter, onClose, onSave }: SheetProps) {
  const { t } = useTranslation();
  const [value, setValue] = useState(chapter || '1');
  const number = /^\d+$/.test(value.trim()) ? Number(value) : null;
  return (
    <Sheet title={t('place.where')} open onClose={onClose}>
      <View style={styles.steps}>
        <IconButton
          icon="minus"
          label={t('place.back')}
          disabled={number === null || number <= 1}
          onPress={() => setValue(String((number ?? 2) - 1))}
        />
        <Field
          aria-label={t('place.label')}
          value={value}
          maxLength={100}
          onChangeText={setValue}
          onSubmitEditing={() => onSave(value)}
          selectTextOnFocus
          style={styles.field}
        />
        <IconButton
          icon="plus"
          label={t('place.next')}
          disabled={number === null}
          onPress={() => setValue(String((number ?? 0) + 1))}
        />
      </View>
      <Text size="small">{t('place.hint')}</Text>
      <Button label={t('common.save')} onPress={() => onSave(value)} />
    </Sheet>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: space.sm },
  steps: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  field: { flex: 1, textAlign: 'center' },
});
