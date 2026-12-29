import { router } from 'expo-router';
import { TabTrigger, type TabTriggerSlotProps } from 'expo-router/ui';
import { Platform, Pressable, StyleSheet, View } from 'react-native';

import { useTranslation } from '@/lib/i18n';
import { radius, space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { Icon, type IconName } from './Icon';
import { Logo } from './Logo';
import { Text } from './Text';
import { TourSpot } from './Tour';

const tabs = {
  home: { href: '/', icon: 'home' },
  journal: { href: '/journal', icon: 'journal' },
  circle: { href: '/circle', icon: 'circle' },
  community: { href: '/community', icon: 'community' },
  you: { href: '/you', icon: 'you' },
} as const;

type TabName = keyof typeof tabs;

/** Home is in the middle, because it has the mic */
export const phoneTabs: TabName[] = ['journal', 'circle', 'home', 'community', 'you'];

/** Where the open page is in the phone menu, from the left. -1 when it is not there */
export const phoneTabAt = (path: string) =>
  phoneTabs.findIndex((name) => tabs[name].href === path);

/** Call this inside a TabList, as a function: expo-router looks for the tabs in it */
export function menuTab(name: TabName) {
  const { href, icon } = tabs[name];
  return (
    <TabTrigger key={name} name={name} href={href} asChild>
      <MenuTab icon={icon} name={name} />
    </TabTrigger>
  );
}

type MenuTabProps = Omit<TabTriggerSlotProps, 'ref'> & {
  icon: IconName;
  name: TabName;
};

function MenuTab({ icon, name, isFocused, ...rest }: MenuTabProps) {
  const { t } = useTranslation();
  const label = t(`menu.${name}`);
  const { theme } = useTheme();
  const wide = useIsWide();
  const color = isFocused ? theme.accent : theme.muted;
  const tab = (
    <Pressable
      {...rest}
      role="link"
      aria-label={label}
      aria-current={isFocused ? 'page' : undefined}
      // A browser has "current" for this, a phone does not
      aria-selected={Platform.OS === 'web' ? undefined : isFocused}
      style={[
        wide ? styles.wideTab : styles.phoneTab,
        // On a phone, one shape moves between the tabs
        wide && isFocused && { backgroundColor: theme.tint },
      ]}
    >
      <Icon name={icon} color={color} size={wide ? 22 : 26} />
      {wide && (
        <Text weight="semibold" color={color}>
          {label}
        </Text>
      )}
    </Pressable>
  );
  return (
    <View style={!wide && styles.phoneSpot}>
      {name === 'home' || name === 'community' ? (
        tab
      ) : (
        <TourSpot spot={name} style={styles.spot}>
          {tab}
        </TourSpot>
      )}
    </View>
  );
}

/** In the side menu only. Settings is a page of its own, not a tab */
export function SettingsLink() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <Pressable
      role="link"
      onPress={() => router.push('/settings')}
      style={({ pressed }) => [styles.wideTab, pressed && styles.pressed]}
    >
      <Icon name="settings" color={theme.muted} size={22} />
      <Text weight="semibold" color={theme.muted}>
        {t('settings.title')}
      </Text>
    </Pressable>
  );
}

export function Wordmark() {
  return (
    <View style={styles.wordmark}>
      <Logo />
    </View>
  );
}

const styles = StyleSheet.create({
  phoneSpot: { flex: 1, minWidth: 0 },
  spot: { borderRadius: radius.md },
  phoneTab: {
    height: 52,
    borderRadius: radius.md,
    alignItems: 'center',
    justifyContent: 'center',
  },
  wideTab: {
    minHeight: 48,
    paddingHorizontal: space.lg,
    borderRadius: radius.md,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md,
  },
  pressed: { opacity: 0.7 },
  wordmark: { paddingHorizontal: space.lg, paddingBottom: space.xl },
});
