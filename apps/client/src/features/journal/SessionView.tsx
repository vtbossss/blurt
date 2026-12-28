import { router } from 'expo-router';
import { useRef, useState } from 'react';
import { ScrollView, StyleSheet, type ScrollViewInstance } from 'react-native';

import { Notice } from '@/components/Notice';
import { PinSheet } from '@/components/PinSheet';
import { isSampleEntry, SAMPLE_ID } from '@/lib/api/sample';
import type { Book, Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { pins } from '@/lib/pins';
import { openRecap } from '@/lib/stage';
import { space } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { EditEntrySheet } from './EditEntrySheet';
import { EntryView } from './EntryView';
import type { Session } from './journalItems';
import { UnsentView } from './UnsentView';

type Props = { book: Book; session: Session; onTalk: () => void };

/** One reading session as a chat: what they said, and what Blurt kept */
export function SessionView({ book, session, onTalk }: Props) {
  const { t } = useTranslation();
  const wide = useIsWide();
  const scroll = useRef<ScrollViewInstance>(null);
  // Go to the newest words when they arrive, but stay put when someone opens a long text
  const shown = useRef('');
  const last = session.at(-1);
  const newest = `${last?.kind} ${last?.id}`;
  const triedTheSample =
    book.id === SAMPLE_ID &&
    session.some((item) => item.kind === 'entry' && !isSampleEntry(item.id));
  const [editing, setEditing] = useState<Entry | null>(null);
  const [pinning, setPinning] = useState<Entry | null>(null);
  const pinned = usePersisted(pins);
  const pinOf = (entry: Entry) => pinned.find(({ entryId }) => entryId === entry.id);

  return (
    <>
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
            <EntryView
              key={item.id}
              entry={item}
              pinned={pinOf(item) !== undefined}
              onPin={() => setPinning(item)}
              onEdit={() => setEditing(item)}
            />
          ) : (
            <UnsentView key={item.id} item={item} onTalk={onTalk} />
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
      {editing && (
        <EditEntrySheet
          key={editing.id}
          entry={editing}
          onClose={() => setEditing(null)}
        />
      )}
      {pinning && (
        <PinSheet
          key={pinning.id}
          pin={pinOf(pinning)}
          books={[book]}
          entryId={pinning.id}
          ideas={
            pinning.takeaways.length > 0 ? pinning.takeaways : [pinning.transcript_shown]
          }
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
