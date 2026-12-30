import { useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { Linking, Platform, StyleSheet, useWindowDimensions, View } from 'react-native';

import { GlassButton } from '@/components/GlassButton';
import { Icon } from '@/components/Icon';
import { RoundButton } from '@/components/RoundButton';
import { Text } from '@/components/Text';
import { TourSpot } from '@/components/Tour';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { neverSpoke, nothingSaidYet } from '@/lib/journal';
import { say } from '@/lib/outbox';
import { forgetNewSession, startTaken, useStage, wantsNewSession } from '@/lib/stage';
import { radius, space, squareCorner, useTheme } from '@/lib/theme';
import { clock } from '@/lib/time';
import { useIsWide } from '@/lib/useIsWide';
import { useShortcut } from '@/lib/useShortcut';

import { TypeInstead } from './TypeInstead';
import { LEVELS_SHOWN, useRecorder, type Recorded } from './useRecorder';
import { VoiceNote } from './VoiceNote';

/** A tap by mistake is not worth sending */
const SHORTEST_SECONDS = 1;
/** Below this height, a wide window needs smaller things to fit typing under the mic */
const LOW = 800;

type Props = {
  book: Book;
  /** The recording or the typed words are safe and on their way */
  onSaid: () => void;
  /** They stopped before saying anything */
  onCancel?: () => void;
  /** Shown at the top while nothing is being recorded */
  top?: ReactNode;
  /** Shown under the title at the same time, in place of how to start and what to say */
  hint?: ReactNode;
  /** Shown at the bottom at the same time */
  bottom?: ReactNode;
};

/** The words and buttons for talking. Put it on a SilkStage */
export function TalkPanel({ book, onSaid, onCancel, top, hint, bottom }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
  const low = useWindowDimensions().height < LOW;
  const [tooShort, setTooShort] = useState(false);
  const [typing, setTyping] = useState(false);

  const onRecorded = useCallback(
    async ({ uri, seconds }: Recorded) => {
      const newSession = wantsNewSession();
      forgetNewSession();
      await say({ uri, seconds, book_id: book.id }, { newSession });
      onSaid();
    },
    [book, onSaid],
  );
  const recorder = useRecorder(onRecorded);
  const { phase, start, stop, cancel } = recorder;

  const begin = useCallback(() => {
    setTooShort(false);
    void start();
  }, [start]);

  const finish = useCallback(() => {
    if (recorder.seconds < SHORTEST_SECONDS) {
      cancel();
      setTooShort(true);
    } else {
      void stop();
    }
  }, [recorder.seconds, cancel, stop]);

  const { start: asked } = useStage();
  useEffect(() => {
    if (!asked) return;
    const timer = setTimeout(() => {
      startTaken();
      begin();
    }, 0);
    return () => clearTimeout(timer);
  }, [asked, begin]);

  // Opening another tab while talking keeps what was said. Either way the microphone goes
  // off, also when it was only about to start
  const leave = useRef(cancel);
  useEffect(() => {
    leave.current = () => {
      if (phase === 'recording') finish();
      else cancel();
      const kept =
        phase === 'saving' ||
        (phase === 'recording' && recorder.seconds >= SHORTEST_SECONDS);
      if (!kept) forgetNewSession();
    };
  });
  useFocusEffect(useCallback(() => () => leave.current(), []));

  useShortcut(
    'Space',
    typing ? null : phase === 'recording' ? finish : phase === 'idle' ? begin : null,
  );

  const stopTalking = () => {
    cancel();
    forgetNewSession();
    onCancel?.();
  };

  if (phase === 'recording' || phase === 'saving') {
    return (
      <View style={styles.panel}>
        <View style={styles.top}>
          <GlassButton
            icon="close"
            label={t('common.cancel')}
            iconOnly={!wide}
            onPress={stopTalking}
          />
          <View style={styles.title}>
            <Text weight="semibold" color="#FFFFFF" numberOfLines={1}>
              {book.title}
            </Text>
          </View>
        </View>
        <View style={styles.middle}>
          {/* The hint helps people start, then leaves them alone */}
          <Text
            size="title"
            weight="medium"
            color="#FFFFFF"
            style={[styles.centred, { opacity: recorder.seconds < 4 ? 1 : 0.55 }]}
          >
            {t('talk.question')}
          </Text>
          <Levels levels={recorder.levels} />
          <Text
            size="display"
            weight="medium"
            color="#FFFFFF"
            role="timer"
            style={styles.time}
          >
            {clock(recorder.seconds)}
          </Text>
          <RoundButton
            label={t('talk.stop')}
            size={104}
            disabled={phase === 'saving'}
            onPress={finish}
          >
            <View style={[styles.stop, { backgroundColor: theme.silk[3] }]} />
          </RoundButton>
          <Text weight="medium" color="#FFFFFF" aria-live="polite" style={styles.centred}>
            {recorder.secondsLeft !== null
              ? t('talk.secondsLeft', { count: recorder.secondsLeft })
              : t(wide ? 'talk.clickWhenDone' : 'talk.tapWhenDone')}
          </Text>
        </View>
      </View>
    );
  }

  // With more on the page, a small phone needs smaller things
  const size = wide ? (low ? 104 : 148) : hint ? 108 : 132;
  const message = {
    idle: tooShort
      ? t('talk.tooShort')
      : wide && Platform.OS === 'web'
        ? t('talk.pressSpace')
        : t('talk.idle'),
    asking: t('talk.asking'),
    refused: Platform.OS === 'web' ? t('talk.refusedWeb') : t('talk.refusedPhone'),
    broken: t('talk.broken'),
  }[phase];

  // A page with a hint has no room to type below the mic
  const typeHere = wide && !hint;

  return (
    <View style={styles.panel}>
      <View style={styles.top}>
        {onCancel && (
          <GlassButton
            icon="close"
            label={t('common.close')}
            iconOnly={!wide}
            onPress={stopTalking}
          />
        )}
        {top}
      </View>
      <View style={[styles.middle, low && (wide || hint != null) && styles.close]}>
        {/* The other half of the free room is below, where typing unfolds */}
        {typeHere && <View style={styles.above} />}
        <Text
          role="heading"
          size={wide ? (low ? 'display' : 'hero') : hint ? 'title' : 'display'}
          weight="medium"
          color="#FFFFFF"
          style={styles.centred}
        >
          {t('talk.question')}
        </Text>
        {hint}
        <TourSpot spot="bigMic" style={{ borderRadius: squareCorner(size) }}>
          <RoundButton
            label={t('talk.start')}
            size={size}
            disabled={phase === 'asking'}
            onPress={begin}
          >
            <Icon name="mic" size={60} strokeWidth={1.9} color={theme.silk[3]} />
          </RoundButton>
        </TourSpot>
        {!(hint && phase === 'idle' && !tooShort) && (
          <Text weight="medium" color="#FFFFFF" aria-live="polite" style={styles.message}>
            {message}
          </Text>
        )}
        {/* On a low screen there is room for this or for the line about their voice */}
        {phase === 'idle' && !hint && nothingSaidYet(book) && !(low && neverSpoke()) && (
          <Text color="#FFFFFF" style={styles.message}>
            {t('talk.example')}
          </Text>
        )}
        {phase === 'refused' && Platform.OS !== 'web' && (
          <GlassButton
            label={t('talk.openSettings')}
            onPress={() => Linking.openSettings()}
          />
        )}
        {phase === 'idle' && <VoiceNote onSilk />}
        <TypeInstead
          book={book}
          kind={typeHere ? 'here' : 'sheet'}
          onSilk
          onSaid={onSaid}
          onOpen={setTyping}
        />
      </View>
      {bottom}
    </View>
  );
}

/** Moves with the voice, so people can see that Blurt hears them */
function Levels({ levels }: { levels: number[] }) {
  const quiet = Array<number>(Math.max(0, LEVELS_SHOWN - levels.length)).fill(0);
  return (
    <View style={styles.levels} aria-hidden>
      {[...quiet, ...levels].map((level, index) => (
        <View key={index} style={[styles.level, { height: 6 + level * 82 }]} />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  panel: { flex: 1 },
  top: {
    minHeight: 48,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    flexWrap: 'wrap',
    gap: space.md,
  },
  title: {
    flexShrink: 1,
    paddingHorizontal: space.lg,
    paddingVertical: space.md,
    borderRadius: radius.md,
    // Dark enough for white words on the light part of the silk
    backgroundColor: 'rgba(0, 0, 0, 0.34)',
  },
  middle: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.xl,
    paddingVertical: space.xl,
  },
  close: { gap: space.md, paddingVertical: 0 },
  above: { flexGrow: 1, flexBasis: 0 },
  centred: { textAlign: 'center' },
  message: { textAlign: 'center', maxWidth: 380 },
  time: { fontVariant: ['tabular-nums'] },
  stop: { width: 36, height: 36, borderRadius: radius.sm },
  levels: { height: 88, flexDirection: 'row', alignItems: 'center', gap: 4 },
  level: { width: 4, borderRadius: 4, backgroundColor: '#FFFFFF' },
});
