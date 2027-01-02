import { router, useLocalSearchParams, useNavigation } from 'expo-router';
import { useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { AddBookButton } from '@/components/AddBookButton';
import { Button } from '@/components/Button';
import { Loading } from '@/components/Loading';
import { Notice } from '@/components/Notice';
import { Screen } from '@/components/Screen';
import { Text } from '@/components/Text';
import {
  NEW_SESSION,
  OpenSession,
  SessionList,
  sessionKey,
  TypeSheet,
  useSessions,
} from '@/features/journal';
import { BookShelf } from '@/features/reading-session';
import { RecapPanel } from '@/features/recap';
import type { Recap } from '@/lib/api/types';
import { APP_NAME } from '@/lib/appName';
import { useTranslation } from '@/lib/i18n';
import { startTalking } from '@/lib/stage';
import { space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

const addBook = () => router.push('/add-book');

export default function Journal() {
  const { t } = useTranslation();
  const { at } = useLocalSearchParams<{ at?: string }>();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const wide = useIsWide();
  const navigation = useNavigation<{ setParams: (params: { at: string }) => void }>();
  const [typing, setTyping] = useState(false);
  /** The recap plays in place of the session, on a wide screen */
  const [listening, setListening] = useState<Recap['scope'] | null>(null);
  const shelf = useSessions(at);
  const { book, books, sessions, open, starting, recent, title } = shelf;

  if (shelf.loading) return <Loading>{t('loading.journal')}</Loading>;
  if (shelf.failed) {
    return (
      <Screen title={t('menu.journal')}>
        <Notice action={{ label: t('common.tryAgain'), onPress: shelf.retry }}>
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

  const openSession = (key: string) => {
    setListening(null);
    if (wide) router.setParams({ at: key });
    else router.push({ pathname: '/session', params: { at: key } });
  };
  const playWholeBook = () =>
    wide
      ? setListening('whole_book')
      : router.push({ pathname: '/recap', params: { scope: 'whole_book' } });
  // New words go to the newest session, so show that one. Not with `router`, because they may
  // have opened another page to stop, and then that page would get it
  const showNewest = () => navigation.setParams({ at: '' });

  const empty = (
    <>
      <Notice
        action={{ label: APP_NAME, onPress: () => startTalking(false) }}
        other={{ label: t('talk.typeInstead'), onPress: () => setTyping(true) }}
      >
        {t('journal.nothing')}
      </Notice>
      {typing && (
        <TypeSheet
          book={book}
          onClose={() => setTyping(false)}
          onSaid={() => router.push('/session')}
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
        <AddBookButton />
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
          {shelf.hasWholeBook && (
            <Button
              kind="soft"
              icon="play"
              label={t('recap.whole')}
              onPress={playWholeBook}
            />
          )}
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
      <OpenSession
        book={book}
        sessions={sessions}
        open={starting ? undefined : open}
        recent={recent}
        title={title}
        place={`${book.id} ${at ?? ''}`}
        listening={listening}
        onListen={setListening}
        recap={(onTalk) => (
          <RecapPanel
            key={book.id}
            book={book}
            scope={listening ?? undefined}
            onScope={setListening}
            onClose={() => setListening(null)}
            onTalk={onTalk}
          />
        )}
        onSaid={showNewest}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  phone: { paddingHorizontal: space.xl, gap: space.lg },
  wide: { flex: 1, flexDirection: 'row', gap: space.xl, padding: space.xl },
  side: { flexGrow: 0, width: 344 },
  sideContent: { gap: space.lg, paddingTop: space.md },
});
