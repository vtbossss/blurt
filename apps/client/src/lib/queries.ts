import {
  focusManager,
  QueryClient,
  useMutation,
  useQueries,
  useQuery,
} from '@tanstack/react-query';
import { useMemo, useState } from 'react';
import { AppState, Platform } from 'react-native';

import type { EntryChange } from '@/lib/api/entries';
import { openRecap } from '@/lib/api/recaps';
import { sampleRecap, type SampleRecap } from '@/lib/api/sampleRecaps';
import { changeSettings, getSettings, type Settings } from '@/lib/api/settings';
import type { Book, BookMatch, Entry, Recap } from '@/lib/api/types';
import { currentBookId } from '@/lib/currentBook';
import { useTranslation } from '@/lib/i18n';
import {
  addToShelf,
  backendIdOf,
  changeEntry,
  entriesOf,
  fetchBooks,
  fetchEntries,
  known,
  onlySample,
  pagesOf,
  removeEntry,
  sample,
  savePlace,
  shelfOf,
} from '@/lib/journal';
import { usePersisted } from '@/lib/persisted';
import { forgetSounds, loadSound } from '@/lib/sounds';
import { syncYou } from '@/lib/you';

/** A real recap, or the ready one of the sample book */
export type PlayableRecap = Recap | SampleRecap;

export const queryClient = new QueryClient({
  defaultOptions: {
    // Without internet, fail at once and say so. The usual way waits in silence
    queries: { staleTime: 30_000, retry: 1, networkMode: 'always' },
    mutations: { networkMode: 'always' },
  },
});

/**
 * Someone who talked on their laptop sees it when they come back to the phone. A browser tells us
 * by itself when they return.
 */
export function refreshOnReturn(): void {
  if (Platform.OS === 'web') return;
  AppState.addEventListener('change', (now) => focusManager.setFocused(now === 'active'));
}

/** Call after anything in a journal changes. Books hold counts */
export const refreshJournal = () =>
  Promise.all(
    ['books', 'entries'].map((key) => queryClient.invalidateQueries({ queryKey: [key] })),
  );

/**
 * An open recap still tells what they corrected or deleted, so take it away and ask again.
 * Not after a new entry: that must not cut off a recap that someone hears.
 */
function forgetRecap() {
  forgetSounds();
  void queryClient.resetQueries({ queryKey: ['recap'] });
}

/** Something from the journal. While the backend is slow or away, it is what we last saw */
type Seen<T> = {
  data: T | undefined;
  isPending: boolean;
  isError: boolean;
  refetch: () => void;
};

const seen = <T>(
  data: T | null,
  query: { isError: boolean; refetch: () => unknown },
): Seen<T> => ({
  data: data ?? undefined,
  isPending: data === null && !query.isError,
  isError: data === null && query.isError,
  refetch: () => void query.refetch(),
});

const nothing = () => null;

export function useBooks(): Seen<Book[]> {
  const query = useQuery({
    queryKey: ['books'],
    queryFn: ({ signal }) => fetchBooks(signal).then(nothing),
  });
  const all = usePersisted(known);
  const practice = usePersisted(sample);
  return seen(
    useMemo(() => shelfOf(all, practice), [all, practice]),
    query,
  );
}

/** The book they chose last. If they never chose, the one they read last */
export function useCurrentBook(): { book: Book | undefined; books: Seen<Book[]> } {
  const books = useBooks();
  const chosen = usePersisted(currentBookId);
  const book = books.data?.find(({ id }) => id === chosen) ?? books.data?.[0];
  return { book, books };
}

export function useEntries(bookId: string | undefined) {
  const all = usePersisted(known);
  const practice = usePersisted(sample);
  const backendId = bookId === undefined ? null : backendIdOf(bookId);
  const query = useQuery({
    queryKey: ['entries', backendId],
    queryFn: ({ signal }) => fetchEntries(backendId!, signal).then(nothing),
    enabled: backendId !== null,
  });
  return seen(
    useMemo(
      () => (bookId === undefined ? null : entriesOf(all, practice, bookId)),
      [all, practice, bookId],
    ),
    query,
  );
}

