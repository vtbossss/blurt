import { useEffect, useState, type ReactNode } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BookCover } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Expand } from '@/components/Expand';
import { GlassButton } from '@/components/GlassButton';
import { Icon } from '@/components/Icon';
import { Logo } from '@/components/Logo';
import { RoundButton } from '@/components/RoundButton';
import { SilkStage } from '@/components/Silk';
import { Text } from '@/components/Text';
import { TalkPanel } from '@/features/journal';
import { AddBook } from '@/features/reading-session';
import { Spoken } from '@/features/recap';
import { sampleRecap } from '@/lib/api/sampleRecaps';
import { isSampleEntry } from '@/lib/api/sample';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { addSample, onlySample } from '@/lib/journal';
import { useUnsent } from '@/lib/outbox';
import { useEntries } from '@/lib/queries';
import { closeRecap, useStage } from '@/lib/stage';
import { radius, space, tapTarget, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { AnyLanguage } from './AnyLanguage';
import { OwnRecap } from './OwnRecap';
import { Page } from './Page';
import { finishFirstSteps, openFirstSteps } from './stepsDone';
import { showTourAgain } from './tourSeen';
import { WordsCard } from './WordsCard';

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
  // Home comes next, with a tour of the real buttons
  const finish = () => void showTourAgain().then(finishFirstSteps);

  const sample = book !== undefined && onlySample(book.id);
  // The talk panel fills the page, with the bars inside it
  const talking = step === 'talk' && !sample;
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
      book &&
      (sample ? (
        <LastEntry book={book} next={next('recap')} />
      ) : (
        <TalkPanel
          key={book.id}
          book={book}
          onSaid={() => open('recap')}
          hint={<AnyLanguage />}
          // Not while they talk, or a tap here would end it
          bottom={
            <View style={styles.bottom}>
              <GlassButton label={t('steps.later')} onPress={() => open('recap')} />
              {bars}
            </View>
          }
        />
      )),
    recap: () =>
      book &&
      (sample ? (
        <RecapFirst onDone={finish} />
      ) : (
        <NextTime book={book} onDone={finish} />
      )),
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
        {!talking && <Logo onSilk />}
        {page()}
        {!talking && <Expand open={!searching}>{bars}</Expand>}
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
          <View style={[styles.line, index > at && styles.ahead]} />
        </Pressable>
      ))}
    </View>
  );
}

function Remember({ next }: { next: ReactNode }) {
  const { t } = useTranslation();
  return <Page title={t('steps.remember')} text={t('steps.what')} next={next} />;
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
  const trySample = () => void addSample().then(onChosen);
  return (
    <>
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
            <GlassButton label={t('home.trySample')} onPress={trySample} />
          </View>
        </Expand>
      </ScrollView>
      {/* Someone without a book in mind goes on too, with the sample book */}
      <Expand open={!searching}>
        <View style={styles.next}>
          <Button kind="light" label={t('steps.next')} onPress={trySample} />
        </View>
      </Expand>
    </>
  );
}

/** The recap of what they said. Only someone who said nothing hears an example */
function NextTime({ book, onDone }: { book: Book; onDone: () => void }) {
  const { t } = useTranslation();
  const said = useEntries(book.id).data?.find(({ id }) => !isSampleEntry(id));
  const last = useUnsent(book.id).at(-1);
  // An old one that could not be sent must not hide what they said just now
  const unsent = last && (!said || last.created_at > said.created_at) ? last : undefined;
  if (said || unsent) {
    return (
      <OwnRecap
        // Talking again needs a new recap
        key={said?.id}
        book={book}
        unsent={unsent}
        words={said?.transcript_shown}
        done={(kind) => <Done kind={kind} onPress={onDone} />}
      />
    );
  }
  return (
    <Hear onDone={onDone} label={t('steps.sample')}>
      {(play) => (
        <Page
          title={t('steps.reminds')}
          text={t('steps.hear')}
          next={<Done kind="light" onPress={onDone} />}
        >
          <GlassButton icon="play" label={t('steps.play')} onPress={play} />
        </Page>
      )}
    </Hear>
  );
}

/**
 * Few people have read the sample book, so nobody asks them to talk about it. They see what
 * someone comes back to instead: first what was said last time, and then the recap.
 */
function LastEntry({ book, next }: { book: Book; next: ReactNode }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const last = useEntries(book.id).data?.[0];
  return (
    <Page title={t('steps.lastEntry')} next={next}>
      <WordsCard>
        <View style={styles.entryBook}>
          <BookCover title={book.title} url={book.cover_url} width={48} />
          <View style={styles.entryWords}>
            <Text size="small" weight="semibold" color={theme.accent}>
              {t('steps.sample')}
            </Text>
            <Text weight="semibold">{book.title}</Text>
          </View>
        </View>
        {last && <Text>{`“${last.transcript_shown}”`}</Text>}
      </WordsCard>
    </Page>
  );
}

function RecapFirst({ onDone }: { onDone: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <Hear onDone={onDone}>
      {(play) => (
        <Page title={t('steps.recapFirst')} next={<Done kind="glass" onPress={onDone} />}>
          <RoundButton label={t('recap.play')} size={108} onPress={play}>
            <Icon name="play" size={46} color={theme.silk[3]} />
          </RoundButton>
        </Page>
      )}
    </Hear>
  );
}

type DoneProps = { kind: 'light' | 'glass'; onPress: () => void };

/** Quiet while there is something better to do on the page */
function Done({ kind, onPress }: DoneProps) {
  const { t } = useTranslation();
  return kind === 'light' ? (
    <Button kind="light" label={t('steps.done')} onPress={onPress} />
  ) : (
    <GlassButton label={t('steps.done')} onPress={onPress} />
  );
}

type HearProps = {
  onDone: () => void;
  /** Says whose recap this is, if the page before did not */
  label?: string;
  children: (play: () => void) => ReactNode;
};

/** A page that turns into the sample recap when they ask for it */
function Hear({ onDone, label, children }: HearProps) {
  const [recap, setRecap] = useState<ReturnType<typeof sampleRecap> | null>(null);
  if (!recap) return children(() => setRecap(sampleRecap()));
  return (
    <View style={styles.playing}>
      {label !== undefined && (
        <Text weight="semibold" color="#FFFFFF" style={styles.centred}>
          {label}
        </Text>
      )}
      <Spoken recap={recap} />
      <View style={styles.next}>
        <Done kind="light" onPress={onDone} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  stage: { flex: 1, padding: space.xl, gap: space.md },
  rounded: { borderRadius: radius.stage },
  centred: { textAlign: 'center', maxWidth: 900 },

  entryBook: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  entryWords: { flex: 1 },
  playing: { flex: 1, minHeight: 0, gap: space.lg },
  next: { alignItems: 'center' },
  bottom: { alignItems: 'center', gap: space.md },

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
  line: { width: '100%', height: 6, borderRadius: 3, backgroundColor: '#FFFFFF' },
  ahead: { opacity: 0.35 },
});
