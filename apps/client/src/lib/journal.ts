/**
 * The journal as this phone or browser last saw it, and every way to change it.
 *
 * The backend has the real one. The copy here lets the app open at once, and lets people talk
 * without internet. The sample book is the only one that lives here alone.
 */
import { addBook, listBooks, hideBook, setPages } from '@/lib/api/books';
import { ApiError } from '@/lib/api/client';
import {
  createEntry,
  deleteEntry,
  listEntries,
  updateEntry,
  type EntryChange,
  type NewEntry,
} from '@/lib/api/entries';
import { hasReader } from '@/lib/api/reader';
import {
  FIRST_SAMPLE,
  isSampleEntry,
  SAMPLE_ID,
  sampleOf,
  type SampleName,
} from '@/lib/api/sample';
import { currentLanguage, type AppLanguage } from '@/lib/i18n';
import { newestSample, sampleRecap } from '@/lib/api/sampleRecaps';
import type { Book, BookMatch, Entry } from '@/lib/api/types';
import { takeBackEntry } from '@/lib/circles';
import { persisted } from '@/lib/persisted';
import { removePinsOf } from '@/lib/pins';
import { passStartOn } from '@/lib/sessions';

type Known = {
  /** Null until the backend has answered once */
  books: Book[] | null;
  entries: Record<string, Entry[]>;
};

type Sample = {
  /** Which book it is. Left out by an older app */
  name?: SampleName;
  /** Chosen for this book alone. Left out, it is the language of the app */
  language?: AppLanguage;
  title: string;
  author: string;
  entries: Entry[];
  /** The backend's book for what they say themselves. Made when they first do */
  savedAs: string | null;
  /** They added this very book as their own, so it is not a sample any more */
  adopted: boolean;
};

export const known = persisted<Known>('journal', { books: null, entries: {} });
export const sample = persisted<Sample | null>('sample', null);

/** Every book to show, last read first. Null if we do not know yet */
export function shelfOf({ books, entries }: Known, sample: Sample | null): Book[] | null {
  const practice = sample?.adopted ? null : sample;
  const own = books?.filter(({ id }) => id !== practice?.savedAs);
  // The sample leaves the shelf as soon as there is a real book
  if (!practice || own?.length) return own ?? null;
  const theirs = books?.find(({ id }) => id === practice.savedAs);
  const newest = practice.entries[0];
  return [
    {
      id: SAMPLE_ID,
      title: practice.title,
      author: practice.author,
      cover_url: null,
      catalogue_id: null,
      last_chapter: theirs?.last_chapter ?? null,
      percent: theirs?.percent ?? null,
      pages: theirs?.pages ?? null,
      last_read_at: theirs?.last_read_at ?? newest?.created_at ?? null,
      entry_count:
        practice.entries.length +
        (entries[practice.savedAs ?? '']?.length ?? theirs?.entry_count ?? 0),
    },
  ];
}

/** Newest first. Null if we do not know yet */
export function entriesOf(
  { entries }: Known,
  sample: Sample | null,
  bookId: string,
): Entry[] | null {
  if (bookId !== SAMPLE_ID) return entries[bookId] ?? null;
  if (!sample) return null;
  const theirs = entries[sample.savedAs ?? ''] ?? [];
  return [...theirs, ...sample.entries];
}

/** The backend's name for a book. Null for a sample that only this device knows */
export const backendIdOf = (bookId: string): string | null =>
  bookId === SAMPLE_ID ? (sample.get()?.savedAs ?? null) : bookId;

/** True until they say something about the sample book themselves */
export const onlySample = (bookId: string): boolean =>
  bookId === SAMPLE_ID &&
  !entriesOf(known.get(), sample.get(), bookId)?.some(({ id }) => !isSampleEntry(id));

/** They may need an example of what to say */
export const nothingSaidYet = ({ id, entry_count }: Book): boolean =>
  entry_count === 0 || onlySample(id);

/** True until there is an entry of their own, in any book */
export function neverSpoke(): boolean {
  const { books, entries } = known.get();
  return (
    (books ?? []).every(({ entry_count }) => entry_count === 0) &&
    Object.values(entries).every(({ length }) => length === 0)
  );
}

/** Someone new has no books, so do not make them wait to hear that */
export async function openJournal(): Promise<void> {
  if (!(await hasReader())) forgetBooks();
}

export const forgetBooks = () => void known.set(() => ({ books: [], entries: {} }));

/** An answer that comes too late must not undo a newer change */
export async function fetchBooks(signal: AbortSignal): Promise<void> {
  const books = await listBooks();
  if (signal.aborted) return;
  const ids = new Set(books.map(({ id }) => id));
  void known.set(({ entries }) => ({
    books,
    entries: Object.fromEntries(Object.entries(entries).filter(([id]) => ids.has(id))),
  }));
}

export async function fetchEntries(bookId: string, signal: AbortSignal): Promise<void> {
  const entries = await listEntries(bookId);
  if (signal.aborted) return;
  void known.set((all) => ({ ...all, entries: { ...all.entries, [bookId]: entries } }));
}

export async function addToShelf(match: BookMatch): Promise<Book> {
  const book = await addBook(match);
  if (sample.get()?.savedAs === book.id) {
    void sample.set((old) => old && { ...old, adopted: true });
  }
  void known.set((all) => ({
    ...all,
    books: [book, ...(all.books ?? []).filter(({ id }) => id !== book.id)],
    // Known to be empty, so the journal opens without internet too
    ...(book.entry_count === 0 && { entries: { ...all.entries, [book.id]: [] } }),
  }));
  return book;
}

