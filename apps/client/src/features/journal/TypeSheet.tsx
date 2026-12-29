import { useState } from 'react';
import { StyleSheet } from 'react-native';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { MAX_TYPED } from '@/lib/api/entries';
import type { Book } from '@/lib/api/types';
import { drafts, setDraft } from '@/lib/drafts';
import { useTranslation } from '@/lib/i18n';
import { say } from '@/lib/outbox';
import { usePersisted } from '@/lib/persisted';
import { useTheme } from '@/lib/theme';

/** Show how much room is left only when it matters */
const NEARLY_FULL = MAX_TYPED - 300;

type Props = {
  book: Book;
  onClose: () => void;
  /** The words are safe and on their way */
  onSaid: () => void;
};

/** For people who cannot talk now. Show it only while someone types */
export function TypeSheet({ book, onClose, onSaid }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const text = usePersisted(drafts)[book.id] ?? '';
  const [saving, setSaving] = useState(false);

  const save = async () => {
    setSaving(true);
    await say({ text: text.trim(), book_id: book.id });
    void setDraft(book.id, '');
    onClose();
    onSaid();
  };

  return (
    <Sheet title={t('talk.question')} open onClose={onClose}>
      <Text size="small" weight="semibold" color={theme.muted} numberOfLines={1}>
        {book.title}
      </Text>
      <Field
        aria-label={t('talk.question')}
        placeholder={t('talk.example')}
        autoFocus
        multiline
        maxLength={MAX_TYPED}
        value={text}
        onChangeText={(value) => void setDraft(book.id, value)}
        style={styles.field}
      />
      {text.length >= NEARLY_FULL && (
        <Text size="small" color={theme.muted} style={styles.count}>
          {`${text.length} / ${MAX_TYPED}`}
        </Text>
      )}
      <Button
        label={t('common.save')}
        disabled={saving || text.trim() === ''}
        onPress={() => void save()}
      />
    </Sheet>
  );
}

const styles = StyleSheet.create({
  field: { height: 180, textAlignVertical: 'top' },
  count: { textAlign: 'right' },
});
