import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Button } from '@/components/Button';
import { IconButton } from '@/components/IconButton';
import { Loading } from '@/components/Loading';
import { Notice } from '@/components/Notice';
import { Screen } from '@/components/Screen';
import { Text } from '@/components/Text';
import {
  AddBlurt,
  NEW_SESSION,
  NewSession,
  SessionList,
  sessionKey,
  SessionView,
  TypeSheet,
  useSessions,
} from '@/features/journal';
import { BookShelf } from '@/features/reading-session';
import { APP_NAME } from '@/lib/appName';
import { useTranslation } from '@/lib/i18n';
import { openRecap, startTalking } from '@/lib/stage';
import { radius, space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

const addBook = () => router.push('/add-book');

export default function Journal() {
  const { t } = useTranslation();
  const { at } = useLocalSearchParams<{ at?: string }>();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const wide = useIsWide();
  const [typing, setTyping] = useState(false);
  const { book, books, sessions, open, starting, title, loading, failed, retry } =
    useSessions(at);

  if (loading) return <Loading>{t('loading.journal')}</Loading>;
  if (failed) {
    return (
      <Screen title={t('menu.journal')}>
        <Notice action={{ label: t('common.tryAgain'), onPress: retry }}>
          {t('problem.journalFailed')}
        </Notice>
      </Screen>
    );
  }
  if (!book) {
    return (
      <Screen title={t('menu.journal')}>
        <Notice action={{ label: t('book.add'), onPress: addBook }}>
          {t('journal.noBooks')}
        </Notice>
      </Screen>
    );
  }

  const openSession = (key: string) =>
    wide
      ? router.setParams({ at: key })
      : router.push({ pathname: '/session', params: { at: key } });
  // New words go to the newest session, so show that one
  const showNewest = () => router.setParams({ at: '' });

  const empty = (
    <>
      <Notice
        action={{ label: APP_NAME, onPress: () => startTalking(wide) }}
        other={{ label: t('talk.typeInstead'), onPress: () => setTyping(true) }}
      >
        {t('journal.nothing')}
      </Notice>
      {typing && (
        <TypeSheet
          book={book}
          onClose={() => setTyping(false)}
          onSaid={() => !wide && router.push('/session')}
        />
      )}
    </>
  );
  const list = (
    <>
      <View style={styles.header}>
        <Text role="heading" size={wide ? 'display' : 'title'} weight="medium">
          {t('menu.journal')}
        </Text>
        <IconButton icon="plus" label={t('book.add')} onPress={addBook} />
      </View>
      <BookShelf books={books} current={book} />
      {sessions.length > 0 && (
        <>
          <Button
            // Beside an open session, the mic below it stays the main thing
            kind={wide ? 'soft' : 'solid'}
            icon="compose"
            label={t('journal.new')}
            onPress={() => openSession(NEW_SESSION)}
          />
          <Text role="heading" size="heading" weight="medium">
            {t('journal.sessions')}
          </Text>
        </>
      )}
      <SessionList
        sessions={sessions}
        selected={open && !starting ? sessionKey(open) : undefined}
        onOpen={openSession}
      />
    </>
  );

  if (!wide) {
    return (
      <ScrollView
        style={{ backgroundColor: theme.background }}
        contentContainerStyle={[
          styles.phone,
          { paddingTop: insets.top + space.xl, paddingBottom: space.xxl * 2 },
        ]}
      >
        {list}
        {sessions.length === 0 && empty}
      </ScrollView>
    );
  }
  return (
    <View style={[styles.wide, { backgroundColor: theme.background }]}>
      <ScrollView style={styles.side} contentContainerStyle={styles.sideContent}>
        {list}
      </ScrollView>
      <View
        style={[styles.open, { backgroundColor: theme.card, borderColor: theme.line }]}
      >
        {starting || open ? (
          <>
            <View style={styles.openHeader}>
              <View style={styles.openTitle}>
                <Text role="heading" size="title" weight="medium">
                  {title}
                </Text>
                <Text color={theme.muted} numberOfLines={1}>
                  {book.title}
                </Text>
              </View>
              {!starting && (
                <Button
                  kind="soft"
                  icon="play"
                  label={t('home.lastTime')}
                  onPress={() => openRecap(true)}
                />
              )}
            </View>
            {starting || !open ? (
              <NewSession book={book} onSaid={showNewest} />
            ) : (
              <>
                <SessionView
                  key={sessionKey(open)}
                  book={book}
                  session={open}
                  onTalk={(options) => startTalking(true, options)}
                />
                <View style={[styles.add, { borderColor: theme.line }]}>
                  <AddBlurt
                    key={sessionKey(open)}
                    book={book}
                    session={open}
                    newest={open === sessions[0]}
                    onSaid={showNewest}
                  />
                </View>
              </>
            )}
          </>
        ) : (
          <View style={styles.empty}>{empty}</View>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  phone: { paddingHorizontal: space.xl, gap: space.lg },
  wide: { flex: 1, flexDirection: 'row', gap: space.xl, padding: space.xl },
  side: { flexGrow: 0, width: 344 },
  sideContent: { gap: space.lg, paddingTop: space.md },
  open: { flex: 1, minWidth: 0, borderWidth: 2, borderRadius: radius.stage },
  openHeader: {
    paddingTop: space.xl,
    paddingHorizontal: space.xl,
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    gap: space.md,
  },
  openTitle: { flexGrow: 1, flexShrink: 1, minWidth: 200 },
  add: {
    paddingTop: space.lg,
    paddingBottom: space.md,
    paddingHorizontal: space.xl,
    borderTopWidth: 2,
  },
  empty: { padding: space.xl },
});
