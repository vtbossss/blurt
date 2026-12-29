import { backend, calls } from '@/testing/backend';

import { currentBookId } from '@/lib/currentBook';
import { deleteMyData } from '@/lib/deleteMyData';
import {
  addSample,
  addToShelf,
  changeEntry,
  entriesOf,
  fetchBooks,
  fetchEntries,
  known,
  openJournal,
  removeEntry,
  sample,
  shelfOf,
} from '@/lib/journal';
import { SAMPLE_ID } from '@/lib/api/sample';
import { openOutbox, say, send } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { keepOnly, keepRecording, removeRecording } from '@/lib/recordings';
import { forgetSounds } from '@/lib/sounds';
import { forgetReader, getReaderToken } from '@/lib/api/reader';

jest.mock('@/lib/recordings', () => ({
  keepRecording: jest.fn(async () => {}),
  attachRecording: jest.fn(async () => {}),
  removeRecording: jest.fn(async () => {}),
  keepOnly: jest.fn(async () => {}),
}));
jest.mock('@/lib/sounds', () => ({ forgetSounds: jest.fn(), loadSound: jest.fn() }));
const mockDisk = new Map<string, string>();
jest.mock('@/lib/storage', () => ({
  storage: {
    get: async (key: string) => mockDisk.get(key) ?? null,
    set: async (key: string, value: string) => void mockDisk.set(key, value),
    remove: async (key: string) => void mockDisk.delete(key),
  },
}));

const SENDING = /POST .*\/entries$/;
const settle = () => new Promise((resolve) => setTimeout(resolve, 30));
const now = () => new AbortController().signal;
const newBook = (title: string) =>
  addToShelf({ title, author: 'Premchand', cover_url: null, catalogue_id: null });
const talk = async (book_id: string) => {
  await say({ uri: 'blob:1', seconds: 4, book_id });
  await settle();
};
const shelf = () => shelfOf(known.get(), sample.get());
const entriesIn = (id: string) => entriesOf(known.get(), sample.get(), id) ?? [];
const sends = () => calls.filter((call) => SENDING.test(call)).length;

beforeEach(async () => {
  await emptyPersisted();
  await forgetReader();
  await queryClient.cancelQueries();
  backend.reset();
  backend.hear('He lied. I am sure.', ['He lied.', 'I am sure.']);
  jest.clearAllMocks();
});

test('what someone says becomes an entry, and the recording is deleted', async () => {
  const book = await newBook('Godan');
  await talk(book.id);
  expect(entriesIn(book.id)).toMatchObject([{ takeaways: ['He lied.', 'I am sure.'] }]);
  expect(removeRecording).toHaveBeenCalledTimes(1);
  await fetchBooks(now());
  expect(shelf()).toMatchObject([{ id: book.id, entry_count: 1 }]);
});

test('a failed recording is kept, and two taps send it once', async () => {
  const book = await newBook('Nirmala');
  backend.failNext(SENDING, 'offline');
  await talk(book.id);
  expect(backend.entries()).toHaveLength(0);
  expect(removeRecording).not.toHaveBeenCalled();

  const kept = jest.mocked(keepRecording).mock.calls[0]![0];
  await Promise.all([send(kept), send(kept)]);
  expect(backend.entries()).toHaveLength(1);
  // Once for the failure and once for both taps, because each one can cost credits
  expect(sends()).toBe(2);
});

test('after a daily limit, the recording waits until the app opens again', async () => {
  const book = await newBook('Gaban');
  backend.failNext(SENDING, 'daily_limit');
  await talk(book.id);
  expect(removeRecording).not.toHaveBeenCalled();
  await openOutbox();
  await settle();
  expect(entriesIn(book.id)).toHaveLength(1);
});

test('a lost answer never brings a deleted entry back', async () => {
  const book = await newBook('Godan');
  const letGo = backend.holdNext(SENDING);
  await say({ uri: 'blob:1', seconds: 4, book_id: book.id });
  await settle();
  // The backend saved it. Now the phone finds the entry by itself
  await fetchEntries(book.id, now());
  const [entry] = entriesIn(book.id);
  letGo();
  await settle();
  await removeEntry(entry!.id);
  await openOutbox();
  await settle();
  expect(backend.entries()).toHaveLength(0);
  expect(sends()).toBe(1);
});

test('the recording goes once its entry shows up, when the answer was lost', async () => {
  const book = await newBook('Godan');
  backend.failNext(SENDING, 'offline');
  await talk(book.id);
  const id = jest.mocked(keepRecording).mock.calls[0]![0];
  const [saved] = backend.everything();
  const [other] = (await talk(book.id), saved!.entries);
  saved!.entries = [{ ...other!, id: 'lost', client_id: id }];
  await fetchEntries(book.id, now());
  await settle();
  expect(removeRecording).toHaveBeenCalledWith(id);
});

test('an old answer does not undo something newer', async () => {
  const book = await newBook('Godan');
  const old = new AbortController();
  const letGo = backend.holdNext(/GET .*\/entries$/);
  const fetching = fetchEntries(book.id, old.signal);
  await settle();
  await talk(book.id);
  old.abort();
  letGo();
  await fetching;
  expect(entriesIn(book.id)).toHaveLength(1);
});

