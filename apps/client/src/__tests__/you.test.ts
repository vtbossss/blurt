import { backend, CODE } from '@/testing/backend';

import { about, cardLook, changeCard, profileState } from '@/lib/about';
import { deleteMyData } from '@/lib/deleteMyData';
import { addSample, addToShelf, openJournal } from '@/lib/journal';
import { logOut, openWithCode } from '@/lib/login';
import { emptyPersisted } from '@/lib/persisted';
import { addPin, changePin, pins, removePin } from '@/lib/pins';
import { queryClient } from '@/lib/queries';
import { SAMPLE_ID } from '@/lib/api/sample';
import { hasUnsavedYou, syncYou } from '@/lib/you';

jest.mock('@/lib/sounds', () => ({ forgetSounds: jest.fn() }));
jest.mock('@/lib/recordings', () => ({ keepOnly: async () => {} }));
jest.mock('@/lib/storage', () => {
  const disk = new Map<string, string>();
  return {
    storage: {
      get: async (key: string) => disk.get(key) ?? null,
      set: async (key: string, value: string) => void disk.set(key, value),
      remove: async (key: string) => void disk.delete(key),
    },
  };
});

const EMAIL = 'asha@example.com';
const godan = {
  title: 'Godan',
  author: 'Premchand',
  cover_url: null,
  catalogue_id: null,
};
const typed = (text: string) => addPin({ text, book: null, entryId: null });
const here = () => pins.get().map(({ text }) => text);
const there = () => backend.pins().map(({ text }) => text);

beforeEach(async () => {
  await emptyPersisted();
  queryClient.clear();
  backend.reset();
  await openJournal();
});
afterEach(() => queryClient.clear());

test('pins from an older version go to the backend, in the same order', async () => {
  const book = await addToShelf(godan);
  await addPin({ text: 'one', book, entryId: null });
  await typed('two');
  expect(hasUnsavedYou()).toBe(true);
  await syncYou();
  expect(there()).toEqual(['two', 'one']);
  expect(here()).toEqual(['two', 'one']);
  expect(pins.get()[1]?.book).toEqual({
    id: book.id,
    title: 'Godan',
    author: 'Premchand',
  });
  expect(hasUnsavedYou()).toBe(false);
});

test('a change and a removal without internet go the next time', async () => {
  await typed('one');
  await typed('two');
  await syncYou();
  await changePin(pins.get()[0]!.id, 'two again');
  await removePin(pins.get()[1]!.id);
  backend.failNext(/pins/, 'offline');
  await expect(syncYou()).rejects.toMatchObject({ code: 'offline' });
  expect(here()).toEqual(['two again']);
  await syncYou();
  expect(there()).toEqual(['two again']);
});

test('a pin that is removed while it is being saved does not come back', async () => {
  await typed('one');
  const letGo = backend.holdNext(/POST .*pins/);
  const sync = syncYou();
  await new Promise((resolve) => setTimeout(resolve, 20));
  await removePin(pins.get()[0]!.id);
  letGo();
  await sync;
  await syncYou();
  expect([here(), there()]).toEqual([[], []]);
});

test('words that change while they are being saved are not lost', async () => {
  await typed('one');
  const letGo = backend.holdNext(/POST .*pins/);
  const sync = syncYou();
  await new Promise((resolve) => setTimeout(resolve, 20));
  await changePin(pins.get()[0]!.id, 'better');
  letGo();
  await sync;
  await syncYou();
  expect([here(), there()]).toEqual([['better'], ['better']]);
});

test('a lost answer does not make a second pin', async () => {
  await typed('one');
  const letGo = backend.holdNext(/POST .*pins/);
  const sync = syncYou();
  letGo();
  await sync;
  await pins.set((all) => all.map(({ savedAs: _, ...pin }) => pin));
  await syncYou();
  expect([here(), there()]).toEqual([['one'], ['one']]);
});

test('a pin from the sample book keeps the name of its book', async () => {
  await addSample();
  const book = { id: SAMPLE_ID, title: 'Sample', author: 'Gandhi' };
  await addPin({ text: 'one', book: { ...godan, ...book } as never, entryId: null });
  await syncYou();
  expect(backend.pins()[0]).toMatchObject({ book_id: null, book_title: 'Sample' });
  expect(pins.get()[0]?.book).toEqual(book);
});

test('the card goes to the backend, and a change from another device comes back', async () => {
  await changeCard(
    { name: 'Asha', line: 'Slow' },
    { colours: 'dream', picture: 'letter' },
  );
  await syncYou();
  const card = {
    name: 'Asha',
    line: 'Slow',
    card_colours: 'dream',
    card_picture: 'letter',
  };
  expect(backend.profiles()).toEqual([card]);
  Object.assign(backend.profiles()[0]!, { line: 'Only at night' });
  await syncYou();
  expect(about.get()).toEqual({ name: 'Asha', line: 'Only at night' });
});

test('a card that changes while it is being saved goes again', async () => {
  const look = cardLook.get();
  await changeCard({ name: 'A', line: '' }, look);
  const letGo = backend.holdNext(/PATCH .*profile/);
  const sync = syncYou();
  await new Promise((resolve) => setTimeout(resolve, 20));
  await changeCard({ name: 'Asha', line: '' }, look);
  letGo();
  await sync;
  expect(about.get().name).toBe('Asha');
  await syncYou();
  expect(backend.profiles()[0]?.name).toBe('Asha');
});

test('after a login, pins join, and the card of the email wins', async () => {
  backend.login(EMAIL, 'Nirmala');
  backend.profile(EMAIL, { name: 'Asha' });
  await typed('from the laptop');
  await changeCard({ name: 'Guest', line: 'Slow' }, cardLook.get());
  await syncYou();
  await openWithCode(EMAIL, CODE, true);
  await syncYou();
  expect(about.get()).toEqual({ name: 'Asha', line: 'Slow' });
  expect(here()).toEqual(['from the laptop']);
});

test('log out first saves what is only here', async () => {
  backend.login();
  await openWithCode(EMAIL, CODE, true);
  await syncYou();
  await typed('one');
  backend.failNext(/pins/, 'offline');
  await expect(logOut()).rejects.toMatchObject({ code: 'offline' });
  expect(here()).toEqual(['one']);
  await logOut();
  expect([here(), there()]).toEqual([[], ['one']]);
  expect(profileState.get()).toBe('new');
});

test('"Delete my data" leaves no pin behind, also one on its way', async () => {
  await typed('one');
  const letGo = backend.stopNext(/POST .*pins/);
  const sync = syncYou().catch(() => {});
  const gone = deleteMyData();
  await new Promise((resolve) => setTimeout(resolve, 20));
  letGo();
  await Promise.all([sync, gone]);
  expect(here()).toEqual([]);
  expect(hasUnsavedYou()).toBe(false);
});
