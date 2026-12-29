import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { IconButton } from '@/components/IconButton';
import { Notice } from '@/components/Notice';
import { PinSheet } from '@/components/PinSheet';
import { CornerRadiance } from '@/components/Radiance';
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
          {all.map((pin, index) => (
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
              <CornerRadiance turn={index} />
              <Text weight="medium" style={styles.phrase}>
                {pin.entryId ? pin.text : `“${pin.text}”`}
              </Text>
              {pin.book && (
                <View style={styles.source}>
                  <BookCover
                    title={pin.book.title}
                    url={books.find(({ id }) => id === pin.book?.id)?.cover_url ?? null}
                    width={34}
                    stand="middle"
                  />
                  <View style={styles.title}>
                    <Text size="small" weight="semibold" numberOfLines={2}>
                      {pin.book.title}
                    </Text>
                    <Text size="small" numberOfLines={1}>
                      {pin.book.author}
                    </Text>
                  </View>
                </View>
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
    padding: space.xl,
    borderWidth: 2,
    borderRadius: radius.xl,
    overflow: 'hidden',
    justifyContent: 'space-between',
    gap: space.xl,
  },
  phrase: { fontSize: 25, lineHeight: 36 },
  source: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  pressed: { opacity: 0.7 },
});
