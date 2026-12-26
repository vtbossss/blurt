import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Icon } from '@/components/Icon';
import { Text } from '@/components/Text';
import type { ErrorCode } from '@/lib/api/client';
import { canRetry, discard, send, type Unsent } from '@/lib/outbox';
import { space, useTheme } from '@/lib/theme';
import { clock, timeOf } from '@/lib/time';

import { Bubble } from './Bubble';

const SAFE = 'Your recording is safe here.';

/** Plain words for each thing that can go wrong with a recording */
const messages: Partial<Record<ErrorCode, string>> = {
  offline: `Blurt could not send this. ${SAFE}`,
  no_speech: 'I could not hear any words in this one.',
  audio_too_long: 'This one is too long to use. Try a few shorter ones.',
  audio_unreadable: 'This recording did not work. Please say it again.',
  daily_limit: `That is all for today. ${SAFE} Try again tomorrow.`,
  sarvam_unavailable: `Blurt could not listen to this just now. ${SAFE}`,
};

/** A recording on its way, or one that needs help */
export function UnsentView({ item, onTalk }: { item: Unsent; onTalk: () => void }) {
  const { theme } = useTheme();
  const { problem } = item;
  return (
    <>
      <Bubble side="mine">
        <View style={styles.row}>
          <Icon name="mic" color={theme.onAccent} size={18} />
          <Text weight="semibold" color={theme.onAccent}>
            {`${clock(item.seconds)}, ${timeOf(item.created_at)}`}
          </Text>
        </View>
      </Bubble>
      <Bubble side="question">
        <Text role="status" weight="semibold">
          {problem === null
            ? 'Writing down your words'
            : (messages[problem] ?? `Something went wrong. ${SAFE}`)}
        </Text>
        {problem !== null && (
          <View style={styles.actions}>
            {canRetry(problem) ? (
              <Button label="Try again" onPress={() => void send(item.id)} />
            ) : (
              <Button
                icon="mic"
                label="Say it again"
                onPress={() => {
                  void discard(item.id);
                  onTalk();
                }}
              />
            )}
            <Button kind="plain" label="Delete" onPress={() => void discard(item.id)} />
          </View>
        )}
      </Bubble>
    </>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
});
