import { Pressable, StyleSheet, type PressableProps } from 'react-native';

import { radius, space, tapTarget } from '@/lib/theme';

import { Icon, type IconName } from './Icon';
import { Text } from './Text';

type Props = Omit<PressableProps, 'children' | 'style'> & {
  label: string;
  icon?: IconName;
  /** Shows only the icon. The label is still read out by screen readers */
  iconOnly?: boolean;
};

/** A quiet button on top of the silk */
export function GlassButton({ label, icon, iconOnly = false, ...rest }: Props) {
  return (
    <Pressable
      role="button"
      aria-label={label}
      {...rest}
      style={({ pressed }) => [
        styles.button,
        iconOnly && styles.square,
        pressed && styles.pressed,
      ]}
    >
      {icon && <Icon name={icon} color="#FFFFFF" size={20} />}
      {!iconOnly && (
        <Text weight="semibold" color="#FFFFFF" style={styles.label}>
          {label}
        </Text>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: tapTarget,
    maxWidth: '100%',
    paddingHorizontal: space.lg,
    paddingVertical: space.xs,
    borderRadius: radius.md,
    backgroundColor: 'rgba(0, 0, 0, 0.34)',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.sm,
  },
  square: { width: tapTarget, paddingHorizontal: 0 },
  pressed: { opacity: 0.7 },
  label: { flexShrink: 1 },
});
