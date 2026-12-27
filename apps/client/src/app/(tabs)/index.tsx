import { router, useNavigation } from 'expo-router';
import { useState } from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  useWindowDimensions,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BookCover } from '@/components/BookCover';
import { Card } from '@/components/Card';
import { Expand } from '@/components/Expand';
import { GlassButton } from '@/components/GlassButton';
import { Icon } from '@/components/Icon';
import { IconButton } from '@/components/IconButton';
import { Loading } from '@/components/Loading';
import { Notice } from '@/components/Notice';
import { Screen } from '@/components/Screen';
import { Silk, SilkStage } from '@/components/Silk';
import { Text } from '@/components/Text';
import { TourSpot } from '@/components/Tour';
import { TalkPanel } from '@/features/journal';
import { useHomeTour } from '@/features/onboarding';
import { AddBook, PlaceChip } from '@/features/reading-session';
import { RecapPanel } from '@/features/recap';
import type { Book } from '@/lib/api/types';
import { currentBookId } from '@/lib/currentBook';
import { useTranslation } from '@/lib/i18n';
import { addSample } from '@/lib/journal';
import { chapterLabel } from '@/lib/place';
import { useCurrentBook, useEntries } from '@/lib/queries';
import { askToTalk, closeRecap, openRecap, useStage } from '@/lib/stage';
import { radius, space, squareCorner, useTheme } from '@/lib/theme';
import { dayOf } from '@/lib/time';
import { useIsWide } from '@/lib/useIsWide';

export default function Home() {
  const { t } = useTranslation();
  const wide = useIsWide();
  const { book, books } = useCurrentBook();

  if (books.isPending) return <Loading>{t('loading.books')}</Loading>;
  if (books.isError) {
    return (
      <Screen title="Blurt">
        <Notice action={{ label: t('common.tryAgain'), onPress: books.refetch }}>
          {t('problem.booksFailed')}
        </Notice>
      </Screen>
    );
  }
  if (!book) return <FirstBook />;
  return wide ? (
    <WideHome book={book} books={books.data ?? []} />
  ) : (
    <PhoneHome book={book} />
  );
}

/** On a lower page the question makes room for the books */
const ROOM_FOR_QUESTION = 560;
/** Below this the page scrolls after all, or no book fits */
const LOWEST = 440;

/** Nobody can talk about a book before there is one, so ask for it first */
function FirstBook() {
  const { t } = useTranslation();
  const wide = useIsWide();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const [searching, setSearching] = useState(false);
  const [height, setHeight] = useState(0);
  // Hearing a recap shows what Blurt is for faster than words can
  const trySample = () => void addSample().then(() => openRecap(wide));

  return (
    <View
      style={[
        styles.fill,
        { backgroundColor: theme.background },
        wide && { padding: space.xl },
      ]}
    >
      <SilkStage style={[styles.fill, wide && styles.rounded]}>
        <ScrollView
          keyboardShouldPersistTaps="handled"
          onLayout={({ nativeEvent }) => setHeight(nativeEvent.layout.height)}
          contentContainerStyle={[
            styles.first,
            // Only the books scroll. The question and the search stay where they are
            searching && height > 0 && { height: Math.max(height, LOWEST) },
            // The mic in the menu stands out over the page
            !wide && { paddingTop: insets.top + space.xl, paddingBottom: space.xxl * 2 },
          ]}
        >
          {!wide && (
            <Text size="title" weight="medium" color="#FFFFFF">
              Blurt
            </Text>
          )}
          <View style={styles.firstMiddle}>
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
            <Expand open={!searching}>
              <Text color="#FFFFFF" style={[styles.centred, styles.question]}>
                {t('home.intro')}
              </Text>
            </Expand>
            <AddBook onSilk onOpen={setSearching} />
            <Expand open={!searching}>
              <View style={styles.sample}>
                <GlassButton
                  icon="play"
                  label={t('home.trySample')}
                  onPress={trySample}
                />
              </View>
            </Expand>
          </View>
        </ScrollView>
      </SilkStage>
    </View>
  );
}

const ALSO_READING = 3;

function WideHome({ book, books }: { book: Book; books: Book[] }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const { mode } = useStage();
  const navigation = useNavigation();
  const { height } = useWindowDimensions();
  useHomeTour({ hasRecap: book.entry_count > 0 });
  const others = books.filter(({ id }) => id !== book.id).slice(0, ALSO_READING);

  return (
    <View style={[styles.wide, { backgroundColor: theme.background }]}>
      <ScrollView style={styles.side} contentContainerStyle={styles.sideContent}>
        <View style={styles.book}>
          <BookCover
            title={book.title}
            url={book.cover_url}
            width={Math.round(Math.min(200, Math.max(110, height * 0.23)))}
          />
          <View>
            <Text size="small" weight="semibold" color={theme.accent}>
              {t('home.currentlyReading')}
            </Text>
            <Text role="heading" size="title" weight="medium" style={styles.bookTitle}>
              {book.title}
            </Text>
            {book.author !== '' && <Text color={theme.muted}>{book.author}</Text>}
          </View>
          <TourSpot spot="chapter" style={styles.chip}>
            <PlaceChip book={book} />
          </TourSpot>
        </View>
        <View style={styles.also}>
          <Text size="small" weight="medium" color={theme.muted}>
            {others.length > 0 ? t('home.alsoReading') : t('home.readingMore')}
          </Text>
          <View style={styles.others}>
            {others.map((other) => (
              <Pressable
                key={other.id}
                role="button"
                aria-label={other.title}
                onPress={() => currentBookId.set(() => other.id)}
              >
                <BookCover title={other.title} url={other.cover_url} width={54} />
              </Pressable>
            ))}
            <IconButton
              icon="plus"
              label={t('book.add')}
              onPress={() => router.push('/add-book')}
            />
          </View>
        </View>
      </ScrollView>
      <SilkStage
        style={[styles.stage, styles.rounded]}
        aria-label={t('talk.talk')}
        role="region"
      >
        {mode === 'recap' ? (
          <RecapPanel key={book.id} book={book} onClose={closeRecap} onTalk={askToTalk} />
        ) : (
          <TalkPanel
            key={book.id}
            book={book}
            onSaid={() => {
              // They may have opened another tab to stop. Then leave them there
              if (navigation.isFocused())
                router.navigate({ pathname: '/journal', params: { at: '' } });
            }}
            top={
              book.entry_count > 0 && (
                <TourSpot spot="recap" style={styles.chip}>
                  <GlassButton
                    icon="play"
                    label={t('home.lastTime')}
                    onPress={() => openRecap(true)}
                  />
                </TourSpot>
              )
            }
          />
        )}
      </SilkStage>
    </View>
  );
}

