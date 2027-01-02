import { router, useNavigation } from 'expo-router';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  useWindowDimensions,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { AddBookButton } from '@/components/AddBookButton';
import { BookCover, coverHeight } from '@/components/BookCover';
import { GlassButton } from '@/components/GlassButton';
import { Icon } from '@/components/Icon';
import { Loading } from '@/components/Loading';
import { Notice } from '@/components/Notice';
import { ProgressLine } from '@/components/ProgressLine';
import { Screen } from '@/components/Screen';
import { Silk, SilkStage } from '@/components/Silk';
import { TalkButton } from '@/components/TalkButton';
import { Text } from '@/components/Text';
import { TourSpot } from '@/components/Tour';
import { TalkPanel, TypeInstead } from '@/features/journal';
import { AskToLogIn } from '@/features/login';
import { FirstSteps, useFirstSteps, useHomeTour } from '@/features/onboarding';
import { RecapPanel } from '@/features/recap';
import type { Book } from '@/lib/api/types';
import { APP_NAME } from '@/lib/appName';
import { currentBookId } from '@/lib/currentBook';
import { useTranslation } from '@/lib/i18n';
import { nothingSaidYet } from '@/lib/journal';
import { useCurrentBook, useEntries } from '@/lib/queries';
import { askToTalk, closeRecap, openRecap, startTalking, useStage } from '@/lib/stage';
import { radius, space, squareCorner, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

export default function Home() {
  const { t } = useTranslation();
  const wide = useIsWide();
  const { book, books } = useCurrentBook();
  const first = useFirstSteps();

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
  if (!book || first) return <FirstSteps book={book} />;
  return wide ? (
    <WideHome book={book} books={books.data ?? []} />
  ) : (
    <PhoneHome book={book} />
  );
}

const ALSO_READING = 3;

function WideHome({ book, books }: { book: Book; books: Book[] }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const { mode } = useStage();
  const navigation = useNavigation();
  const { height } = useWindowDimensions();
  useHomeTour({ hasRecap: book.entry_count > 0, loading: false });
  const cover = Math.round(Math.min(200, Math.max(110, height * 0.23)));
  const others = books.filter(({ id }) => id !== book.id).slice(0, ALSO_READING);

  return (
    <View style={[styles.wide, { backgroundColor: theme.background }]}>
      <ScrollView style={styles.side} contentContainerStyle={styles.sideContent}>
        <View style={styles.book}>
          <View style={styles.cover}>
            <BookCover title={book.title} url={book.cover_url} width={cover} />
            <ProgressLine book={book} width={cover} />
          </View>
          <View>
            <Text size="small" weight="semibold" color={theme.accent}>
              {t('home.currentlyReading')}
            </Text>
            <Text role="heading" size="title" weight="medium" style={styles.bookTitle}>
              {book.title}
            </Text>
            {book.author !== '' && <Text color={theme.muted}>{book.author}</Text>}
          </View>
          <AddBookButton kind="words" />
        </View>
        <AskToLogIn />
        {others.length > 0 && (
          <View style={styles.also}>
            <Text size="small" weight="medium" color={theme.muted}>
              {t('home.alsoReading')}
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
            </View>
          </View>
        )}
      </ScrollView>
      <SilkStage
        style={[styles.stage, styles.rounded]}
        aria-label={APP_NAME}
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
                <View style={styles.wideRecap}>
                  <TourSpot spot="recap" style={styles.chip}>
                    <GlassButton
                      icon="play"
                      label={t('home.lastTime')}
                      onPress={() => openRecap(true)}
                    />
                  </TourSpot>
                  <Text size="small" color="#FFFFFF">
                    {t('home.fromYourWords')}
                  </Text>
                </View>
              )
            }
          />
        )}
      </SilkStage>
    </View>
  );
}

/** On a lower phone the cover makes room for the mic */
const ROOM_FOR_COVER = 600;
/** Below this the question to log in would push the mic off the page. It is in Settings too */
const ROOM_FOR_QUESTION = 740;
/** How much of the + is on the cover. The rest hangs over its corner, above the progress line */
const ON_COVER = { across: 28, down: 38 };

/**
 * One book, and two things to do: hear what they said last time, and talk. The mic is the largest
 * thing, and typing is a quiet line below it, so that nobody takes Blurt for a place to write
 */
