import type { ReactNode } from 'react';
import { Pressable, StyleSheet, type PressableProps } from 'react-native';

import { squareCorner } from '@/lib/theme';

type Props = Omit<PressableProps, 'children' | 'style'> & {
  label: string;
  size: number;
  children: ReactNode;
};

/** The one big white button on the silk: talk, stop, play */
export function RoundButton({ label, size, children, ...rest }: Props) {
  return (
    <Pressable
      role="button"
      aria-label={label}
      {...rest}
      style={({ pressed }) => [
        styles.button,
        { width: size, height: size, borderRadius: squareCorner(size) },
        pressed && styles.pressed,
        rest.disabled && styles.waiting,
      ]}
    >
      {children}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: { backgroundColor: '#FFFFFF', alignItems: 'center', justifyContent: 'center' },
  pressed: { opacity: 0.8 },
  waiting: { opacity: 0.5 },
});
