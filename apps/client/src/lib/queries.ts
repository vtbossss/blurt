import { QueryClient, useMutation, useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import type { EntryChange } from '@/lib/api/entries';
import { changeSettings, getSettings, type Settings } from '@/lib/api/settings';
import type { Book, BookMatch } from '@/lib/api/types';
import { currentBookId } from '@/lib/currentBook';
import {
  addToShelf,
  backendIdOf,
  changeEntry,
  entriesOf,
  fetchBooks,
  fetchEntries,
  known,
  removeEntry,
  sample,
  shelfOf,
} from '@/lib/journal';
import { usePersisted } from '@/lib/persisted';

export const queryClient = new QueryClient({
  defaultOptions: {
    // Without internet, fail at once and say so. The usual way waits in silence
    queries: { staleTime: 30_000, retry: 1, networkMode: 'always' },
    mutations: { networkMode: 'always' },
  },
});

/** Call after anything in a journal changes. Books hold counts, and recaps use entries */
export const refreshJournal = () =>
  Promise.all(
    ['books', 'entries', 'recap'].map((key) =>
      queryClient.invalidateQueries({ queryKey: [key] }),
    ),
  );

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
    onSuccess: () => void refreshJournal(),
  });

export const useDeleteEntry = () =>
  useMutation({ mutationFn: removeEntry, onSuccess: () => void refreshJournal() });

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
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['settings'] }),
  });
