import { TabList, Tabs, TabSlot } from 'expo-router/ui';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { menuTab, TalkButton, Wordmark } from '@/components/Menu';
import { space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

/** A bar at the bottom on a phone, with the mic in the middle. A side menu when wide */
export default function TabsLayout() {
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const wide = useIsWide();

  return (
    <Tabs style={wide ? styles.wide : styles.phone}>
      {wide ? (
        <TabList
          style={[
            styles.side,
            { backgroundColor: theme.background, paddingTop: insets.top + space.xxl },
          ]}
        >
          <Wordmark />
          {menuTab('home')}
          {menuTab('journal')}
          {menuTab('circle')}
          {menuTab('you')}
          <View style={styles.gap} />
          <TalkButton />
        </TabList>
      ) : (
        <TabList
          style={[
            styles.bar,
            {
              backgroundColor: theme.card,
              borderColor: theme.line,
              paddingBottom: insets.bottom + space.md,
            },
          ]}
        >
          {menuTab('home')}
          {menuTab('journal')}
          <TalkButton />
          {menuTab('circle')}
          {menuTab('you')}
        </TabList>
      )}
      <TabSlot />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  wide: { flex: 1, flexDirection: 'row' },
  // The bar comes first, so both layouts keep the open screen in the same place
  phone: { flex: 1, flexDirection: 'column-reverse' },
  side: {
    width: 212,
    paddingHorizontal: space.lg,
    paddingBottom: space.xl,
    flexDirection: 'column',
    justifyContent: 'flex-start',
    alignItems: 'stretch',
    gap: space.sm,
  },
  gap: { flex: 1 },
  bar: {
    // Above the screen, so the mic can rise out of the bar
    zIndex: 1,
    paddingTop: space.sm,
    paddingHorizontal: space.md,
    borderTopWidth: 2,
    alignItems: 'center',
    gap: space.xs,
  },
});
