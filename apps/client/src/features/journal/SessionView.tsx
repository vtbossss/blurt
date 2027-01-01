import { router } from 'expo-router';
import { Fragment, useRef, useState } from 'react';
import { ScrollView, StyleSheet, type ScrollViewInstance } from 'react-native';

import { FeedbackPopup } from '@/components/Feedback';
import { Notice } from '@/components/Notice';
import { PinSheet } from '@/components/PinSheet';
import { ShareSheet, thoughtsOf } from '@/components/ShareSheet';
import { CheckOffer, CheckSheet } from '@/features/check';
import { isSampleEntry, SAMPLE_ID } from '@/lib/api/sample';
import type { Book, Entry } from '@/lib/api/types';
import { circles, peopleOf } from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { pins } from '@/lib/pins';
import { useEntries } from '@/lib/queries';
import { openRecap } from '@/lib/stage';
import { space } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { EditEntrySheet } from './EditEntrySheet';
import { EntryView } from './EntryView';
import type { Session } from './journalItems';
import { SampleLanguage } from './SampleLanguage';
import { UnsentView } from './UnsentView';

type Props = {
  book: Book;
  session: Session;
  onTalk: (options: { newSession: boolean }) => void;
};

/** One reading session as a chat: what they said, and what Blurt kept */
export function SessionView({ book, session, onTalk }: Props) {
  const { t } = useTranslation();
  const wide = useIsWide();
  const scroll = useRef<ScrollViewInstance>(null);
  // Go to the newest words when they arrive, but stay put when someone opens a long text
  const shown = useRef('');
  const last = session.at(-1);
  const newest = `${last?.kind} ${last?.id}`;
  const readyMade = session.some(({ id }) => isSampleEntry(id));
  const triedTheSample =
    book.id === SAMPLE_ID &&
    session.some((item) => item.kind === 'entry' && !isSampleEntry(item.id));
  const [editing, setEditing] = useState<Entry | null>(null);
  const [pinning, setPinning] = useState<Entry | null>(null);
  const [checking, setChecking] = useState<Entry | null>(null);
  const [sharing, setSharing] = useState<Entry | null>(null);
  // The recap is about the whole book, up to the last thing they said. So Play is only there
  const entries = useEntries(book.id).data ?? [];
  const latest = entries.reduce<Entry | null>(
    (newest, entry) =>
      newest && Date.parse(newest.created_at) >= Date.parse(entry.created_at)
        ? newest
        : entry,
    null,
  );
  const pinned = usePersisted(pins);
  const pinOf = (entry: Entry) => pinned.find(({ entryId }) => entryId === entry.id);
  const { circles: all } = usePersisted(circles);
  const writing = session.some((item) => item.kind === 'unsent' && !item.problem);
  const sharedWith = (entry: Entry) =>
    all
      .filter(({ thoughts }) => thoughts.some(({ entry_id }) => entry_id === entry.id))
      .map((circle) => peopleOf(circle))
      .join(', ');

  return (
    <>
      {/* Not inside, because a session opens at its end */}
      {readyMade && <SampleLanguage />}
      <ScrollView
        ref={scroll}
        style={styles.scroll}
        contentContainerStyle={styles.content}
        onContentSizeChange={() => {
          if (shown.current === newest) return;
          shown.current = newest;
          scroll.current?.scrollToEnd({ animated: false });
        }}
      >
        {session.map((item) =>
          item.kind === 'entry' ? (
            <Fragment key={item.id}>
              <EntryView
                book={book}
                entry={item}
                pinned={pinOf(item) !== undefined}
                onPin={() => setPinning(item)}
                sharedWith={sharedWith(item)}
                onShare={() => setSharing(item)}
                onPlay={
                  item.id === latest?.id && item.recap_available
                    ? () => openRecap(wide)
                    : undefined
                }
                onEdit={() => setEditing(item)}
              />
              {item.id === latest?.id && (
                <CheckOffer entry={item} onOpen={() => setChecking(item)} />
              )}
            </Fragment>
          ) : (
            <UnsentView
              key={item.id}
              item={item}
              // Saying it again must not put it in the session before this one
              onTalk={() => onTalk({ newSession: session.length === 1 })}
            />
          ),
        )}
        {triedTheSample && (
          <Notice
            action={{ label: t('journal.playMine'), onPress: () => openRecap(wide) }}
            other={{
              label: t('journal.addMyBook'),
              onPress: () => router.push('/add-book'),
            }}
          >
            {t('journal.sampleDone')}
          </Notice>
        )}
      </ScrollView>
      <FeedbackPopup
        busy={writing || Boolean(editing ?? sharing ?? pinning ?? checking)}
      />
      {checking && (
        <CheckSheet
          key={checking.id}
          book={book}
          entryId={checking.id}
          onTalk={() => onTalk({ newSession: false })}
          onClose={() => setChecking(null)}
        />
      )}
      {editing && (
        <EditEntrySheet
          key={editing.id}
          entry={editing}
          onClose={() => setEditing(null)}
        />
      )}
      {sharing && (
        <ShareSheet
          key={sharing.id}
          book={book}
          entry={sharing}
          onClose={() => setSharing(null)}
        />
      )}
      {pinning && (
        <PinSheet
          key={pinning.id}
          pin={pinOf(pinning)}
          books={[book]}
          entryId={pinning.id}
          ideas={thoughtsOf(pinning)}
          onClose={() => setPinning(null)}
        />
      )}
    </>
  );
}

const styles = StyleSheet.create({
  scroll: { flex: 1 },
  content: { padding: space.xl, gap: space.md },
});
