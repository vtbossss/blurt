import { Pressable, StyleSheet, type PressableProps } from 'react-native';

import { radius, tapTarget, useTheme } from '@/lib/theme';

import { Icon, type IconName } from './Icon';

type Props = Omit<PressableProps, 'children' | 'style'> & {
  icon: IconName;
  /** Read out by screen readers, because the button shows no words */
  label: string;
};

export function IconButton({ icon, label, ...rest }: Props) {
  const { theme } = useTheme();
  return (
    <Pressable
      role="button"
      aria-label={label}
      {...rest}
      style={({ pressed }) => [
        styles.button,
        { backgroundColor: theme.tint, opacity: pressed ? 0.7 : 1 },
      ]}
    >
      <Icon name={icon} color={theme.accent} size={22} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    width: tapTarget,
    height: tapTarget,
    borderRadius: radius.md,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
