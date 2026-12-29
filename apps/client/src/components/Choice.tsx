import type { ReactNode } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { radius, space, tapTarget, useTheme } from '@/lib/theme';

import { Text } from './Text';

type RowProps = { label: string; children: ReactNode };

/** Short options side by side, where at most one is chosen. For longer ones, see Option */
export function ChoiceRow({ label, children }: RowProps) {
  return (
    <View role="radiogroup" aria-label={label} style={styles.row}>
      {children}
    </View>
  );
}

type Props = { label: string; chosen: boolean; onChoose: () => void };

export function Choice({ label, chosen, onChoose }: Props) {
  const { theme } = useTheme();
  return (
    <Pressable
      role="radio"
      aria-checked={chosen}
      onPress={onChoose}
      style={[
        styles.choice,
        {
          borderColor: chosen ? theme.accent : theme.line,
          backgroundColor: chosen ? theme.tint : theme.card,
        },
      ]}
    >
      <Text weight="semibold" color={chosen ? theme.accent : theme.ink}>
        {label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
  choice: {
    minHeight: tapTarget,
    // A long book title wraps, and does not run off a phone
    maxWidth: '100%',
    paddingHorizontal: space.lg,
    paddingVertical: space.xs,
    borderWidth: 2,
    borderRadius: radius.md,
    justifyContent: 'center',
  },
});
