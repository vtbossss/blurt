import { router } from 'expo-router';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { StyleSheet, View, type ScrollViewInstance } from 'react-native';

import { FADE, FadingScroll } from '@/components/FadingScroll';
import { GlassButton } from '@/components/GlassButton';
import { Icon } from '@/components/Icon';
import { KeyHint } from '@/components/KeyHint';
import { RoundButton } from '@/components/RoundButton';
import { SkeletonLines } from '@/components/Skeleton';
import { Text } from '@/components/Text';
import { CheckSheet } from '@/features/check';
import { ApiError } from '@/lib/api/client';
import type { Book, Recap } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { useRecap, useRecapSound, type PlayableRecap } from '@/lib/queries';
import { space, useTheme } from '@/lib/theme';
import { clock } from '@/lib/time';
import { useIsWide } from '@/lib/useIsWide';
import { useShortcut } from '@/lib/useShortcut';

import { NotRight } from './NotRight';
import { canPlayLater, messageForRecap } from './problems';
import { splitForReading } from '@/lib/splitForReading';
import { usePlayback, type Playback } from './usePlayback';

type Props = { book: Book; onClose: () => void; onTalk: () => void };

/** "Previously in your book", in their own words and out loud. Put it on a SilkStage */
export function RecapPanel({ book, onClose, onTalk }: Props) {
  const { t } = useTranslation();
  const wide = useIsWide();
  const [scope, setScope] = useState<Recap['scope']>('recent');
  const recap = useRecap(book, scope);
  const other = scope === 'recent' ? 'whole_book' : 'recent';
  // The sample book has one ready recap, so there is nothing to choose
  const choice = !recap.data || !('sound' in recap.data);

  return (
    <View style={styles.panel}>
      <View style={styles.top}>
        <GlassButton
          icon="close"
          label={t('common.close')}
          iconOnly={!wide}
          onPress={onClose}
        />
        {choice && (
          <GlassButton
            label={other === 'whole_book' ? t('recap.whole') : t('recap.recent')}
            onPress={() => setScope(other)}
          />
        )}
      </View>
      {recap.isFetching && <Preparing onTalk={onTalk} />}
      {recap.isError && !recap.isFetching && (
        <Problem
          error={recap.error}
          onTalk={onTalk}
          onRetry={() => void recap.refetch()}
        />
      )}
      {recap.data && (
        <Spoken key={recap.data.id} recap={recap.data} book={book} onTalk={onTalk} />
      )}
    </View>
  );
}

/** A new recap takes 3 to 6 seconds. After this long, say so, and offer something else to do */
const SLOW_MS = 9000;

function Preparing({ onTalk }: { onTalk: () => void }) {
  const { t } = useTranslation();
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), SLOW_MS);
    return () => clearTimeout(timer);
  }, []);
  return (
    <View style={styles.message}>
      <View style={styles.coming}>
        <SkeletonLines lines={4} height={28} color="rgba(255, 255, 255, 0.35)" />
      </View>
      <Text
        role="status"
        size="heading"
        weight="medium"
        color="#FFFFFF"
        style={styles.centred}
      >
        {slow ? t('recap.slow') : t('recap.preparing')}
      </Text>
      {slow && <GlassButton icon="mic" label={t('talk.start')} onPress={onTalk} />}
    </View>
  );
}

type ProblemProps = { error: Error; onTalk: () => void; onRetry: () => void };

function Problem({ error, onTalk, onRetry }: ProblemProps) {
  const { t } = useTranslation();
  const code = error instanceof ApiError ? error.code : null;
  const talk = { label: t('talk.start'), onPress: onTalk };
  const message = t(messageForRecap(code));
  if (code === 'language_not_supported') {
    const choose = () => router.push('/settings?section=recap');
    return (
      <Message action={{ label: t('recap.choose'), onPress: choose }}>{message}</Message>
    );
  }
  if (!canPlayLater(code)) return <Message action={talk}>{message}</Message>;
  return (
    <Message action={{ label: t('common.tryAgain'), onPress: onRetry }} other={talk}>
      {message}
    </Message>
  );
}

type Action = { label: string; onPress: () => void };
type MessageProps = { children: string; action: Action; other?: Action };

function Message({ children, action, other }: MessageProps): ReactNode {
  return (
    <View style={styles.message}>
      <Text
        role="status"
        size="heading"
        weight="medium"
        color="#FFFFFF"
        style={styles.centred}
      >
        {children}
      </Text>
      <View style={styles.actions}>
        <GlassButton {...action} />
        {other && <GlassButton {...other} />}
      </View>
    </View>
  );
}

/** Without `onTalk` there is no mic beside Play */
type SpokenProps = {
  recap: PlayableRecap;
  /** With it, they can check what they said. Only on the page of the recap itself */
  book?: Book;
  onTalk?: () => void;
};

/** The words are there first. Their sound can take a moment more on a weak connection */
export function Spoken({ recap, book, onTalk }: SpokenProps) {
  const sound = useRecapSound(recap);
  if (sound.data !== undefined) {
    return <Player sound={sound.data} recap={recap} book={book} onTalk={onTalk} />;
  }
  return (
    <Words
      recap={recap}
      book={book}
      onTalk={onTalk}
      playback={{
        position: 0,
        playing: false,
        ended: false,
        broken: sound.isError && !sound.isFetching,
        toggle: () => void sound.refetch(),
        replay: () => void sound.refetch(),
      }}
      loading={sound.isFetching}
    />
  );
}

