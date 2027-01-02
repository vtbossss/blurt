/**
 * Keeps the You page the same on every device: the pinned phrases, and the card with their name.
 * The device shows its own copy at once, and changes it without internet. This sends what is new
 * to the backend, and then takes what other devices changed.
 */
import { about, cardLook, profileState } from '@/lib/about';
import { ApiError } from '@/lib/api/client';
import { isSampleEntry, SAMPLE_ID } from '@/lib/api/sample';
import {
  deletePin,
  getProfile,
  listPins,
  savePin,
  saveProfile,
  updatePin,
  type Profile,
  type SavedPin,
} from '@/lib/api/you';
import { pins, removedPins, type Pin } from '@/lib/pins';

let running: Promise<void> = Promise.resolve();

/** One at a time, so that an old answer never wins. It fails without internet */
export function syncYou(): Promise<void> {
  const next = running
    .catch(() => {})
    .then(syncPins)
    .then(syncProfile);
  running = next;
  return next;
}

/** When this finishes, nothing of the You page is on its way */
export const youSettled = (): Promise<void> => running.catch(() => {});

export const hasUnsavedPins = (): boolean =>
  removedPins.get().length > 0 ||
  pins.get().some(({ savedAs, changed }) => !savedAs || changed);

/** From an older version of the app too, which kept everything on the device */
export const hasUnsavedYou = (): boolean =>
  hasUnsavedPins() ||
  profileState.get() === 'changed' ||
  (profileState.get() === 'new' && !isEmpty(ownProfile()));

const failedWith = (error: unknown, code: string) =>
  error instanceof ApiError && error.code === code;

async function syncPins(): Promise<void> {
  for (const id of removedPins.get()) {
    await deletePin(id).catch((error: unknown) => {
      // Already gone is just as good
      if (!failedWith(error, 'not_found')) throw error;
    });
    await removedPins.set((ids) => ids.filter((one) => one !== id));
  }
  // Oldest first, because the backend sorts them by when they arrive
  for (const { id } of [...pins.get()].reverse()) await sendPin(id);
  const saved = await listPins();
  await pins.set((here) => joinPins(saved, here));
}

async function sendPin(id: string): Promise<void> {
  const pin = pins.get().find((one) => one.id === id);
  if (!pin || (pin.savedAs && !pin.changed)) return;
  const { text } = pin;
  let saved: SavedPin | null;
  try {
    saved = pin.savedAs ? await updatePin(pin.savedAs, text) : await sendNewPin(pin);
  } catch (error) {
    // Too many pins: this one stays on the device, and the others still go
    if (failedWith(error, 'invalid_input')) return;
    // Another device took it down
    if (!failedWith(error, 'not_found') || !pin.savedAs) throw error;
    saved = null;
  }
  if (saved === null) {
    await pins.set((all) => all.filter((one) => one.id !== id));
    return;
  }
  const { id: savedAs } = saved;
  // They may have changed or removed it meanwhile. The backend also tidies the words, such as line
  // breaks, and that is no change
  if (!pins.get().some((one) => one.id === id)) {
    await removedPins.set((ids) => [...ids, savedAs]);
    return;
  }
  await pins.set((all) =>
    all.map((one) =>
      one.id === id ? { ...one, savedAs, changed: one.text !== text } : one,
    ),
  );
}

async function sendNewPin({ id, text, book, entryId }: Pin): Promise<SavedPin> {
  // Only the device knows the sample book, so send just its name
  const real = book !== null && book.id !== SAMPLE_ID && book.id !== '';
  const named = {
    client_id: id,
    text,
    book_title: book?.title ?? null,
    // The backend refuses an empty one
    book_author: book?.author || null,
    book_id: null,
    entry_id: null,
  };
  const entry = entryId !== null && !isSampleEntry(entryId) ? entryId : null;
  if (!real && entry === null) return savePin(named);
  try {
    return await savePin({ ...named, book_id: real ? book.id : null, entry_id: entry });
  } catch (error) {
    if (!failedWith(error, 'not_found')) throw error;
    // The book has another ID since two journals became one. The phrase matters more
    return savePin(named);
  }
}

/** What the backend has, with the changes that are only here on top */
function joinPins(saved: SavedPin[], here: Pin[]): Pin[] {
  const mine = new Map(here.map((pin) => [pin.id, pin]));
  const removed = new Set(removedPins.get());
  const unsent = here.filter(({ savedAs }) => !savedAs);
  const unsentIds = new Set(unsent.map(({ id }) => id));
  return [
    ...unsent,
    ...saved
      .filter(({ id, client_id }) => !removed.has(id) && !unsentIds.has(client_id))
      .map((pin): Pin => {
        const own = mine.get(pin.client_id);
        return {
          id: pin.client_id,
          text: own?.changed ? own.text : pin.text,
          changed: own?.changed ?? false,
          book:
            pin.book_title === null
              ? null
              : {
                  id: pin.book_id ?? own?.book?.id ?? '',
                  title: pin.book_title,
                  author: pin.book_author ?? '',
                },
          // The backend does not know the entries of the sample book
          entryId: pin.entry_id ?? own?.entryId ?? null,
          savedAs: pin.id,
        };
      }),
  ];
}

const ownProfile = (): Profile => ({
  ...about.get(),
  card_colours: cardLook.get().colours as Profile['card_colours'],
  card_picture: cardLook.get().picture,
});

const isEmpty = ({ name, line, card_colours, card_picture }: Profile) =>
  !name && !line && !card_colours && card_picture === 'books';

async function syncProfile(): Promise<void> {
  const before = ownProfile();
  let now: Profile;
  if (profileState.get() === 'changed') {
    now = await saveProfile(before);
  } else {
    now = await getProfile();
    if (profileState.get() === 'new') {
      // The one on the backend wins, and takes from here only what it does not have
      const joined = isEmpty(now)
        ? before
        : { ...now, name: now.name || before.name, line: now.line || before.line };
      if (!same(joined, now)) now = await saveProfile(joined);
    }
  }
  // They changed the card meanwhile. Then the next time sends it
  if (!same(before, ownProfile())) return;
  const { name, line, card_colours: colours, card_picture: picture } = now;
  void about.set(() => ({ name, line }));
  void cardLook.set(() => ({ colours, picture }));
  await profileState.set(() => 'saved');
}

const same = (one: Profile, other: Profile) =>
  one.name === other.name &&
  one.line === other.line &&
  one.card_colours === other.card_colours &&
  one.card_picture === other.card_picture;
