import { StyleSheet, View } from 'react-native';

import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { useTheme } from '@/lib/theme';

const HEIGHT = 4;

type Props = { book: Book; width: number };

/** How far they are in a book. No number, because this is not a score. Nothing until they said it */
export function ProgressLine({ book, width }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  // A copy from an older version of the app has no percent at all
  if (book.percent == null) return null;
  return (
    <View
      role="progressbar"
      aria-label={t('place.far', { percent: book.percent })}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={book.percent}
      style={[styles.line, { width, backgroundColor: theme.line }]}
    >
      <View
        style={[
          styles.read,
          { width: `${book.percent}%`, backgroundColor: theme.accent },
        ]}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  line: { height: HEIGHT, borderRadius: HEIGHT / 2, overflow: 'hidden' },
  read: { height: HEIGHT, minWidth: HEIGHT, borderRadius: HEIGHT / 2 },
});
