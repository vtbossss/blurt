import { Pressable, StyleSheet, type PressableProps } from 'react-native';

import { radius, space, tapTarget, useTheme } from '@/lib/theme';

import { Icon, type IconName } from './Icon';
import { Text } from './Text';

type Props = Omit<PressableProps, 'children' | 'style'> & {
  label: string;
  icon?: IconName;
  /** `solid` for the one main thing on a screen, `soft` and `plain` for the rest */
  kind?: 'solid' | 'soft' | 'plain';
};

export function Button({ label, icon, kind = 'solid', disabled, ...rest }: Props) {
  const { theme } = useTheme();
  const look = {
    solid: { background: theme.accent, text: theme.onAccent, edge: theme.edge },
    soft: { background: theme.tint, text: theme.accent, edge: theme.line },
    plain: { background: 'transparent', text: theme.accent, edge: null },
  }[kind];

  return (
    <Pressable
      role="button"
      disabled={disabled}
      {...rest}
      style={({ pressed }) => [
        styles.button,
        {
          backgroundColor: look.background,
          boxShadow: look.edge && !pressed ? `0px 4px 0px ${look.edge}` : undefined,
          transform: [{ translateY: look.edge && pressed ? 4 : 0 }],
          opacity: disabled ? 0.5 : 1,
        },
      ]}
    >
      {icon && <Icon name={icon} color={look.text} size={20} />}
      <Text weight="semibold" color={look.text}>
        {label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: tapTarget,
    paddingHorizontal: space.xl,
    paddingVertical: space.sm,
    borderRadius: radius.md,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.sm,
  },
});
