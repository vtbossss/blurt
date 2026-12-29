import { Children, type ReactNode } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { radius, space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { Icon } from './Icon';
import { Text } from './Text';

type GroupProps = {
  label: string;
  /** Two beside each other when there is room. For many short options */
  grid?: boolean;
  children: ReactNode;
};

/** Holds options where exactly one is chosen */
export function OptionGroup({ label, grid = false, children }: GroupProps) {
  const wide = useIsWide();
  return (
    <View
      role="radiogroup"
      aria-label={label}
      style={[styles.group, grid && wide && styles.grid]}
    >
      {grid && wide
        ? Children.map(children, (option) => <View style={styles.cell}>{option}</View>)
        : children}
    </View>
  );
}

type Props = {
  label: string;
  /** A second, smaller line */
  detail?: string;
  chosen: boolean;
  onChoose: () => void;
  /** Shown before the label */
  children?: ReactNode;
};

export function Option({ label, detail, chosen, onChoose, children }: Props) {
  const { theme } = useTheme();
  return (
    <Pressable
      role="radio"
      aria-checked={chosen}
      aria-label={detail ? `${label}, ${detail}` : label}
      onPress={onChoose}
      style={[
        styles.option,
        { backgroundColor: theme.card, borderColor: chosen ? theme.accent : theme.line },
      ]}
    >
      {children}
      <View style={styles.words}>
        <Text weight="semibold">{label}</Text>
        {detail !== undefined && detail !== '' && (
          <Text size="small" color={theme.muted}>
            {detail}
          </Text>
        )}
      </View>
      {chosen && <Icon name="check" color={theme.accent} strokeWidth={3} />}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  group: { gap: space.md },
  grid: { flexDirection: 'row', flexWrap: 'wrap' },
  // Less than half, for the gap. The most is half, so a last one alone is as wide as the others
  cell: { flexGrow: 1, flexBasis: '45%', maxWidth: '49%' },
  option: {
    // In a grid, as high as the one beside it
    flexGrow: 1,
    minHeight: 60,
    paddingHorizontal: space.lg,
    paddingVertical: space.sm,
    borderWidth: 2,
    borderRadius: radius.md,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md,
  },
  words: { flex: 1 },
});
