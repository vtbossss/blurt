import { router } from 'expo-router';
import { useEffect, useState, type ReactNode } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BookCover } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Expand } from '@/components/Expand';
import { GlassButton } from '@/components/GlassButton';
import { Icon, type IconName } from '@/components/Icon';
import { Logo } from '@/components/Logo';
import { SilkStage } from '@/components/Silk';
import { Text } from '@/components/Text';
import { TalkPanel } from '@/features/journal';
import { AddBook } from '@/features/reading-session';
import { Spoken } from '@/features/recap';
import { sampleRecap } from '@/lib/api/sampleRecaps';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { addSample } from '@/lib/journal';
import { closeRecap, useStage } from '@/lib/stage';
import { radius, space, squareCorner, tapTarget, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { AnyLanguage } from './AnyLanguage';
import { finishFirstSteps, openFirstSteps } from './stepsDone';

const STEPS = ['remember', 'book', 'talk', 'recap'] as const;
type Step = (typeof STEPS)[number];

/**
 * What a new person sees before Home: what it is for, choose your book, talk about it, and
 * hear it next time. There is no way to skip it, so nobody may need sound or a microphone to go on.
 */
export function FirstSteps({ book }: { book: Book | undefined }) {
  const { t } = useTranslation();
  const wide = useIsWide();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const [step, setStep] = useState<Step>('remember');
  const [furthest, setFurthest] = useState(0);
  const [searching, setSearching] = useState(false);
  // The search stays until its book is saved, also when the book is on the shelf already
  const [choosing, setChoosing] = useState(false);
  const [said, setSaid] = useState(false);

  // Their first book must not end this halfway
  useEffect(() => {
    void openFirstSteps();
  }, []);

  // A mic or a recap on another tab leads here too. Nothing may start by itself afterwards
  const { mode, start } = useStage();
  useEffect(() => {
    if (start || mode === 'recap') closeRecap();
  }, [start, mode]);

  const open = (next: Step) => {
    setStep(next);
    setFurthest((before) => Math.max(before, STEPS.indexOf(next)));
    setSearching(false);
    setChoosing(next === 'book' && !book);
  };
  const finish = () => {
    void finishFirstSteps();
    // What they said is waiting for them there
    if (!said) return;
    if (wide) router.navigate({ pathname: '/journal', params: { at: '' } });
    else router.push('/session');
  };

  const bars = <Bars step={step} furthest={furthest} onOpen={open} />;
  const next = (to: Step) => (
    <Button kind="light" label={t('steps.next')} onPress={() => open(to)} />
  );
  const page = {
    remember: () => <Remember next={next('book')} />,
    book: () =>
      book && !choosing ? (
        <YourBook book={book} next={next('talk')} />
      ) : (
        <ChooseBook
          searching={searching}
          onOpen={setSearching}
          onChosen={() => open('talk')}
        />
      ),
    talk: () =>
      book && (
        <TalkPanel
          key={book.id}
          book={book}
          onSaid={() => {
            setSaid(true);
            open('recap');
          }}
          hint={<AnyLanguage />}
          // Not while they talk, or a tap here would end it
          bottom={
            <View style={styles.bottom}>
              <GlassButton label={t('steps.later')} onPress={() => open('recap')} />
              {bars}
            </View>
          }
        />
      ),
    recap: () => <NextTime onDone={finish} />,
  }[step];

  return (
    <View
      style={[
        styles.fill,
        { backgroundColor: theme.background },
        wide && { padding: space.xl },
      ]}
    >
      <SilkStage
        style={[
          styles.stage,
          wide
            ? styles.rounded
            : {
                paddingTop: insets.top + space.xl,
                paddingBottom: insets.bottom + space.lg,
              },
        ]}
      >
        {step !== 'talk' && <Logo onSilk />}
        {page()}
        {step !== 'talk' && <Expand open={!searching}>{bars}</Expand>}
      </SilkStage>
    </View>
  );
}

type BarsProps = { step: Step; furthest: number; onOpen: (step: Step) => void };

/** Shows how short it is, and leads back. It never leads past a step they have not seen */
function Bars({ step, furthest, onOpen }: BarsProps) {
  const { t } = useTranslation();
  const at = STEPS.indexOf(step);
  return (
    <View role="tablist" style={styles.bars}>
      {STEPS.map((one, index) => (
        <Pressable
          key={one}
          role="tab"
          aria-label={t('steps.step', { number: index + 1 })}
          aria-selected={index === at}
          disabled={index > furthest}
          onPress={() => onOpen(one)}
          style={styles.bar}
        >
          <Text
            size="small"
            weight="semibold"
            color="#FFFFFF"
            style={index !== at && styles.quiet}
          >
            {`${index + 1}`}
          </Text>
          <View style={[styles.line, index > at && styles.ahead]} />
        </Pressable>
      ))}
    </View>
  );
}

type PageProps = {
  title: string;
  text?: string;
  above: ReactNode;
  children?: ReactNode;
  /** The way on. It stays in view, also when the words are taller than the screen */
  next: ReactNode;
};

function Page({ title, text, above, children, next }: PageProps) {
  const wide = useIsWide();
  return (
    <>
      <ScrollView style={styles.fill} contentContainerStyle={styles.page}>
        {above}
        <Text
          role="heading"
          size={wide ? 'hero' : 'title'}
          weight="medium"
          color="#FFFFFF"
          style={styles.centred}
        >
          {title}
        </Text>
        {text !== undefined && (
          <Text size={wide ? 'heading' : 'body'} color="#FFFFFF" style={styles.centred}>
            {text}
          </Text>
        )}
        {children}
      </ScrollView>
      <View style={styles.next}>{next}</View>
    </>
  );
}

const TILE = 76;

/** A white square, like the big mic, but only to look at */
function Tile({ icon }: { icon: IconName }) {
  const { theme } = useTheme();
  return (
    <View aria-hidden style={styles.tile}>
      <Icon name={icon} size={40} strokeWidth={1.9} color={theme.silk[3]} />
    </View>
  );
}

/** Read, talk, and it is in the journal */
function Remember({ next }: { next: ReactNode }) {
  const { t } = useTranslation();
  return (
    <Page
      above={
        <View style={styles.tiles}>
          <Tile icon="journal" />
          <Tile icon="mic" />
          <Tile icon="page" />
        </View>
      }
      title={t('steps.remember')}
      text={t('steps.what')}
      next={next}
    />
  );
}

/** They have chosen already, and came back */
function YourBook({ book, next }: { book: Book; next: ReactNode }) {
  const { t } = useTranslation();
  return (
    <Page
      above={<BookCover title={book.title} url={book.cover_url} width={130} />}
      title={book.title}
      text={t('home.currentlyReading')}
      next={next}
    />
  );
}

/** On a lower page the question makes room for the books */
const ROOM_FOR_QUESTION = 560;
/** Below this the page scrolls after all, or no book fits */
const LOWEST = 440;

type ChooseBookProps = {
  searching: boolean;
  onOpen: (open: boolean) => void;
  onChosen: () => void;
};

/** Nobody can talk about a book before there is one */
function ChooseBook({ searching, onOpen, onChosen }: ChooseBookProps) {
  const { t } = useTranslation();
  const wide = useIsWide();
  const [height, setHeight] = useState(0);
  return (
    <ScrollView
      style={styles.fill}
      keyboardShouldPersistTaps="handled"
      onLayout={({ nativeEvent }) => setHeight(nativeEvent.layout.height)}
      contentContainerStyle={[
        styles.choose,
        // Only the books scroll. The question and the search stay where they are
        searching && height > 0 && { height: Math.max(height, LOWEST) },
      ]}
    >
      {/* While someone looks for a book, the page makes room for the books */}
      <Expand open={!searching || height >= ROOM_FOR_QUESTION}>
        <Text
          role="heading"
          size={wide ? 'hero' : 'display'}
          weight="medium"
          color="#FFFFFF"
          style={[styles.centred, styles.question]}
        >
          {t('home.question')}
        </Text>
      </Expand>
      <AddBook onSilk onOpen={onOpen} onAdded={onChosen} />
      <Expand open={!searching}>
        <View style={styles.sample}>
          <GlassButton
            icon="journal"
            label={t('home.trySample')}
            onPress={() => void addSample().then(onChosen)}
          />
        </View>
      </Expand>
    </ScrollView>
  );
}

/** The recap comes on another day, so show both days, and let them hear one now */
function NextTime({ onDone }: { onDone: () => void }) {
  const { t } = useTranslation();
  const [recap, setRecap] = useState<ReturnType<typeof sampleRecap> | null>(null);
  const done = <Button kind="light" label={t('steps.done')} onPress={onDone} />;
  if (recap) {
    return (
      <View style={styles.playing}>
        <Spoken recap={recap} />
        <View style={styles.next}>{done}</View>
      </View>
    );
  }
  return (
    <Page
      above={
        <View style={styles.tiles}>
          <Day icon="mic" name={t('time.today')} />
          <View aria-hidden style={styles.between} />
          <Day icon="play" name={t('steps.nextTime')} />
        </View>
      }
      title={t('steps.reminds')}
      text={t('steps.hear')}
      next={done}
    >
      <GlassButton
        icon="play"
        label={t('steps.play')}
        onPress={() => setRecap(sampleRecap())}
      />
    </Page>
  );
}

const Day = ({ icon, name }: { icon: IconName; name: string }) => (
  <View style={styles.day}>
    <Tile icon={icon} />
    <Text weight="semibold" color="#FFFFFF" style={styles.centred}>
      {name}
    </Text>
  </View>
);

const styles = StyleSheet.create({
  fill: { flex: 1 },
  stage: { flex: 1, padding: space.xl, gap: space.md },
  rounded: { borderRadius: radius.stage },
  centred: { textAlign: 'center', maxWidth: 900 },

  page: {
    flexGrow: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.lg,
    paddingVertical: space.lg,
  },
  playing: { flex: 1, minHeight: 0, gap: space.lg },
  next: { alignItems: 'center' },
  bottom: { alignItems: 'center', gap: space.md },

  tiles: { flexDirection: 'row', gap: space.lg, paddingBottom: space.md },
  tile: {
    width: TILE,
    height: TILE,
    borderRadius: squareCorner(TILE),
    backgroundColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
  },
  day: { width: 104, alignItems: 'center', gap: space.sm },
  between: {
    width: 32,
    height: 4,
    marginTop: TILE / 2 - 2,
    borderRadius: 2,
    backgroundColor: 'rgba(255, 255, 255, 0.6)',
  },

  choose: { flexGrow: 1, alignItems: 'center', justifyContent: 'center' },
  question: { alignSelf: 'center', paddingBottom: space.xl },
  sample: { alignItems: 'center', paddingTop: space.xl },

  bars: {
    maxWidth: '100%',
    flexDirection: 'row',
    justifyContent: 'center',
    gap: space.sm,
  },
  bar: {
    flexShrink: 1,
    width: 76,
    minHeight: tapTarget,
    alignItems: 'center',
    justifyContent: 'center',
  },
  quiet: { opacity: 0.8 },
  line: { width: '100%', height: 6, borderRadius: 3, backgroundColor: '#FFFFFF' },
  ahead: { opacity: 0.35 },
});
