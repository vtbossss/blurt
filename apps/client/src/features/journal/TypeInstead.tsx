import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Icon } from '@/components/Icon';
import { IconButton } from '@/components/IconButton';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { space, tapTarget, useTheme } from '@/lib/theme';

import { TypeSheet } from './TypeSheet';

type Props = {
  book: Book;
  /** `ask` says when typing is a good idea, `link` is only the words, `icon` only a keyboard */
  kind: 'ask' | 'link' | 'icon';
  onSaid: () => void;
  /** Tells when someone starts and stops typing */
  onOpen?: (open: boolean) => void;
  onSilk?: boolean;
};

/** A quiet way to type. Talking stays the main way, so this never looks like a second button */
export function TypeInstead({ book, kind, onSaid, onOpen, onSilk = false }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [open, setOpen] = useState(false);
  const change = (next: boolean) => {
    setOpen(next);
    onOpen?.(next);
  };
  const label = t('talk.typeInstead');
  const color = onSilk ? '#FFFFFF' : theme.muted;

  return (
    <>
      {kind === 'icon' ? (
        <IconButton icon="keyboard" label={label} onPress={() => change(true)} />
      ) : (
        <Pressable
          role="button"
          aria-label={label}
          onPress={() => change(true)}
          style={({ pressed }) => [styles.line, pressed && styles.pressed]}
        >
          {kind === 'ask' && (
            <Text size="small" color={color} style={styles.words}>
              {t('talk.notNow')}
            </Text>
          )}
          <View style={styles.type}>
            {kind === 'link' && <Icon name="keyboard" size={18} color={color} />}
            <Text
              size="small"
              weight="semibold"
              color={color}
              style={[styles.words, kind === 'ask' && styles.underlined]}
            >
              {label}
            </Text>
          </View>
        </Pressable>
      )}
      {open && <TypeSheet book={book} onClose={() => change(false)} onSaid={onSaid} />}
    </>
  );
}

const styles = StyleSheet.create({
  line: {
    minHeight: tapTarget,
    alignSelf: 'center',
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    alignContent: 'center',
    justifyContent: 'center',
    columnGap: space.xs,
  },
  type: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  words: { textAlign: 'center' },
  underlined: { textDecorationLine: 'underline' },
  pressed: { opacity: 0.7 },
});
