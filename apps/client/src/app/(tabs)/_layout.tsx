import { usePathname } from 'expo-router';
import { TabList, Tabs, TabSlot } from 'expo-router/ui';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import {
  menuTab,
  phoneTabAt,
  phoneTabs,
  SettingsLink,
  Wordmark,
} from '@/components/Menu';
import { MenuPill } from '@/components/MenuPill';
import { TalkButton } from '@/components/TalkButton';
import { useFirstSteps } from '@/features/onboarding';
import { startTalking } from '@/lib/stage';
import { menuWidth, space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

/** A bar at the bottom on a phone, with Home in the middle. A side menu when wide */
export default function TabsLayout() {
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const wide = useIsWide();
  const path = usePathname();
  const onHome = path === '/';
  // The first steps come before everything else, so there is no menu to leave them with
  const hidden = useFirstSteps() && onHome && styles.hidden;

  return (
    <Tabs style={wide ? styles.wide : styles.phone}>
      {wide ? (
        <TabList
          role="navigation"
          style={[
            styles.side,
            { backgroundColor: theme.background, paddingTop: insets.top + space.xxl },
            hidden,
          ]}
        >
          <Wordmark />
          {menuTab('home')}
          {menuTab('journal')}
          {menuTab('circle')}
          {menuTab('globe')}
          {menuTab('you')}
          <View style={styles.gap} />
          <SettingsLink />
          {/* Home has the big one, and the journal has one below what they said */}
          {!onHome && path !== '/journal' && (
            <TalkButton kind="row" onPress={() => startTalking(true)} />
          )}
        </TabList>
      ) : (
        <TabList
          role="navigation"
          style={[
            styles.bar,
            {
              backgroundColor: theme.card,
              borderColor: theme.line,
              paddingBottom: insets.bottom + space.md,
            },
            hidden,
          ]}
        >
          <MenuPill at={phoneTabAt(path)} of={phoneTabs.length} gap={space.xs} />
          {phoneTabs.map(menuTab)}
        </TabList>
      )}
      <View role="main" style={styles.main}>
        <TabSlot style={styles.slot} />
      </View>
    </Tabs>
  );
}

const styles = StyleSheet.create({
  wide: { flex: 1, flexDirection: 'row' },
  // The bar comes first, so both layouts keep the open screen in the same place
  phone: { flex: 1, flexDirection: 'column-reverse' },
  side: {
    width: menuWidth,
    paddingHorizontal: space.lg,
    paddingBottom: space.xl,
    flexDirection: 'column',
    justifyContent: 'flex-start',
    alignItems: 'stretch',
    gap: space.sm,
  },
  hidden: { display: 'none' },
  gap: { flex: 1 },
  main: { flex: 1, minWidth: 0 },
  // Without this, a wide screen pushes itself past the edge of the window
  slot: { flexShrink: 1, minWidth: 0 },
  bar: {
    paddingTop: space.sm,
    paddingHorizontal: space.md,
    borderTopWidth: 2,
    alignItems: 'center',
    gap: space.xs,
  },
});
