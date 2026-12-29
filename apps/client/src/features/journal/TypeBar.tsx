import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Icon } from '@/components/Icon';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { drafts } from '@/lib/drafts';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { radius, space, useTheme } from '@/lib/theme';

import { TypeSheet } from './TypeSheet';

type Props = {
  book: Book;
  onSaid: () => void;
  /** Tells when someone starts and stops typing */
  onOpen?: (open: boolean) => void;
  /** Says above the bar when typing is a good idea */
  ask?: boolean;
  onSilk?: boolean;
};

/** Looks like a place to type, and opens one with more room. Talking stays the main way */
export function TypeBar({ book, onSaid, onOpen, ask = false, onSilk = false }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [open, setOpen] = useState(false);
  const draft = usePersisted(drafts)[book.id];
  const change = (next: boolean) => {
    setOpen(next);
    onOpen?.(next);
  };
  const color = onSilk ? '#FFFFFF' : theme.muted;

  return (
    <View style={[styles.all, ask && styles.narrow]}>
      {ask && (
        <Text size="small" color={color} style={styles.ask}>
          {t('talk.notNow')}
        </Text>
      )}
      <Pressable
        role="button"
        aria-label={t('talk.typeInstead')}
        onPress={() => change(true)}
        style={({ pressed }) => [
          styles.bar,
          onSilk
            ? styles.glass
            : { backgroundColor: theme.card, borderColor: theme.line },
          pressed && styles.pressed,
        ]}
      >
        <Icon name="keyboard" size={20} color={color} />
        <Text color={color} numberOfLines={1} style={styles.words}>
          {draft?.trim() || t('talk.typeInstead')}
        </Text>
      </Pressable>
      {open && <TypeSheet book={book} onClose={() => change(false)} onSaid={onSaid} />}
    </View>
  );
}

const styles = StyleSheet.create({
  all: { width: '100%', gap: space.sm },
  // Under the mic, it must not look like the main thing
  narrow: { maxWidth: 440, alignSelf: 'center' },
  ask: { textAlign: 'center' },
  bar: {
    minHeight: 54,
    paddingHorizontal: space.lg,
    borderWidth: 2,
    borderRadius: radius.md,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md,
  },
  glass: {
    backgroundColor: 'rgba(0, 0, 0, 0.34)',
    borderColor: 'rgba(255, 255, 255, 0.35)',
  },
  words: { flex: 1 },
  pressed: { opacity: 0.7 },
});
