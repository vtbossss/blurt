/**
 * Everyone starts as a guest. An email is only a way back to the journal: it opens the same one on
 * another device. The rules are in docs/api-contract.md, under "Login".
 */
import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';

import { profileState } from '@/lib/about';
import { endLogin, getLogin, logIn, type LoggedIn, type Login } from '@/lib/api/login';
import { SAMPLE_ID } from '@/lib/api/sample';
import { currentBookId } from '@/lib/currentBook';
import { cleanDevice } from '@/lib/deleteMyData';
import { drafts } from '@/lib/drafts';
import { entriesSaid, feedbackAsk } from '@/lib/feedback';
import { fetchBooks, known, sample } from '@/lib/journal';
import { hasUnsent, moveUnsent } from '@/lib/outbox';
import { persisted, usePersisted } from '@/lib/persisted';
import { pins } from '@/lib/pins';
import { queryClient } from '@/lib/queries';
import { nearDay } from '@/lib/time';
import { hasUnsavedPins, syncYou, youSettled } from '@/lib/you';

const KEY = ['login'];
/** How long a code works */
const CODE_MS = 10 * 60 * 1000;

/** As we last heard it. Null while the backend has no login */
const login = persisted<Login | null>('login', null);

/** Who got a code. People leave for their email, and a phone may close Blurt meanwhile */
const waiting = persisted<{ email: string; until: number } | null>('login-code', null);

/** When the last code went out. It stays after they choose another email, because the wait does too */
const lastCodeAt = persisted('login-code-at', 0);
/** The backend sends one code a minute */
const BETWEEN_CODES_MS = 60 * 1000;

export async function codeSentTo(email: string): Promise<void> {
  void lastCodeAt.set(() => Date.now());
  await waiting.set(() => ({ email, until: Date.now() + CODE_MS }));
}
export const forgetCode = () => waiting.set(() => null);

/** The email that a code is on its way to. Null if there is none, or if it is too old */
export function useCodeSentTo(): string | null {
  const sent = usePersisted(waiting);
  // Read once for each drawing is enough: the backend refuses an old code anyway
  // eslint-disable-next-line react-hooks/purity
  return sent && sent.until > Date.now() ? sent.email : null;
}

const secondsFrom = (sentAt: number) =>
  Math.max(0, Math.ceil((sentAt + BETWEEN_CODES_MS - Date.now()) / 1000));

/** Seconds until they can ask for another code. 0 means now */
export function useWaitForCode(): number {
  const sentAt = usePersisted(lastCodeAt);
  const [left, setLeft] = useState(() => secondsFrom(sentAt));
  useEffect(() => {
    const count = () => {
      const now = secondsFrom(sentAt);
      setLeft(now);
      if (now === 0) clearInterval(timer);
    };
    const timer = setInterval(count, 1000);
    count();
    return () => clearInterval(timer);
  }, [sentAt]);
  return left;
}

/** `data` is null while there is nothing to log in to, and then no screen offers it */
export function useLogin() {
  const data = usePersisted(login);
  const { isFetching, refetch } = useQuery({
    queryKey: KEY,
    queryFn: async ({ signal }) => {
      const now = await getLogin();
      if (!signal.aborted) void login.set(() => now);
      return null;
    },
    retry: false,
  });
  return { data, isFetching, refetch: () => void refetch() };
}

/**
 * With `joined`, this email had a journal already, and that one is open now. With `needs_yes`,
 * nothing happened yet: ask, and call it again with `join`
 */
export async function openWithCode(
  email: string,
  code: string,
  join: boolean,
): Promise<LoggedIn> {
  await youSettled();
  const answer = await logIn(email, code, join);
  if (answer.needs_yes) return answer;
  // An answer from before this must not bring the guest back
  await queryClient.cancelQueries();
  if (answer.joined) await openOtherJournal(answer.moved_books);
  await login.set(() => ({ email: answer.email }));
  await forgetCode();
  syncYou().catch(() => {});
  return answer;
}

/** What was said here is in the other journal now. So what this device remembers follows it */
async function openOtherJournal(moved: LoggedIn['moved_books']): Promise<void> {
  const newIds = new Map(moved.map(({ from, to }) => [from, to]));
  const practice = sample.get();
  const savedAs = practice?.savedAs && (newIds.get(practice.savedAs) ?? practice.savedAs);
  if (savedAs) newIds.set(SAMPLE_ID, savedAs);
  const newIdOf = (id: string) => newIds.get(id) ?? id;

  // It can be a real book in the other journal, and then it must not hide as an example
  void sample.set((old) => old && { ...old, savedAs: savedAs ?? null, adopted: true });
  void pins.set((all) =>
    all.map((pin) =>
      pin.book ? { ...pin, book: { ...pin.book, id: newIdOf(pin.book.id) } } : pin,
    ),
  );
  void drafts.set((all) =>
    Object.fromEntries(Object.entries(all).map(([id, text]) => [newIdOf(id), text])),
  );
  // Their card from the other device wins over the one from here
  void profileState.set(() => 'new');
  // They know Blurt, so open what they read last
  void currentBookId.set(() => null);
  void feedbackAsk.set(() => 'done');
  void known.set(() => ({ books: null, entries: {} }));
  moveUnsent(newIdOf);
  // Home would show the first steps to someone without books. If this fails, Home says so
  await queryClient
    .fetchQuery({
      queryKey: ['books'],
      queryFn: ({ signal }) => fetchBooks(signal).then(() => null),
      staleTime: 0,
    })
    .catch(() => {});
  // The settings, friends and recaps of the other journal
  void queryClient.resetQueries({ predicate: ({ queryKey }) => queryKey[0] !== 'books' });
}

/** Something that only this device has would be lost. Then log out must wait */
export class StillUnsent extends Error {}

export async function logOut(): Promise<void> {
  if (hasUnsent()) throw new StillUnsent();
  await syncYou();
  if (hasUnsavedPins()) throw new StillUnsent();
  await endLogin();
  await cleanDevice();
}

/** Enough to miss it */
const ENTRIES_FIRST = 3;

/** Home asks a guest to log in, until they close the question once */
const asked = persisted('login-asked', false);
export const stopAsking = () => asked.set(() => true);

/**
 * Only when there is something to lose, and not on the first day: then they still find out what
 * Blurt is, and the question about feedback comes.
 */
export function useTimeToAsk(): boolean {
  const closed = usePersisted(asked);
  const { books, entries } = usePersisted(known);
  if (closed || entriesSaid() < ENTRIES_FIRST) return false;
  // Home on a large screen does not load the entries, but each book says when they last talked
  const talkedAt = [
    ...(books ?? []).map(({ last_read_at }) => last_read_at),
    ...Object.values(entries).flatMap((all) => all.map(({ created_at }) => created_at)),
  ];
  return talkedAt.some((at) => at !== null && nearDay(at) !== 'today');
}