function PhoneHome({ book }: { book: Book }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const { height } = useWindowDimensions();
  const entries = useEntries(book.id);
  const cover = Math.round(Math.min(150, Math.max(72, height * 0.2 - 62)));
  const hasCover = height >= ROOM_FOR_COVER;
  const said = Boolean(entries.data?.length);
  useHomeTour({ hasRecap: said, loading: entries.isPending });

  return (
    <ScrollView
      style={{ backgroundColor: theme.background }}
      contentContainerStyle={[styles.phone, { paddingTop: insets.top + space.xl }]}
    >
      {height >= ROOM_FOR_QUESTION && <AskToLogIn />}
      <View style={styles.phoneMiddle}>
        <View>
          <Pressable
            role="button"
            aria-label={`${book.title}. ${t('menu.journal')}`}
            onPress={() => router.navigate('/journal')}
            style={({ pressed }) => [styles.phoneBook, pressed && styles.pressed]}
          >
            <View style={styles.cover}>
              {hasCover && (
                <BookCover title={book.title} url={book.cover_url} width={cover} />
              )}
              <ProgressLine book={book} width={cover} />
            </View>
            <View>
              <Text
                size="small"
                weight="semibold"
                color={theme.accent}
                style={styles.centred}
              >
                {t('home.currentlyReading')}
              </Text>
              <Text
                role="heading"
                size="heading"
                weight="medium"
                numberOfLines={2}
                style={styles.centred}
              >
                {book.title}
              </Text>
            </View>
          </Pressable>
          {/* Takes no room of its own, so that it never pushes the mic down */}
          {hasCover ? (
            <View
              style={[
                styles.onCover,
                {
                  top: coverHeight(cover) - ON_COVER.down,
                  marginLeft: cover / 2 - ON_COVER.across,
                },
              ]}
            >
              <AddBookButton kind="badge" />
            </View>
          ) : (
            <View style={styles.corner}>
              <AddBookButton />
            </View>
          )}
        </View>
        {said && (
          <TourSpot spot="recap" style={styles.recapSilk}>
            <Pressable
              role="button"
              aria-label={`${t('home.lastTime')}. ${t('home.fromYourWords')}`}
              onPress={() => openRecap(false)}
              style={({ pressed }) => [styles.recap, pressed && styles.pressed]}
            >
              <Silk style={[StyleSheet.absoluteFill, styles.recapSilk]} />
              <View style={styles.play}>
                <Icon name="play" color={theme.silk[3]} strokeWidth={2.6} />
              </View>
              <View style={styles.fill}>
                <Text weight="medium" size="heading" color="#FFFFFF">
                  {t('home.lastTime')}
                </Text>
                <Text size="small" color="#FFFFFF">
                  {t('home.fromYourWords')}
                </Text>
              </View>
            </Pressable>
          </TourSpot>
        )}
      </View>
      <View style={styles.phoneAsk}>
        <View>
          <Text role="heading" size="title" weight="medium" style={styles.centred}>
            {t('talk.question')}
          </Text>
          {nothingSaidYet(book) && (
            <Text color={theme.muted} style={styles.centred}>
              {t('talk.example')}
            </Text>
          )}
        </View>
        <TalkButton kind="big" onTour onPress={() => startTalking(false)} />
        <TypeInstead book={book} kind="sheet" onSaid={() => router.push('/session')} />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  centred: { textAlign: 'center' },
  pressed: { opacity: 0.7 },
  rounded: { borderRadius: radius.stage },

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
  cover: { gap: space.sm },
  wideRecap: { gap: space.sm },
  chip: { alignSelf: 'flex-start', borderRadius: radius.md },
  bookTitle: { lineHeight: 38 },
  also: { gap: space.sm },
  others: { flexDirection: 'row', alignItems: 'center', gap: space.md },

  phone: {
    flexGrow: 1,
    paddingHorizontal: space.xl,
    paddingBottom: space.lg,
    gap: space.lg,
  },
  phoneMiddle: { flexGrow: 1, justifyContent: 'center', gap: space.xl },
  phoneAsk: { gap: space.md },
  phoneBook: { alignItems: 'center', gap: space.lg },
  onCover: { position: 'absolute', left: '50%' },
  corner: { position: 'absolute', top: -space.lg, right: -space.sm },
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
});
