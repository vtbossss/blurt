import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Icon } from '@/components/Icon';
import { SkeletonLines } from '@/components/Skeleton';
import { Text } from '@/components/Text';
import type { ErrorCode } from '@/lib/api/client';
import { useTranslation } from '@/lib/i18n';
import { canRetry, discard, send, type Unsent } from '@/lib/outbox';
import { space, useTheme } from '@/lib/theme';
import { clock, timeOf } from '@/lib/time';

import { Bubble } from './Bubble';

/** Plain words for each thing that can go wrong with a recording */
const messages = {
  offline: 'unsent.offline',
  no_speech: 'unsent.noSpeech',
  audio_too_long: 'unsent.tooLong',
  audio_unreadable: 'unsent.unreadable',
  daily_limit: 'unsent.dailyLimit',
  sarvam_unavailable: 'unsent.unavailable',
} as const satisfies Partial<Record<ErrorCode, string>>;

/** Typed words need no listening, so little can go wrong with them */
const typedMessages = {
  offline: 'unsent.wordsOffline',
  daily_limit: 'unsent.wordsDailyLimit',
} as const satisfies Partial<Record<ErrorCode, string>>;

export function messageForUnsent({ text, problem }: Unsent) {
  const typed = text !== undefined;
  if (problem === null) return typed ? 'unsent.saving' : 'unsent.writing';
  if (typed) {
    return problem in typedMessages
      ? typedMessages[problem as keyof typeof typedMessages]
      : 'unsent.wordsOther';
  }
  return problem in messages
    ? messages[problem as keyof typeof messages]
    : 'unsent.other';
}

/** A recording or typed words on their way, or in need of help */
export function UnsentView({ item, onTalk }: { item: Unsent; onTalk: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const { problem } = item;
  return (
    <>
      <Bubble side="mine">
        {item.text === undefined ? (
          <View style={styles.row}>
            <Icon name="mic" color={theme.onAccent} size={18} />
            <Text weight="semibold" color={theme.onAccent}>
              {`${clock(item.seconds)}, ${timeOf(item.created_at)}`}
            </Text>
          </View>
        ) : (
          <>
            <Text color={theme.onAccent}>{item.text}</Text>
            <Text size="small" weight="semibold" color={theme.onAccent}>
              {timeOf(item.created_at)}
            </Text>
          </>
        )}
      </Bubble>
      <Bubble side="question">
        <Text role="status" weight="semibold">
          {t(messageForUnsent(item))}
        </Text>
        {problem === null && <SkeletonLines lines={2} />}
        {problem !== null && (
          <View style={styles.actions}>
            {/* Nobody can say typed words again, so those always get another try */}
            {canRetry(problem) || item.text !== undefined ? (
              <Button label={t('common.tryAgain')} onPress={() => void send(item.id)} />
            ) : (
              <Button
                icon="mic"
                label={t('unsent.sayAgain')}
                onPress={() => {
                  void discard(item.id);
                  onTalk();
                }}
              />
            )}
            <Button
              kind="plain"
              label={t('unsent.delete')}
              onPress={() => void discard(item.id)}
            />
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
