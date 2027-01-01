import { router } from 'expo-router';
import { Pressable, StyleSheet, View } from 'react-native';

import { Icon } from '@/components/Icon';
import { Text } from '@/components/Text';
import { useTranslation } from '@/lib/i18n';
import { stopAsking, useLogin, useTimeToAsk } from '@/lib/login';
import { radius, space, tapTarget, useTheme } from '@/lib/theme';

/** One small question on Home, for a guest with something to lose. Closing it ends it for good */
export function AskToLogIn() {
  // Without this, every new guest would ask the backend about a login that they do not need yet
  return useTimeToAsk() ? <Question /> : null;
}

function Question() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const login = useLogin().data;
  if (!login || login.email) return null;
  return (
    <View style={[styles.card, { backgroundColor: theme.tint }]}>
      <Pressable
        role="link"
        onPress={() => router.push('/login')}
        style={({ pressed }) => [styles.main, pressed && styles.pressed]}
      >
        <Icon name="lock" color={theme.accent} size={22} />
        <View style={styles.words}>
          <Text weight="semibold" color={theme.accent}>
            {t('login.title')}
          </Text>
          <Text size="small">{t('login.ask')}</Text>
        </View>
      </Pressable>
      <Pressable
        role="button"
        aria-label={t('common.close')}
        onPress={() => void stopAsking()}
        style={({ pressed }) => [styles.close, pressed && styles.pressed]}
      >
        <Icon name="close" color={theme.muted} size={18} />
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  card: { flexDirection: 'row', alignItems: 'center', borderRadius: radius.lg },
  main: {
    flex: 1,
    minWidth: 0,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md,
    paddingLeft: space.lg,
    paddingVertical: space.md,
  },
  words: { flex: 1, minWidth: 0 },
  close: {
    width: tapTarget,
    height: tapTarget,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.7 },
});
