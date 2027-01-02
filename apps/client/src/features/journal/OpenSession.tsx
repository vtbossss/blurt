import { useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Notice } from '@/components/Notice';
import { SilkStage } from '@/components/Silk';
import { Text } from '@/components/Text';
import type { Book, Recap } from '@/lib/api/types';
import { APP_NAME } from '@/lib/appName';
import { useTranslation } from '@/lib/i18n';
import { radius, space, useTheme } from '@/lib/theme';

import { AddBlurt } from './AddBlurt';
import { sessionKey, type Session } from './journalItems';
import { NewSession } from './NewSession';
import { SessionView } from './SessionView';
import { TalkStrip, TooShort } from './TalkStrip';
import { TypeSheet } from './TypeSheet';
import { useTalkingHere, type Talking } from './useTalking';

type Props = {
  book: Book;
  sessions: Session[];
  /** Left out for a new session, and for a book with nothing in it */
  open?: Session;
  /** The one that "Where you left off" plays. Only that one has the button */
  recent?: Session;
  title: string;
  /** Changes when they open another book or session */
  place: string;
  /** The recap plays in place of the session */
  listening: Recap['scope'] | null;
  onListen: (scope: Recap['scope'] | null) => void;
  /** The recap itself. Its mic records here too */
  recap: (onTalk: () => void) => ReactNode;
  /** Their words are in the newest session */
  onSaid: () => void;
};

/** Beside the list, on a wide screen: one session, its mic, and the recap. Nothing here leaves the journal */
export function OpenSession(props: Props) {
  const {
    book,
    sessions,
    open,
    recent,
    title,
    place,
    listening,
    onListen,
    recap,
    onSaid,
  } = props;
  const { t } = useTranslation();
  const { theme } = useTheme();
  const talk = useTalkingHere(book, place, onSaid);

  // Leaving stops the sound. The session is there when they come back
  useFocusEffect(useCallback(() => () => onListen(null), [onListen]));
  useEffect(() => () => onListen(null), [place, onListen]);

  const { leave } = talk;
  // Opening the recap while they talk keeps what they said
  useEffect(() => {
    if (listening) leave();
  }, [listening, leave]);

  if (listening) {
    return (
      <SilkStage style={[styles.fill, styles.recap]} aria-label={APP_NAME} role="region">
        {recap(() => {
          onListen(null);
          talk.begin();
        })}
      </SilkStage>
    );
  }
  return (
    <View
      style={[
        styles.fill,
        styles.card,
        { backgroundColor: theme.card, borderColor: theme.line },
      ]}
    >
      {sessions.length === 0 && !title ? (
        <Empty book={book} talk={talk} />
      ) : (
        <>
          <View style={styles.header}>
            <View style={styles.title}>
              <Text role="heading" size="title" weight="medium">
                {title}
              </Text>
              <Text color={theme.muted} numberOfLines={1}>
                {book.title}
              </Text>
            </View>
            {open && open === recent && (
              <Button
                kind="soft"
                icon="play"
                label={t('home.lastTime')}
                onPress={() => onListen('recent')}
              />
            )}
          </View>
          {open ? (
            <>
              <SessionView
                key={sessionKey(open)}
                book={book}
                session={open}
                talking={talk.on}
                onTalk={talk.begin}
              />
              <View style={[styles.add, { borderColor: theme.line }]}>
                <AddBlurt
                  key={sessionKey(open)}
                  book={book}
                  session={open}
                  newest={open === sessions[0]}
                  onSaid={onSaid}
                  talk={talk}
                />
              </View>
            </>
          ) : (
            <NewSession book={book} onSaid={onSaid} talk={talk} />
          )}
        </>
      )}
    </View>
  );
}

/** A book that they said nothing about yet */
function Empty({ book, talk }: { book: Book; talk: Talking }) {
  const { t } = useTranslation();
  const [typing, setTyping] = useState(false);
  const type = () => {
    talk.typing(true);
    setTyping(true);
  };
  return (
    <View style={styles.empty}>
      <Notice
        action={talk.on ? undefined : { label: APP_NAME, onPress: () => talk.begin() }}
        other={
          talk.recording ? undefined : { label: t('talk.typeInstead'), onPress: type }
        }
      >
        {t('journal.nothing')}
      </Notice>
      {talk.on && <TalkStrip talk={talk} />}
      {talk.tooShort && <TooShort />}
      {typing && (
        <TypeSheet book={book} onClose={() => setTyping(false)} onSaid={() => {}} />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, minWidth: 0 },
  card: { borderWidth: 2, borderRadius: radius.stage },
  recap: { padding: space.xl, borderRadius: radius.stage },
  header: {
    paddingTop: space.xl,
    paddingHorizontal: space.xl,
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    gap: space.md,
  },
  title: { flexGrow: 1, flexShrink: 1, minWidth: 200 },
  add: {
    paddingTop: space.lg,
    paddingBottom: space.md,
    paddingHorizontal: space.xl,
    borderTopWidth: 2,
  },
  empty: { padding: space.xl, gap: space.lg },
});