test('without internet, the journal is still there', async () => {
  const book = await newBook('Godan');
  await talk(book.id);
  backend.failNext(/GET \/v1\/books/, 'offline');
  await expect(fetchBooks(now())).rejects.toMatchObject({ code: 'offline' });
  expect(shelf()).toHaveLength(1);
  expect(entriesIn(book.id)).toHaveLength(1);
});

test('corrects and deletes an entry', async () => {
  const book = await newBook('Godan');
  await talk(book.id);
  const [entry] = entriesIn(book.id);
  await changeEntry(entry!.id, { takeaways: [] });
  expect(entriesIn(book.id)).toMatchObject([{ takeaways: [] }]);
  await removeEntry(entry!.id);
  expect(entriesIn(book.id)).toEqual([]);
  // Deleted on another device. Nothing is left to do
  await expect(removeEntry(entry!.id)).resolves.toBeUndefined();
});

test('someone new sees an empty shelf at once, and does not wait', async () => {
  await openJournal();
  expect(shelf()).toEqual([]);
  await getReaderToken();
  await emptyPersisted();
  await openJournal();
  expect(shelf()).toBeNull();
});

describe('the sample book', () => {
  test('works with no backend, and saves what they say about it themselves', async () => {
    await openJournal();
    await addSample();
    expect(shelf()).toMatchObject([{ id: SAMPLE_ID, entry_count: 2 }]);
    expect(calls).toEqual([]);

    await talk(SAMPLE_ID);
    await fetchBooks(now());
    expect(shelf()).toMatchObject([{ id: SAMPLE_ID, entry_count: 3 }]);
    expect(entriesIn(SAMPLE_ID)[0]).toMatchObject({ transcript: 'He lied. I am sure.' });
    expect(entriesIn(SAMPLE_ID)).toHaveLength(3);
  });

  test('leaves when there is a real book', async () => {
    await addSample();
    await talk(SAMPLE_ID);
    const book = await newBook('Godan');
    await fetchBooks(now());
    expect(shelf()?.map(({ id }) => id)).toEqual([book.id]);
  });

  test('stays as a real book for someone who adds it', async () => {
    await addSample();
    await talk(SAMPLE_ID);
    const { title, author } = sample.get()!;
    const book = await addToShelf({ title, author, cover_url: null, catalogue_id: null });
    await fetchBooks(now());
    expect(shelf()?.map(({ id }) => id)).toEqual([book.id]);
    expect(entriesIn(book.id)).toHaveLength(1);
  });

  test('is made again when the backend no longer knows them', async () => {
    await addSample();
    await talk(SAMPLE_ID);
    backend.reset();
    await talk(SAMPLE_ID);
    expect(backend.entries()).toHaveLength(1);
  });
});

describe('delete my data', () => {
  test('nothing stays, even from a recording that was on its way', async () => {
    const book = await newBook('Godan');
    await talk(book.id);
    const letGo = backend.holdNext(SENDING);
    await say({ uri: 'blob:2', seconds: 4, book_id: book.id });
    await settle();
    const deleting = deleteMyData();
    await settle();
    letGo();
    await deleting;
    await settle();

    // The names of their books are gone too
    expect(backend.everything()).toEqual([]);
    expect(shelf()).toEqual([]);
    expect(known.get().entries).toEqual({});
    expect(currentBookId.get()).toBeNull();
    expect(keepOnly).toHaveBeenLastCalledWith([]);
    expect(forgetSounds).toHaveBeenCalled();
    expect(mockDisk.has('blurt.reader-token')).toBe(false);
  });

  test('a recording that arrives just after it does not stay as somebody new', async () => {
    await addSample();
    await talk(SAMPLE_ID);
    // It waits outside while everything is deleted, and is refused only then
    const letGo = backend.stopNext(SENDING);
    await say({ uri: 'blob:2', seconds: 4, book_id: SAMPLE_ID });
    await settle();
    const deleting = deleteMyData();
    await settle();
    letGo();
    await deleting;
    await settle();
    expect(backend.everything()).toEqual([]);
    expect(mockDisk.has('blurt.reader-token')).toBe(false);
  });

  test('a reader that the backend no longer knows is deleted already', async () => {
    await newBook('Godan');
    backend.reset();
    await deleteMyData();
    expect(calls).not.toContain('POST /v1/readers');
    expect(shelf()).toEqual([]);
  });

  test('without internet, nothing is lost and it says so', async () => {
    const book = await newBook('Godan');
    backend.failNext(SENDING, 'daily_limit');
    await talk(book.id);
    backend.failNext(/DELETE \/v1\/me$/, 'offline');
    await expect(deleteMyData()).rejects.toMatchObject({ code: 'offline' });
    expect(shelf()).toHaveLength(1);
    expect(keepOnly).not.toHaveBeenCalled();
    expect(removeRecording).not.toHaveBeenCalled();
  });

  test('someone who never reached the backend can delete too', async () => {
    await addSample();
    await deleteMyData();
    expect(calls).toEqual([]);
    expect(shelf()).toEqual([]);
  });
});