/** Newest first, like every other book */
function theSample(name: SampleName) {
  const { entries, ...book } = sampleOf(name, Date.now());
  return { ...book, entries: entries.reverse() };
}

/** The language of the sample book, which can be another one than that of the app */
export const languageOfSample = (book = sample.get()): AppLanguage =>
  book?.language ?? currentLanguage();

/** The ready recap, of the sample book that they have or would get */
export const readyRecap = () =>
  sampleRecap(
    sample.get()?.name ?? (sample.get() ? FIRST_SAMPLE : newestSample),
    languageOfSample(),
  );

/** Puts the sample book on an empty shelf, with its ready-made entries */
export async function addSample(): Promise<void> {
  await sample.set(
    (old) =>
      old ?? {
        name: newestSample,
        ...theSample(newestSample),
        savedAs: null,
        adopted: false,
      },
  );
}

/**
 * After a change of the app's language, or with a `language` for this book alone. What they said
 * themselves stays as it is
 */
export async function translateSample(language?: AppLanguage): Promise<void> {
  await sample.set((old) => {
    if (!old) return old;
    const { entries, ...book } = sampleOf(old.name ?? FIRST_SAMPLE, 0, language);
    const fresh = new Map(entries.map((entry) => [entry.id, entry]));
    return {
      ...old,
      ...book,
      language,
      entries: old.entries.map((entry) => ({
        ...entry,
        ...fresh.get(entry.id),
        created_at: entry.created_at,
      })),
    };
  });
}

/** Sends a kept recording or typed words, and shows the entry at once */
export async function saveEntry(said: NewEntry): Promise<void> {
  const bookId = said.bookId === SAMPLE_ID ? await saveSampleBook() : said.bookId;
  try {
    show(await createEntry({ ...said, bookId }));
  } catch (error) {
    const gone = error instanceof ApiError && error.code === 'not_found';
    if (!gone || said.bookId !== SAMPLE_ID) throw error;
    // The backend started them again as somebody new, so make the book for them too
    await sample.set((old) => old && { ...old, savedAs: null });
    show(await createEntry({ ...said, bookId: await saveSampleBook() }));
  }
}

async function saveSampleBook(): Promise<string> {
  const book = sample.get();
  if (!book) throw new ApiError('not_found', 'The sample is gone.', false);
  if (book.savedAs) return book.savedAs;
  const { title, author } = book;
  const { id } = await addBook({ title, author, cover_url: null, catalogue_id: null });
  await sample.set((old) => old && { ...old, savedAs: id });
  return id;
}

export async function changeEntry(id: string, change: EntryChange): Promise<void> {
  if (!isSampleEntry(id)) return show(await updateEntry(id, change));
  await sample.set(
    (old) =>
      old && {
        ...old,
        entries: old.entries.map((entry) =>
          entry.id === id ? { ...entry, ...change } : entry,
        ),
      },
  );
}

/** How many pages a book has, as we last heard. Null if nobody knows */
export const pagesOf = (bookId: string): number | null =>
  known.get().books?.find(({ id }) => id === backendIdOf(bookId))?.pages ?? null;

/** Friends no longer see that they read it, or see it again */
export async function hideFromFriends(bookId: string, hidden: boolean): Promise<void> {
  const book = await hideBook(backendIdOf(bookId) ?? bookId, hidden);
  await known.set((all) => ({
    ...all,
    books: all.books?.map((one) => (one.id === book.id ? book : one)) ?? null,
  }));
}

/** Where they were when they said it. Null takes it away. Leave out `pages` to keep them */
export async function savePlace(
  entry: Entry,
  page: number | null,
  pages: number | null,
): Promise<void> {
  if (pages !== null) await setPages(entry.book_id, pages);
  // What they said may have given a share, such as "halfway". A page takes its place
  await changeEntry(entry.id, page === null ? { page, percent: null } : { page });
}

export async function removeEntry(id: string): Promise<void> {
  const without = (entries: Entry[]) => entries.filter((entry) => entry.id !== id);
  if (isSampleEntry(id)) {
    await sample.set((old) => old && { ...old, entries: without(old.entries) });
    forgetCopiesOf(id);
    return;
  }
  await deleteForGood(id);
  forgetCopiesOf(id);
  for (const entries of Object.values(known.get().entries)) {
    const at = entries.findIndex((entry) => entry.id === id);
    // Newest first, so the one before it in the list came after it
    if (at >= 0) passStartOn(entries[at]!.client_id, entries[at - 1]?.client_id);
  }
  void known.set((all) => ({
    ...all,
    entries: Object.fromEntries(
      Object.entries(all.entries).map(([book, entries]) => [book, without(entries)]),
    ),
  }));
}

/** What they pinned or shared from it. Who deletes an entry wants its words gone everywhere */
function forgetCopiesOf(entryId: string) {
  void removePinsOf(entryId);
  void takeBackEntry(entryId);
}

/** Already gone is just as good */
async function deleteForGood(id: string): Promise<void> {
  try {
    await deleteEntry(id);
  } catch (error) {
    if (!(error instanceof ApiError) || error.code !== 'not_found') throw error;
  }
}

function show(entry: Entry) {
  void known.set((all) => {
    const others = (all.entries[entry.book_id] ?? []).filter(({ id }) => id !== entry.id);
    const entries = [entry, ...others].sort(
      (a, b) => Date.parse(b.created_at) - Date.parse(a.created_at),
    );
    return { ...all, entries: { ...all.entries, [entry.book_id]: entries } };
  });
}
