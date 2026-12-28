import type { ReactNode } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { radius, space, tapTarget, useTheme } from '@/lib/theme';

import { Icon } from './Icon';
import { Text } from './Text';

type Props = {
  label: string;
  /** A second, smaller line */
  detail?: string;
  ticked: boolean;
  onChange: (ticked: boolean) => void;
  disabled?: boolean;
  /** Shown before the label */
  children?: ReactNode;
};

/** One thing to choose or not, apart from the others. For exactly one of many, use Option */
export function Tick({ label, detail, ticked, onChange, disabled, children }: Props) {
  const { theme } = useTheme();
  return (
    <Pressable
      role="checkbox"
      aria-checked={ticked}
      aria-disabled={disabled}
      aria-label={detail ? `${label}, ${detail}` : label}
      disabled={disabled}
      onPress={() => onChange(!ticked)}
      style={({ pressed }) => [styles.tick, pressed && styles.pressed]}
    >
      <View
        style={[
          styles.box,
          {
            borderColor: ticked ? theme.accent : theme.muted,
            backgroundColor: ticked ? theme.accent : theme.card,
          },
          disabled && styles.off,
        ]}
      >
        {ticked && <Icon name="check" color={theme.onAccent} size={16} strokeWidth={3} />}
      </View>
      {children}
      <View style={styles.words}>
        <Text color={disabled ? theme.muted : theme.ink}>{label}</Text>
        {detail && (
          <Text size="small" color={theme.muted}>
            {detail}
          </Text>
        )}
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  tick: {
    minHeight: tapTarget,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md,
  },
  box: {
    width: 26,
    height: 26,
    borderWidth: 2,
    borderRadius: radius.xs + 2,
    alignItems: 'center',
    justifyContent: 'center',
    flexShrink: 0,
  },
  off: { opacity: 0.5 },
  words: { flex: 1, minWidth: 0 },
  pressed: { opacity: 0.7 },
});
