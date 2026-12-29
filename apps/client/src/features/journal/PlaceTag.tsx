import { useState } from 'react';
import { Pressable, StyleSheet } from 'react-native';

import { Text } from '@/components/Text';
import { isSampleEntry } from '@/lib/api/sample';
import type { Book, Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { space, useTheme } from '@/lib/theme';

import { PlaceSheet } from './PlaceSheet';

type Props = { book: Book; entry: Entry };

/**
 * How far they were: "p. 120", "50%", or "+ page". It never asks. Someone who says a page out loud
 * finds it filled in already
 */
export function PlaceTag({ book, entry }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [open, setOpen] = useState(false);
  // The ready-made entries are only on this device, and nobody read those pages
  if (isSampleEntry(entry.id)) return null;

  const place =
    entry.page != null
      ? t('place.at', { page: entry.page })
      : entry.percent != null
        ? `${entry.percent}%`
        : null;
  return (
    <>
      <Pressable
        role="button"
        aria-label={place ? `${t('place.title')}: ${place}` : t('place.add')}
        hitSlop={12}
        onPress={() => setOpen(true)}
        style={({ pressed }) => [styles.tag, pressed && styles.pressed]}
      >
        <Text size="small" weight="semibold" color={theme.onAccent}>
          {place ?? t('place.add')}
        </Text>
      </Pressable>
      {open && <PlaceSheet book={book} entry={entry} onClose={() => setOpen(false)} />}
    </>
  );
}

const styles = StyleSheet.create({
  tag: { flexShrink: 1, paddingHorizontal: space.xs },
  pressed: { opacity: 0.7 },
});