function PhoneHome({ book }: { book: Book }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const entries = useEntries(book.id);
  const last = entries.data?.[0];
  useHomeTour({ hasRecap: last !== undefined });

  return (
    <ScrollView
      style={{ backgroundColor: theme.background }}
      contentContainerStyle={[styles.phone, { paddingTop: insets.top + space.xl }]}
    >
      <View style={styles.phoneBook}>
        <BookCover title={book.title} url={book.cover_url} width={76} />
        <View style={styles.phoneWords}>
          <View>
            <Text size="small" weight="semibold" color={theme.accent}>
              {t('home.currentlyReading')}
            </Text>
            <Text role="heading" size="heading" weight="medium" numberOfLines={3}>
              {book.title}
            </Text>
          </View>
          <TourSpot spot="chapter" style={styles.chip}>
            <PlaceChip book={book} />
          </TourSpot>
        </View>
      </View>
      {last && (
        <>
          <TourSpot spot="recap" style={styles.recapSilk}>
            <Pressable
              role="button"
              aria-label={t('home.lastTime')}
              onPress={() => openRecap(false)}
              style={({ pressed }) => [styles.recap, pressed && styles.pressed]}
            >
              <Silk style={[StyleSheet.absoluteFill, styles.recapSilk]} />
              <View style={styles.play}>
                <Icon name="play" color={theme.silk[3]} strokeWidth={2.6} />
              </View>
              <Text weight="medium" size="heading" color="#FFFFFF" style={styles.fill}>
                {t('home.lastTime')}
              </Text>
            </Pressable>
          </TourSpot>
          <Text role="heading" size="heading" weight="medium">
            {t('home.saidLast')}
          </Text>
          <Pressable
            role="button"
            onPress={() => router.push('/session')}
            style={({ pressed }) => pressed && styles.pressed}
          >
            <Card>
              <Text size="heading" weight="medium" numberOfLines={4}>
                {`“${last.transcript_shown}”`}
              </Text>
              <Text size="small" color={theme.muted}>
                {[dayOf(last.created_at), chapterLabel(last.chapter)]
                  .filter(Boolean)
                  .join(', ')}
              </Text>
            </Card>
          </Pressable>
        </>
      )}
      <View style={styles.ask}>
        <Text role="heading" size="title" weight="medium" style={styles.centred}>
          {t('talk.question')}
        </Text>
        <Text color={theme.muted} style={styles.centred}>
          {t('home.tapMic')}
        </Text>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  centred: { textAlign: 'center' },
  pressed: { opacity: 0.7 },
  rounded: { borderRadius: radius.stage },

  first: { flexGrow: 1, padding: space.xl, gap: space.md },
  firstMiddle: {
    flexGrow: 1,
    flexShrink: 1,
    minHeight: 0,
    alignItems: 'center',
    justifyContent: 'center',
  },
  question: { paddingBottom: space.xl },
  sample: { alignItems: 'center', paddingTop: space.xl },

  wide: { flex: 1, flexDirection: 'row', gap: space.xl, padding: space.xl },
  side: { flexGrow: 0, width: 264 },
  sideContent: {
    flexGrow: 1,
    justifyContent: 'space-between',
    gap: space.xl,
    paddingTop: space.md,
  },
  stage: { flex: 1, minWidth: 0, padding: space.xl },
  book: { alignItems: 'flex-start', gap: space.lg },
  chip: { alignSelf: 'flex-start', borderRadius: radius.md },
  bookTitle: { lineHeight: 38 },
  also: { gap: space.sm },
  others: { flexDirection: 'row', alignItems: 'center', gap: space.md },

  phone: {
    flexGrow: 1,
    paddingHorizontal: space.xl,
    paddingBottom: space.xxl * 2,
    gap: space.lg,
  },
  phoneBook: { flexDirection: 'row', alignItems: 'center', gap: space.lg },
  phoneWords: { flex: 1, minWidth: 0, gap: space.sm },
  recap: {
    minHeight: 84,
    padding: space.lg,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.lg,
  },
  recapSilk: { borderRadius: radius.lg },
  play: {
    width: 52,
    height: 52,
    borderRadius: squareCorner(52),
    backgroundColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
  },
  ask: { flexGrow: 1, justifyContent: 'flex-end', paddingTop: space.xl },
});
