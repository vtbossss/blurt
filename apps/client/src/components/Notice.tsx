import { StyleSheet, View } from 'react-native';

import { radius, space, useTheme } from '@/lib/theme';

import { Button } from './Button';
import { Text } from './Text';

type Action = { label: string; onPress: () => void };
type Props = { children: string; action?: Action; other?: Action };

/** What went wrong or what to do first, in plain words, with one main button */
export function Notice({ children, action, other }: Props) {
  const { theme } = useTheme();
  return (
    <View role="status" style={[styles.notice, { backgroundColor: theme.tint }]}>
      <Text>{children}</Text>
      {(action || other) && (
        <View style={styles.buttons}>
          {action && <Button label={action.label} onPress={action.onPress} />}
          {other && <Button kind="soft" label={other.label} onPress={other.onPress} />}
        </View>
      )}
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
  buttons: { flexDirection: 'row', flexWrap: 'wrap', gap: space.md },
});
