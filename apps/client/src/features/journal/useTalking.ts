import { useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Platform } from 'react-native';

import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { say } from '@/lib/outbox';

import type { RecorderPhase } from './recorderMachine';
import { useRecorder, type Recorded } from './useRecorder';

/** A tap by mistake is not worth sending */
const SHORTEST_SECONDS = 1;

/**
 * The recorder, and what every mic does around it: a very short recording is not sent, and
 * opening another page while talking keeps what was said. `onDropped` runs if they leave
 * without anything to keep.
 */
export function useTalking(
  onRecorded: (recorded: Recorded) => Promise<void>,
  onDropped?: () => void,
) {
  const [tooShort, setTooShort] = useState(false);
  const recorder = useRecorder(onRecorded);
  const { phase, seconds, start, stop, cancel } = recorder;

  const begin = useCallback(() => {
    setTooShort(false);
    void start();
  }, [start]);

  const finish = useCallback(() => {
    if (seconds < SHORTEST_SECONDS) {
      cancel();
      setTooShort(true);
    } else {
      void stop();
    }
  }, [seconds, cancel, stop]);

  // Either way the microphone goes off, also when it was only about to start
  const leave = useRef(cancel);
  useEffect(() => {
    leave.current = () => {
      if (phase === 'recording') finish();
      else cancel();
      const kept =
        phase === 'saving' || (phase === 'recording' && seconds >= SHORTEST_SECONDS);
      if (!kept) onDropped?.();
    };
  });
  useFocusEffect(useCallback(() => () => leave.current(), []));

  return { ...recorder, tooShort, begin, finish, leave };
}

/** What to do when the microphone is not on yet, or does not work */
export function useMicMessage(phase: RecorderPhase): string | null {
  const { t } = useTranslation();
  if (phase === 'asking') return t('talk.asking');
  if (phase === 'broken') return t('talk.broken');
  if (phase !== 'refused') return null;
  return Platform.OS === 'web' ? t('talk.refusedWeb') : t('talk.refusedPhone');
}

/**
 * One mic for the whole right side of the journal, on a wide screen. The button that they press
 * turns into a TalkStrip. `place` is the book and the session: opening another one while talking
 * keeps what was said, and does not take them away from there.
 */
export function useTalkingHere(book: Book, place: string, onSaid: () => void) {
  const asked = useRef({ book_id: book.id, newSession: false });
  const left = useRef(false);

  const onRecorded = useCallback(
    async ({ uri, seconds }: Recorded) => {
      const { book_id, newSession } = asked.current;
      await say({ uri, seconds, book_id }, { newSession });
      if (!left.current) onSaid();
    },
    [onSaid],
  );
  const { begin, leave, ...talking } = useTalking(onRecorded);
  const { phase, cancel } = talking;

  const goAway = useCallback(() => {
    left.current = true;
    leave.current();
  }, [leave]);
  // Before the recorder goes away, which happens too when the next book still has to load
  useLayoutEffect(() => goAway, [place, goAway]);

  const beginHere = useCallback(
    ({ newSession = false } = {}) => {
      asked.current = { book_id: book.id, newSession };
      left.current = false;
      begin();
    },
    [book.id, begin],
  );

  return {
    ...talking,
    /** The strip is there in place of the button */
    on: phase !== 'idle',
    recording: phase === 'recording' || phase === 'saving',
    begin: beginHere,
    /** After a problem with the microphone. It is still for the same session */
    again: begin,
    /** They look at something else now. What they said is kept */
    leave: goAway,
    /** Someone who types does not want the microphone to start after all */
    typing: (open: boolean) => {
      if (open) cancel();
    },
  };
}

export type Talking = ReturnType<typeof useTalkingHere>;
