import { useState, type ReactNode } from 'react';
import { StyleSheet, useWindowDimensions, View } from 'react-native';

import { GlassButton } from '@/components/GlassButton';
import { Icon } from '@/components/Icon';
import { RoundButton } from '@/components/RoundButton';
import { Skeleton, SkeletonLines } from '@/components/Skeleton';
import { Text } from '@/components/Text';
import { messageForUnsent } from '@/features/journal';
import { canPlayLater, messageForRecap, Spoken } from '@/features/recap';
import { ApiError } from '@/lib/api/client';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { canRetry, send, type Unsent } from '@/lib/outbox';
import { useRecap, useRecapSound, type PlayableRecap } from '@/lib/queries';
import { space, squareCorner, useTheme } from '@/lib/theme';

import { Page } from './Page';
import { WordsCard } from './WordsCard';

const PLAY = 108;
/** On a low screen their words make room for Play */
const LOW = 700;

type Done = (kind: 'light' | 'glass') => ReactNode;
type Props = {
  book: Book;
  /** What they just said, until the backend has written it down */
  unsent: Unsent | undefined;
  /** Their own words, once they are written down */
  words: string | undefined;
  done: Done;
};

/**
 * The recap of what they said a moment ago. It takes some seconds to write it all down and to
 * speak it, so their own words come first, and Play as soon as it can play at once.
 */
export function OwnRecap({ book, unsent, words, done }: Props) {
  if (unsent) return <OnItsWay unsent={unsent} done={done} />;
  return <Written book={book} words={words ?? ''} done={done} />;
}

function OnItsWay({ unsent, done }: { unsent: Unsent; done: Done }) {
  const { t } = useTranslation();
  const { problem } = unsent;
  if (problem !== null) {
    return (
      <Page
        title={t('steps.reminds')}
        text={t(messageForUnsent(unsent))}
        next={done('light')}
      >
        {canRetry(problem) && (
          <GlassButton
            label={t('common.tryAgain')}
            onPress={() => void send(unsent.id)}
          />
        )}
      </Page>
    );
  }
  return (
    <Page title={t('steps.reminds')} next={done('glass')}>
      <WordsCard>
        <SkeletonLines lines={2} />
      </WordsCard>
      <Coming>{t(messageForUnsent(unsent))}</Coming>
    </Page>
  );
}

function Written({ book, words, done }: { book: Book; words: string; done: Done }) {
  const { t } = useTranslation();
  const recap = useRecap(book, { scope: 'recent' });
  if (recap.data) return <Ready recap={recap.data} words={words} done={done} />;
  if (recap.isError && !recap.isFetching) {
    const code = recap.error instanceof ApiError ? recap.error.code : null;
    return (
      <Page
        title={t('steps.reminds')}
        text={t(messageForRecap(code))}
        next={done('light')}
      >
        {canPlayLater(code) && (
          <GlassButton
            label={t('common.tryAgain')}
            onPress={() => void recap.refetch()}
          />
        )}
      </Page>
    );
  }
  return (
    <Page title={t('steps.reminds')} next={done('glass')}>
      <Quote>{words}</Quote>
      <Coming>{t('recap.preparing')}</Coming>
    </Page>
  );
}

type ReadyProps = { recap: PlayableRecap; words: string; done: Done };

function Ready({ recap, words, done }: ReadyProps) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [playing, setPlaying] = useState(false);
  // Loaded before they ask, so that it plays at once. A sound that fails can be tried again there
  const { isFetching } = useRecapSound(recap);
  if (playing) {
    return (
      <View style={styles.playing}>
        <Spoken recap={recap} />
        <View style={styles.next}>{done('light')}</View>
      </View>
    );
  }
  return (
    <Page title={t('steps.reminds')} next={done('glass')}>
      <Quote>{words}</Quote>
      {isFetching ? (
        <Coming>{t('recap.preparing')}</Coming>
      ) : (
        <View style={styles.spot}>
          <RoundButton
            label={t('recap.play')}
            size={PLAY}
            onPress={() => setPlaying(true)}
          >
            <Icon name="play" size={46} color={theme.silk[3]} />
          </RoundButton>
          <Text weight="medium" color="#FFFFFF">
            {t('recap.play')}
          </Text>
        </View>
      )}
    </Page>
  );
}

function Quote({ children }: { children: string }) {
  const { height } = useWindowDimensions();
  return (
    <WordsCard>
      <Text numberOfLines={height < LOW ? 2 : 5}>{`“${children}”`}</Text>
    </WordsCard>
  );
}

/** It breathes in the place of the Play button, so nothing moves when that comes */
const Coming = ({ children }: { children: string }) => (
  <View style={styles.spot}>
    <Skeleton
      width={PLAY}
      height={PLAY}
      corner={squareCorner(PLAY)}
      color="rgba(255, 255, 255, 0.35)"
    />
    <Text role="status" weight="medium" color="#FFFFFF" style={styles.centred}>
      {children}
    </Text>
  </View>
);

const styles = StyleSheet.create({
  spot: { alignItems: 'center', gap: space.md },
  centred: { textAlign: 'center' },
  playing: { flex: 1, minHeight: 0, gap: space.lg },
  next: { alignItems: 'center' },
});
