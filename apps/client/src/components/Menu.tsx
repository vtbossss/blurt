import { router } from 'expo-router';
import { TabTrigger, type TabTriggerSlotProps } from 'expo-router/ui';
import { Pressable, StyleSheet, View } from 'react-native';

import { radius, space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { Icon, type IconName } from './Icon';
import { Silk } from './Silk';
import { Text } from './Text';

const tabs = {
  home: { href: '/', icon: 'home', label: 'Home' },
  journal: { href: '/journal', icon: 'journal', label: 'Journal' },
  circle: { href: '/circle', icon: 'circle', label: 'Circle' },
  you: { href: '/you', icon: 'you', label: 'You' },
} as const;

/** Call this inside a TabList, as a function: expo-router looks for the tabs in it */
export function menuTab(name: keyof typeof tabs) {
  const { href, icon, label } = tabs[name];
  return (
    <TabTrigger key={name} name={name} href={href} asChild>
      <MenuTab icon={icon} label={label} />
    </TabTrigger>
  );
}

type MenuTabProps = Omit<TabTriggerSlotProps, 'ref'> & { icon: IconName; label: string };

function MenuTab({ icon, label, isFocused, ...rest }: MenuTabProps) {
  const { theme } = useTheme();
  const wide = useIsWide();
  const color = isFocused ? theme.accent : theme.muted;
  return (
    <Pressable
      {...rest}
      role="link"
      aria-label={label}
      aria-current={isFocused ? 'page' : undefined}
      aria-selected={isFocused}
      style={[
        wide ? styles.wideTab : styles.phoneTab,
        isFocused && { backgroundColor: theme.tint },
      ]}
    >
      <Icon name={icon} color={color} size={wide ? 22 : 23} />
      {wide ? (
        <Text weight="semibold" color={color}>
          {label}
        </Text>
      ) : (
        // A larger phone text size must not push the bar apart
        <Text
          weight="semibold"
          color={color}
          numberOfLines={1}
          maxFontSizeMultiplier={1.3}
          style={styles.phoneLabel}
        >
          {label}
        </Text>
      )}
    </Pressable>
  );
}

/** The one thing Blurt is for: tap and talk */
export function TalkButton() {
  const { theme } = useTheme();
  const wide = useIsWide();
  return (
    <Pressable
      role="button"
      aria-label="Tap and talk"
      onPress={() => router.push('/talk')}
      style={[
        wide ? styles.wideTalk : styles.phoneTalk,
        { boxShadow: `0px 4px 0px ${theme.silk[4]}` },
      ]}
    >
      <Silk
        style={[StyleSheet.absoluteFill, wide ? styles.wideSilk : styles.phoneSilk]}
      />
      {/* The View keeps the icon above the gradient on the web */}
      <View>
        <Icon name="mic" color="#FFFFFF" size={wide ? 22 : 38} strokeWidth={2} />
      </View>
      {wide && (
        <Text weight="semibold" color="#FFFFFF">
          Talk
        </Text>
      )}
    </Pressable>
  );
}

export function Wordmark() {
  const { theme } = useTheme();
  return (
    <View style={styles.wordmark}>
      <Text size="title" weight="medium" color={theme.accent}>
        Blurt
      </Text>
    </View>
  );
}

const TALK_SIZE = 80;

const styles = StyleSheet.create({
  phoneTab: {
    flex: 1,
    minWidth: 0,
    height: 58,
    borderRadius: radius.md,
    alignItems: 'center',
    justifyContent: 'center',
  },
  phoneLabel: { fontSize: 13, lineHeight: 18 },
  wideTab: {
    minHeight: 48,
    paddingHorizontal: space.lg,
    borderRadius: radius.md,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md,
  },
  phoneTalk: {
    width: TALK_SIZE,
    height: TALK_SIZE,
    marginTop: -40,
    marginHorizontal: space.xs,
    borderRadius: 31,
    alignItems: 'center',
    justifyContent: 'center',
  },
  phoneSilk: { borderRadius: 31 },
  wideTalk: {
    minHeight: 54,
    borderRadius: 18,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.sm,
  },
  wideSilk: { borderRadius: 18 },
  wordmark: { paddingHorizontal: space.lg, paddingBottom: space.xl },
});
