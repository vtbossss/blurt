import { useEffect, useState } from 'react';
import { Animated, StyleSheet } from 'react-native';

import { Text } from '@/components/Text';
import { currentLanguage, languageIds, languages, useTranslation } from '@/lib/i18n';
import { useCalm } from '@/lib/useCalm';

const EACH_MS = 1600;
const FADE_MS = 220;

/** "In English", then the same in every other language, so that nobody has to read a list */
export function AnyLanguage() {
  const { t } = useTranslation();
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
    <Animated.View style={{ opacity: seen }}>
      <Text
        size="heading"
        weight="medium"
        color="#FFFFFF"
        // A screen reader would read out every change
        aria-label={t('steps.anyLanguage')}
        style={styles.words}
      >
        {calm ? t('steps.anyLanguage') : languages[language].spokenIn}
      </Text>
    </Animated.View>
  );
}

// Room for the tallest letters, so that nothing around it moves
const styles = StyleSheet.create({
  words: { minHeight: 40, textAlign: 'center' },
});
