import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Expand } from '@/components/Expand';
import { GlassButton } from '@/components/GlassButton';
import { Icon } from '@/components/Icon';
import { IconButton } from '@/components/IconButton';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { space, tapTarget, useTheme } from '@/lib/theme';

import { TypeFields } from './TypeFields';
import { TypeSheet } from './TypeSheet';

type Props = {
  book: Book;
  /**
   * `here` turns into a place to type on the page. `sheet` opens one on top, for pages where the
   * keyboard would cover it. `icon` does the same from a small button
   */
  kind: 'here' | 'sheet' | 'icon';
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
  const said = () => {
    change(false);
    onSaid();
  };
  const label = t('talk.typeInstead');
  const color = onSilk ? '#FFFFFF' : theme.muted;

  if (kind === 'icon') {
    return (
      <>
        <IconButton icon="keyboard" label={label} onPress={() => change(true)} />
        {open && <TypeSheet book={book} onClose={() => change(false)} onSaid={onSaid} />}
      </>
    );
  }
  const here = kind === 'here';
  const close = { label: t('common.close'), onPress: () => change(false) };
  return (
    <View style={styles.all}>
      {!(here && open) && (
        <Pressable
          role="button"
          onPress={() => change(true)}
          style={({ pressed }) => [styles.line, pressed && styles.pressed]}
        >
          <Icon name="keyboard" size={18} color={color} />
          <Text size="small" weight="semibold" color={color}>
            {label}
          </Text>
        </Pressable>
      )}
      {here ? (
        <Expand open={open}>
          <View style={styles.fields}>
            <TypeFields book={book} height={112} onSilk={onSilk} onSaid={said}>
              {onSilk ? <GlassButton {...close} /> : <Button kind="soft" {...close} />}
            </TypeFields>
          </View>
        </Expand>
      ) : (
        open && <TypeSheet book={book} onClose={() => change(false)} onSaid={onSaid} />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  all: { width: '100%', maxWidth: 480, alignSelf: 'center' },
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