/** Everything they said, in every one of these books. It fills up as the books arrive */
export function useEveryEntry(books: Book[]): Entry[] {
  const all = usePersisted(known);
  const practice = usePersisted(sample);
  useQueries({
    queries: books
      .map(({ id }) => backendIdOf(id))
      .filter((id) => id !== null)
      .map((id) => ({
        queryKey: ['entries', id],
        queryFn: ({ signal }: { signal: AbortSignal }) =>
          fetchEntries(id, signal).then(nothing),
      })),
  });
  return books.flatMap(({ id }) => entriesOf(all, practice, id) ?? []);
}

export const useAddBook = () =>
  useMutation({
    mutationFn: (match: BookMatch) => addToShelf(match),
    onSuccess: (book) => {
      void currentBookId.set(() => book.id);
      void refreshJournal();
    },
  });

export const useUpdateEntry = () =>
  useMutation({
    mutationFn: ({ id, change }: { id: string; change: EntryChange }) =>
      changeEntry(id, change),
    onSuccess: afterEntryChanged,
  });

type Place = { book: Book; entry: Entry; page: number | null; pages: number | null };

/**
 * Saves the page, and gives the number of pages that the book has after it. That is null when
 * they are past the end of what we knew. The recap does not tell the page, so it stays
 */
export const useSavePlace = () =>
  useMutation({
    mutationFn: async ({ book, entry, page, pages }: Place) => {
      await savePlace(entry, page, pages === pagesOf(book.id) ? null : pages);
      await refreshJournal();
      return pagesOf(book.id);
    },
  });

export const useDeleteEntry = () =>
  useMutation({ mutationFn: removeEntry, onSuccess: afterEntryChanged });

function afterEntryChanged() {
  forgetRecap();
  void refreshJournal();
}

/** The recap to hear, asked for each time it opens. It then stays, so it never changes midway */
export function useRecap(book: Book, scope: Recap['scope']) {
  const { i18n } = useTranslation();
  // The sample is spoken in the language of the app, until they said something about it
  const [ready] = useState(() => onlySample(book.id));
  return useQuery({
    queryKey: ready ? ['recap', 'ready', i18n.language] : ['recap', book.id, scope],
    queryFn: async (): Promise<PlayableRecap> =>
      ready ? sampleRecap() : openRecap(backendIdOf(book.id) ?? book.id, scope),
    staleTime: Infinity,
    gcTime: 0,
    retry: false,
  });
}

export const useRecapSound = (recap: PlayableRecap) =>
  useQuery({
    queryKey: ['recap', 'sound', recap.id],
    queryFn: async ({ signal }): Promise<string | number> =>
      'sound' in recap ? recap.sound : loadSound(recap, signal),
    staleTime: Infinity,
    gcTime: 0,
    // Play is the button to try again
    retry: false,
  });

/** Keeps the You page up to date while it is open. It shows the copy on the device meanwhile */
export const useFreshYou = () =>
  useQuery({ queryKey: ['you'], queryFn: () => syncYou().then(nothing), retry: false });

export const useSettings = () =>
  useQuery({ queryKey: ['settings'], queryFn: getSettings });

/** Shows the choice at once, and takes it back if it was not saved */
export const useChangeSettings = () =>
  useMutation({
    mutationFn: changeSettings,
    onMutate: async (change: Partial<Settings>) => {
      await queryClient.cancelQueries({ queryKey: ['settings'] });
      const before = queryClient.getQueryData<Settings>(['settings']);
      if (before) queryClient.setQueryData(['settings'], { ...before, ...change });
      return { before };
    },
    onError: (_error, _change, result) =>
      queryClient.setQueryData(['settings'], result?.before),
    onSuccess: (_settings, { language, voice }) => {
      // The recap is in this language and this voice. It is remade when it is next opened
      if (language !== undefined || voice !== undefined) forgetRecap();
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['settings'] }),
  });
