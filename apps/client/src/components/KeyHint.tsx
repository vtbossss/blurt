import { StyleSheet, View } from 'react-native';

import { radius, space } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';
import { hasKeys } from '@/lib/useShortcut';

import { Text } from './Text';

/** The key that does the same as the button beside it. Only on a wide screen with a mouse */
export function KeyHint({ keys, color }: { keys: string | null; color: string }) {
  const wide = useIsWide();
  if (!keys || !hasKeys || !wide) return null;
  return (
    <View style={[styles.key, { borderColor: color }]} aria-hidden>
      <Text size="small" weight="semibold" color={color}>
        {keys}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  key: {
    borderWidth: 1.5,
    borderRadius: radius.sm,
    paddingHorizontal: space.sm,
    opacity: 0.8,
  },
});
