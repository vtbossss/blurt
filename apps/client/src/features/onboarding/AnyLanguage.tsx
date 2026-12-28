import { useEffect, useState } from 'react';
import { Animated, StyleSheet, View } from 'react-native';

import { Text } from '@/components/Text';
import { currentLanguage, languageIds, languages, useTranslation } from '@/lib/i18n';
import { radius, space, useTheme } from '@/lib/theme';
import { useCalm } from '@/lib/useCalm';

const EACH_MS = 1600;
const FADE_MS = 220;

/** "Talk in any language you like", with each language in turn, so that nobody reads a list */
export function AnyLanguage() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const calm = useCalm();
  const [at, setAt] = useState(0);
  const [seen] = useState(() => new Animated.Value(1));
  // Their own language comes first
  const own = currentLanguage();
  const all = [own, ...languageIds.filter((id) => id !== own)];
  const language = all[at % all.length] ?? own;

  useEffect(() => {
    if (calm) return;
    const fade = (toValue: number) =>
      Animated.timing(seen, { toValue, duration: FADE_MS, useNativeDriver: false });
    const timer = setInterval(() => {
      fade(0).start(({ finished }) => {
        if (!finished) return;
        setAt((before) => before + 1);
        fade(1).start();
      });
    }, EACH_MS);
    return () => {
      clearInterval(timer);
      seen.stopAnimation();
    };
  }, [calm, seen]);

  return (
    <View style={styles.all}>
      <Text weight="medium" color="#FFFFFF" style={styles.centred}>
        {t('steps.anyLanguage')}
      </Text>
      {/* A screen reader would read out every change */}
      <View aria-hidden style={styles.name}>
        <Animated.View style={{ opacity: seen }}>
          <Text
            size="heading"
            weight="semibold"
            color={theme.silk[3]}
            style={styles.centred}
          >
            {languages[language].own}
          </Text>
        </Animated.View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  all: { alignItems: 'center', gap: space.md },
  centred: { textAlign: 'center' },
  // One size for every name, so that nothing around it moves
  name: {
    width: 168,
    height: 52,
    borderRadius: radius.md,
    backgroundColor: '#FFFFFF',
    justifyContent: 'center',
  },
});
