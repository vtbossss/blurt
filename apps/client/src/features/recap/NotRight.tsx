import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { GlassButton } from '@/components/GlassButton';
import { Text } from '@/components/Text';
import { sendRecapFeedback, type RecapFault } from '@/lib/api/recaps';
import { useTranslation } from '@/lib/i18n';
import { persisted } from '@/lib/persisted';
import { space, tapTarget } from '@/lib/theme';

const ANSWERS_KEPT = 50;
/** Only the first answer for each recap counts, so do not ask again */
const answered = persisted<string[]>('recaps-answered', []);

const FAULTS = [
  ['too_formal', 'recap.tooFormal'],
  ['odd_voice', 'recap.oddVoice'],
  ['not_what_i_said', 'recap.notSaid'],
] as const;

/** Nobody can hear these recaps, so we need them to say when one is wrong. After a recap, on the silk */
export function NotRight({ recapId }: { recapId: string }) {
  const { t } = useTranslation();
  const [before] = useState(() => answered.get().includes(recapId));
  const [step, setStep] = useState<'ask' | 'choose' | 'sending' | 'thanks'>('ask');
  const [failed, setFailed] = useState(false);
  if (before) return null;

  const send = async (reason: RecapFault) => {
    setStep('sending');
    setFailed(false);
    try {
      await sendRecapFeedback(recapId, reason);
      void answered.set((ids) => [recapId, ...ids].slice(0, ANSWERS_KEPT));
      setStep('thanks');
    } catch {
      setFailed(true);
      setStep('choose');
    }
  };

  if (step === 'thanks') {
    return (
      <Text role="status" color="#FFFFFF" style={styles.centred}>
        {t('feedback.thanks')}
      </Text>
    );
  }
  if (step === 'ask') {
    return (
      <Pressable
        role="button"
        onPress={() => setStep('choose')}
        style={({ pressed }) => [styles.ask, pressed && styles.pressed]}
      >
        <Text size="small" color="#FFFFFF" style={styles.line}>
          {t('recap.wrong')}
        </Text>
      </Pressable>
    );
  }
  return (
    <View style={styles.choose}>
      {FAULTS.map(([reason, label]) => (
        <GlassButton
          key={reason}
          label={t(label)}
          disabled={step === 'sending'}
          onPress={() => void send(reason)}
        />
      ))}
      {failed && (
        <Text role="status" color="#FFFFFF" style={styles.centred}>
          {t('common.failed')}
        </Text>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  ask: { alignSelf: 'center', minHeight: tapTarget, justifyContent: 'center' },
  line: { textDecorationLine: 'underline' },
  centred: { textAlign: 'center' },
  choose: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'center',
    gap: space.sm,
  },
  pressed: { opacity: 0.7 },
});
