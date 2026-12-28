import type { ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';

import { radius, space, useTheme } from '@/lib/theme';

/** What someone said, on the silk */
export function WordsCard({ children }: { children: ReactNode }) {
  const { theme } = useTheme();
  return (
    <View style={[styles.card, { backgroundColor: theme.background }]}>{children}</View>
  );
}

const styles = StyleSheet.create({
  card: {
    width: '100%',
    maxWidth: 560,
    padding: space.xl,
    borderRadius: radius.xl,
    gap: space.lg,
  },
});
