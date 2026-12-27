import { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { radius, space, useTheme } from '@/lib/theme';

import { Skeleton, SkeletonLines } from './Skeleton';
import { Text } from './Text';

/** Most screens open at once. A page that comes and goes in a blink is worse than none */
const WAIT_MS = 400;

/** The shape of a page with a book on it, and a word on what is on its way */
export function Loading({ children }: { children: string }) {
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), WAIT_MS);
    return () => clearTimeout(timer);
  }, []);

  return (
    <View
      style={[
        styles.screen,
        { backgroundColor: theme.background, paddingTop: insets.top + space.xl },
      ]}
    >
      {slow && (
        <View style={styles.page}>
          <View style={styles.book}>
            <Skeleton width={76} height={104} corner={radius.xs} />
            <View style={styles.words}>
              <SkeletonLines lines={2} height={20} />
            </View>
          </View>
          <Skeleton width="100%" height={84} corner={radius.lg} />
          <Skeleton width="100%" height={150} corner={radius.lg} />
          <Text role="status" color={theme.muted} style={styles.centred}>
            {children}
          </Text>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, alignItems: 'center', padding: space.xl },
  page: { width: '100%', maxWidth: 760, gap: space.xl },
  book: { flexDirection: 'row', alignItems: 'center', gap: space.lg },
  words: { flex: 1 },
  centred: { textAlign: 'center' },
});
