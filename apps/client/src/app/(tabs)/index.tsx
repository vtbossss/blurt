import { router, useNavigation } from 'expo-router';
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
import { GlassButton } from '@/components/GlassButton';
import { Icon } from '@/components/Icon';
import { IconButton } from '@/components/IconButton';
import { Loading } from '@/components/Loading';
import { Notice } from '@/components/Notice';
import { Screen } from '@/components/Screen';
import { Silk, SilkStage } from '@/components/Silk';
import { Text } from '@/components/Text';
import { TalkPanel } from '@/features/journal';
import { FirstSteps, useFirstSteps } from '@/features/onboarding';
import { RecapPanel } from '@/features/recap';
import type { Book } from '@/lib/api/types';
import { APP_NAME } from '@/lib/appName';
import { currentBookId } from '@/lib/currentBook';
import { useTranslation } from '@/lib/i18n';
import { nothingSaidYet } from '@/lib/journal';
import { useCurrentBook, useEntries } from '@/lib/queries';
import { askToTalk, closeRecap, openRecap, useStage } from '@/lib/stage';
import { radius, space, squareCorner, useTheme } from '@/lib/theme';
import { dayOf } from '@/lib/time';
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
                <View style={styles.chip}>
                  <GlassButton
                    icon="play"
                    label={t('home.lastTime')}
                    onPress={() => openRecap(true)}
                  />
                </View>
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
        </View>
      </View>
      {last && (
        <>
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
                {dayOf(last.created_at)}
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
        {nothingSaidYet(book) && (
          <Text color={theme.muted} style={styles.centred}>
            {t('talk.example')}
          </Text>
        )}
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
  chip: { alignSelf: 'flex-start' },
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
