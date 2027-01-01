import { useRef } from 'react';
import { Pressable, StyleSheet, type PressableProps } from 'react-native';

import { radius, space, tapTarget, useTheme } from '@/lib/theme';
import { saveKeys, useSaveKey } from '@/lib/useShortcut';

import { Icon, type IconName } from './Icon';
import { KeyHint } from './KeyHint';
import { Text } from './Text';

type Props = Omit<PressableProps, 'children' | 'style'> & {
  label: string;
  icon?: IconName;
  /** `solid` for the one main thing on a screen, `light` for one on silk or on soft light, the others for the rest */
  kind?: 'solid' | 'soft' | 'plain' | 'light';
  /** Cmd+Enter or Ctrl+Enter presses it too, while they type beside it */
  saves?: boolean;
  onPress?: () => void;
};

export function Button({
  label,
  icon,
  kind = 'solid',
  disabled,
  saves = false,
  onPress,
  ...rest
}: Props) {
  const { theme } = useTheme();
  const button = useRef(null);
  useSaveKey(button, saves && !disabled && onPress ? onPress : null);
  const look = {
    solid: { background: theme.accent, text: theme.onAccent },
    soft: { background: theme.tint, text: theme.accent },
    plain: { background: 'transparent', text: theme.accent },
    light: { background: '#FFFFFF', text: theme.silk[3] },
  }[kind];

  return (
    <Pressable
      ref={button}
      role="button"
      disabled={disabled}
      {...rest}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        {
          backgroundColor: look.background,
          opacity: disabled ? 0.5 : pressed ? 0.7 : 1,
        },
      ]}
    >
      {icon && <Icon name={icon} color={look.text} size={20} />}
      <Text weight="semibold" color={look.text} style={styles.label}>
        {label}
      </Text>
      {saves && <KeyHint keys={saveKeys} color={look.text} />}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  label: { flexShrink: 1 },
  button: {
    minHeight: tapTarget,
    maxWidth: '100%',
    paddingHorizontal: space.xl,
    paddingVertical: space.sm,
    borderRadius: radius.md,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.sm,
  },
});
