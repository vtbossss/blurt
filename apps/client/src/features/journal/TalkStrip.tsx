import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { GlassButton } from '@/components/GlassButton';
import { SilkStage } from '@/components/Silk';
import { Text } from '@/components/Text';
import { useTranslation } from '@/lib/i18n';
import { radius, space, useTheme } from '@/lib/theme';
import { clock } from '@/lib/time';

import { Levels } from './Levels';
import { useMicMessage, type Talking } from './useTalking';

/** A small recorder, in the place of the button that they pressed */
export function TalkStrip({ talk }: { talk: Talking }) {
  const { t } = useTranslation();
  const { phase, seconds, secondsLeft, levels, recording, again, finish, cancel } = talk;
  const problem = useMicMessage(phase);
  return (
    <SilkStage role="group" aria-label={t('talk.question')} style={styles.strip}>
      {recording ? (
        <>
          <Levels levels={levels} small />
          <Text
            role="timer"
            size="heading"
            weight="medium"
            color="#FFFFFF"
            style={styles.time}
          >
            {clock(seconds)}
          </Text>
        </>
      ) : (
        <Text role="status" weight="medium" color="#FFFFFF" style={styles.words}>
          {problem ?? ''}
        </Text>
      )}
      <View style={styles.buttons}>
        {recording && (
          <Button
            kind="light"
            label={t('talk.stop')}
            disabled={phase === 'saving'}
            onPress={finish}
          />
        )}
        {!recording && phase !== 'asking' && (
          <Button kind="light" label={t('common.tryAgain')} onPress={again} />
        )}
        <GlassButton label={t('common.cancel')} onPress={cancel} />
      </View>
      {secondsLeft !== null && (
        <Text weight="medium" color="#FFFFFF" aria-live="polite" style={styles.words}>
          {t('talk.secondsLeft', { count: secondsLeft })}
        </Text>
      )}
    </SilkStage>
  );
}

/** Under the button, which is back after a tap by mistake */
export function TooShort() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <Text role="status" color={theme.muted} style={styles.words}>
      {t('talk.tooShort')}
    </Text>
  );
}

const styles = StyleSheet.create({
  strip: {
    width: '100%',
    maxWidth: 560,
    alignSelf: 'center',
    paddingVertical: space.md,
    paddingHorizontal: space.lg,
    borderRadius: radius.lg,
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.md,
  },
  time: { fontVariant: ['tabular-nums'] },
  words: { textAlign: 'center' },
  buttons: {
    // On the narrowest wide screen, Cancel goes below
    maxWidth: '100%',
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'center',
    gap: space.sm,
  },
});
