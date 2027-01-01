import { useEffect, useRef, useState } from 'react';
import { Platform, StyleSheet, type TextInputInstance } from 'react-native';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { Text } from '@/components/Text';
import { MAX_TYPED } from '@/lib/api/entries';
import type { Book } from '@/lib/api/types';
import { drafts, setDraft } from '@/lib/drafts';
import { useTranslation } from '@/lib/i18n';
import { nothingSaidYet } from '@/lib/journal';
import { say } from '@/lib/outbox';
import { usePersisted } from '@/lib/persisted';
import { useTheme } from '@/lib/theme';

/** Show how much room is left only when it matters */
const NEARLY_FULL = MAX_TYPED - 300;

type Props = {
  book: Book;
  /** The words are safe and on their way */
  onSaid: (text: string) => void;
  height: number;
  onSilk?: boolean;
  /** The words begin a new session */
  newSession?: boolean;
};

/** The place to type, and Save. Unfinished words stay on the device */
export function TypeFields(props: Props) {
  const { book, onSaid, height, onSilk = false, newSession } = props;
  const { t } = useTranslation();
  const { theme } = useTheme();
  const text = usePersisted(drafts)[book.id] ?? '';
  const [saving, setSaving] = useState(false);

  // A browser that focuses a field also scrolls to it, and that jumps while the page moves
  const field = useRef<TextInputInstance>(null);
  useEffect(() => {
    if (Platform.OS === 'web')
      (field.current as unknown as HTMLElement | null)?.focus({ preventScroll: true });
  }, []);

  const save = async () => {
    setSaving(true);
    await say({ text: text.trim(), book_id: book.id }, { newSession });
    void setDraft(book.id, '');
    onSaid(text.trim());
  };

  return (
    <>
      <Field
        aria-label={t('talk.question')}
        // On silk, the same words are already above the field
        placeholder={onSilk && nothingSaidYet(book) ? undefined : t('talk.example')}
        ref={field}
        autoFocus={Platform.OS !== 'web'}
        multiline
        maxLength={MAX_TYPED}
        value={text}
        onChangeText={(value) => void setDraft(book.id, value)}
        style={[styles.field, { height }, onSilk && styles.glass]}
        {...(onSilk && { placeholderTextColor: 'rgba(255, 255, 255, 0.8)' })}
      />
      {text.length >= NEARLY_FULL && (
        <Text size="small" color={onSilk ? '#FFFFFF' : theme.muted} style={styles.count}>
          {`${text.length} / ${MAX_TYPED}`}
        </Text>
      )}
      <Button
        kind={onSilk ? 'light' : 'solid'}
        saves
        label={t('common.save')}
        disabled={saving || text.trim() === ''}
        onPress={() => void save()}
      />
    </>
  );
}

const styles = StyleSheet.create({
  field: { textAlignVertical: 'top' },
  glass: {
    color: '#FFFFFF',
    backgroundColor: 'rgba(0, 0, 0, 0.34)',
    borderColor: 'rgba(255, 255, 255, 0.35)',
  },
  count: { textAlign: 'right' },
});
