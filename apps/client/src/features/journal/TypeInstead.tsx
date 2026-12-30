import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Expand } from '@/components/Expand';
import { Icon } from '@/components/Icon';
import { IconButton } from '@/components/IconButton';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { space, tapTarget, useTheme } from '@/lib/theme';

import { TypeFields } from './TypeFields';
import { TypeSheet } from './TypeSheet';

const FIELD = 112;
/** The field, Save and the space around them */
const UNFOLDED = FIELD + space.sm + tapTarget + space.xs;

type Props = {
  book: Book;
  /**
   * `here` unfolds a place to type below itself, and nothing above it moves. `sheet` opens one on top, for pages where the
   * keyboard would cover it. `icon` does the same from a small button
   */
  kind: 'here' | 'sheet' | 'icon';
  onSaid: (text: string) => void;
  /** Tells when someone starts and stops typing */
  onOpen?: (open: boolean) => void;
  onSilk?: boolean;
  /** The words begin a new session */
  newSession?: boolean;
};

/** A quiet way to type. Talking stays the main way, so this never looks like a second button */
export function TypeInstead(props: Props) {
  const { book, kind, onSaid, onOpen, onSilk = false, newSession } = props;
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [open, setOpen] = useState(false);
  const change = (next: boolean) => {
    setOpen(next);
    onOpen?.(next);
  };
  const said = (text: string) => {
    change(false);
    onSaid(text);
  };
  const sheet = open && (
    <TypeSheet
      book={book}
      newSession={newSession}
      onClose={() => change(false)}
      onSaid={onSaid}
    />
  );
  const label = t('talk.typeInstead');
  const color = onSilk ? '#FFFFFF' : theme.muted;

  if (kind === 'icon') {
    return (
      <>
        <IconButton icon="keyboard" label={label} onPress={() => change(true)} />
        {sheet}
      </>
    );
  }
  const here = kind === 'here';
  return (
    <View style={[styles.all, here && onSilk && styles.below]}>
      <Pressable
        role="button"
        aria-expanded={here ? open : undefined}
        onPress={() => change(!open)}
        style={({ pressed }) => [styles.line, pressed && styles.pressed]}
      >
        <Icon name="keyboard" size={18} color={color} />
        <Text size="small" weight="semibold" color={color}>
          {label}
        </Text>
        {here && (
          <View style={open && styles.up}>
            <Icon name="down" size={16} color={color} />
          </View>
        )}
      </Pressable>
      {here ? (
        <Expand open={open}>
          <View style={styles.fields}>
            <TypeFields
              book={book}
              newSession={newSession}
              height={FIELD}
              onSilk={onSilk}
              onSaid={said}
            />
          </View>
        </Expand>
      ) : (
        sheet
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  all: { width: '100%', maxWidth: 480, alignSelf: 'center' },
  // The room for typing is kept free from the start, so the mic stays where it is
  below: { flexGrow: 1, flexBasis: 0, minHeight: tapTarget + UNFOLDED },
  up: { transform: [{ rotate: '180deg' }] },
  line: {
    minHeight: tapTarget,
    paddingHorizontal: space.lg,
    alignSelf: 'center',
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
  },
  fields: { gap: space.sm },
  pressed: { opacity: 0.7 },
});