const Player = ({ sound, ...rest }: SpokenProps & { sound: string | number }) => (
  <Words {...rest} playback={usePlayback(sound)} />
);

/** Space above the sentence that is spoken, so that the one before it still shows */
const LINES_BEFORE = 96;

type WordsProps = SpokenProps & { playback: Playback; loading?: boolean };

function Words({ recap, book, onTalk, playback, loading = false }: WordsProps) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
  const { position, playing, ended, broken, toggle, replay } = playback;
  const [checking, setChecking] = useState(false);
  useShortcut('Space', loading ? null : toggle);
  const real = !('sound' in recap);
  const progress = ended ? 1 : Math.min(1, position / recap.seconds);
  const started = position > 0;
  const parts = splitForReading(recap.text_shown);
  const current = parts.findLastIndex(({ startsAt }) => progress >= startsAt);
  const scroll = useRef<ScrollViewInstance>(null);
  const tops = useRef<number[]>([]);

  // A recap can be longer than the screen, so the words follow the voice
  useEffect(() => {
    if (!started) return;
    const y = Math.max(0, (tops.current[current] ?? 0) - LINES_BEFORE);
    scroll.current?.scrollTo({ y, animated: true });
  }, [current, started]);

  return (
    <View style={styles.player}>
      <FadingScroll
        ref={scroll}
        style={styles.scroll}
        contentContainerStyle={styles.words}
      >
        <Text role="heading" weight="semibold" color="#FFFFFF">
          {t('recap.heading')}
        </Text>
        {parts.map(({ text }, index) => (
          <View
            key={index}
            onLayout={({ nativeEvent }) => {
              tops.current[index] = nativeEvent.layout.y;
            }}
          >
            <Text
              size={wide ? 'display' : 'title'}
              weight="medium"
              color="#FFFFFF"
              style={{ opacity: !started || ended || index <= current ? 1 : 0.6 }}
            >
              {text}
            </Text>
          </View>
        ))}
        {broken && (
          <Text role="status" color="#FFFFFF">
            {t('recap.noSound')}
          </Text>
        )}
      </FadingScroll>
      <View style={styles.progress}>
        <Text size="small" weight="semibold" color="#FFFFFF" style={styles.time}>
          {clock(Math.min(position, recap.seconds))}
        </Text>
        <View
          role="progressbar"
          aria-label={t('recap.label')}
          aria-valuemin={0}
          aria-valuemax={Math.round(recap.seconds)}
          aria-valuenow={Math.round(position)}
          style={styles.track}
        >
          <View style={[styles.done, { width: `${progress * 100}%` }]} />
        </View>
        <Text size="small" weight="semibold" color="#FFFFFF" style={styles.time}>
          {clock(recap.seconds)}
        </Text>
      </View>
      {ended && onTalk && real && <NotRight recapId={recap.id} />}
      <View style={styles.controls}>
        <GlassButton
          icon="replay"
          label={t('recap.again')}
          iconOnly
          disabled={loading}
          onPress={replay}
        />
        <View style={styles.play}>
          <RoundButton
            label={playing ? t('recap.pause') : t('recap.play')}
            size={80}
            disabled={loading}
            aria-busy={loading}
            onPress={toggle}
          >
            <Icon
              name={playing ? 'pause' : 'play'}
              size={34}
              strokeWidth={playing ? 4 : 2.6}
              color={theme.silk[3]}
            />
          </RoundButton>
          <KeyHint keys="Space" color="#FFFFFF" />
        </View>
        {onTalk && (
          <GlassButton icon="mic" label={t('recap.talkNow')} iconOnly onPress={onTalk} />
        )}
      </View>
      {book && onTalk && real && (
        <View style={styles.actions}>
          <GlassButton
            label={t('check.title')}
            onPress={() => {
              // Nobody can read an answer and listen at the same time
              if (playing) toggle();
              setChecking(true);
            }}
          />
          {checking && (
            <CheckSheet book={book} onTalk={onTalk} onClose={() => setChecking(false)} />
          )}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  play: { alignItems: 'center', gap: space.xs },
  panel: { flex: 1 },
  top: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    flexWrap: 'wrap',
    gap: space.md,
  },
  message: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.xl,
  },
  centred: { textAlign: 'center', maxWidth: 560 },
  actions: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'center',
    gap: space.md,
  },
  coming: { width: '100%', maxWidth: 760 },
  player: { flex: 1, gap: space.md },
  // Out to the edge of the panel, so that the scroll bar is not beside the words
  scroll: { marginHorizontal: -space.xl },
  words: {
    flexGrow: 1,
    justifyContent: 'center',
    width: '100%',
    maxWidth: 760 + 2 * space.xl,
    alignSelf: 'center',
    gap: space.md,
    paddingHorizontal: space.xl,
    paddingVertical: FADE,
  },
  progress: {
    width: '100%',
    maxWidth: 760,
    alignSelf: 'center',
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md,
  },
  time: { fontVariant: ['tabular-nums'] },
  track: {
    flex: 1,
    height: 8,
    borderRadius: 4,
    overflow: 'hidden',
    backgroundColor: 'rgba(255, 255, 255, 0.3)',
  },
  done: { height: 8, backgroundColor: '#FFFFFF' },
  controls: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.xl,
  },
});
