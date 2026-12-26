import { StyleSheet, View } from 'react-native';

import { radius, space, useTheme } from '@/lib/theme';

import { Button } from './Button';
import { Text } from './Text';

type Props = { children: string; action?: { label: string; onPress: () => void } };

/** What went wrong or what to do first, in plain words, with one button */
export function Notice({ children, action }: Props) {
  const { theme } = useTheme();
  return (
    <View role="status" style={[styles.notice, { backgroundColor: theme.tint }]}>
      <Text>{children}</Text>
      {action && <Button label={action.label} onPress={action.onPress} />}
    </View>
  );
}

const styles = StyleSheet.create({
  notice: {
    padding: space.xl,
    borderRadius: radius.lg,
    gap: space.lg,
    alignItems: 'flex-start',
  },
});
