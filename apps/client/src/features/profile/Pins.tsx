import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { IconButton } from '@/components/IconButton';
import { Notice } from '@/components/Notice';
import { PinSheet } from '@/components/PinSheet';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { pins, type Pin } from '@/lib/pins';
import { radius, space, useTheme } from '@/lib/theme';

/** The phrases that they never want to lose. A tap changes one or takes it down */
export function Pins({ books }: { books: Book[] }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const all = usePersisted(pins);
  const [open, setOpen] = useState<Pin | 'new' | null>(null);
  const add = () => setOpen('new');

  return (
    <>
      <View style={styles.header}>
        <Text role="heading" size="heading" weight="medium" style={styles.title}>
          {t('profile.pins')}
        </Text>
        {all.length > 0 && (
          <IconButton icon="plus" label={t('profile.addPin')} onPress={add} />
        )}
      </View>
      {all.length === 0 ? (
        <Notice action={{ label: t('profile.addPin'), onPress: add }}>
          {t('profile.noPins')}
        </Notice>
      ) : (
        <View style={styles.pins}>
          {all.map((pin) => (
            <Pressable
              key={pin.id}
              role="button"
              onPress={() => setOpen(pin)}
              style={({ pressed }) => [
                styles.pin,
                { backgroundColor: theme.card, borderColor: theme.line },
                pressed && styles.pressed,
              ]}
            >
              <Text size="heading" weight="medium">
                {pin.entryId ? pin.text : `“${pin.text}”`}
              </Text>
              {pin.book && (
                <Text size="small" color={theme.muted}>
                  {`${pin.book.title}, ${pin.book.author}`}
                </Text>
              )}
            </Pressable>
          ))}
        </View>
      )}
      {open && (
        <PinSheet
          pin={open === 'new' ? undefined : open}
          books={books}
          onClose={() => setOpen(null)}
        />
      )}
    </>
  );
}

const styles = StyleSheet.create({
  header: { minHeight: 48, flexDirection: 'row', alignItems: 'center', gap: space.md },
  title: { flex: 1 },
  pins: { flexDirection: 'row', flexWrap: 'wrap', gap: space.md },
  pin: {
    // Two in a row when there is room
    flexGrow: 1,
    flexBasis: 280,
    maxWidth: '100%',
    padding: space.lg,
    borderWidth: 2,
    borderRadius: radius.lg,
    justifyContent: 'space-between',
    gap: space.md,
  },
  pressed: { opacity: 0.7 },
});
