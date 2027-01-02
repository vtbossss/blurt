import { randomUUID } from 'expo-crypto';

import type { Book } from '@/lib/api/types';
import { persisted } from '@/lib/persisted';

/** A phrase that someone keeps on their own page */
export type Pin = {
  /** Made on this device. The backend knows it as the `client_id` */
  id: string;
  text: string;
  /** Kept with the pin, so that it can always name its book. Null if it has none */
  book: Pick<Book, 'id' | 'title' | 'author'> | null;
  /** The journal entry that it comes from. Null if they typed it, as a line from the book */
  entryId: string | null;
  /** The backend's ID. Missing until it is saved there */
  savedAs?: string;
  /** The words are newer than the ones on the backend */
  changed?: boolean;
};

/** Longer than this would copy the book */
export const LONGEST_PIN = 200;

/** Newest first. A copy, so that the page opens at once. See you.ts for the way to the backend */
export const pins = persisted<Pin[]>('pins', []);

/** The backend's IDs of pins that are gone here, but not there yet */
export const removedPins = persisted<string[]>('pins-removed', []);

export const addPin = ({ text, book, entryId }: Pick<Pin, 'text' | 'book' | 'entryId'>) =>
  pins.set((all) => [
    {
      id: randomUUID(),
      text,
      book: book && { id: book.id, title: book.title, author: book.author },
      entryId,
    },
    ...all,
  ]);

export const changePin = (id: string, text: string) =>
  pins.set((all) =>
    all.map((pin) => (pin.id === id ? { ...pin, text, changed: true } : pin)),
  );

export const removePin = (id: string) => removeWhere((pin) => pin.id === id);

export const removePinsOf = (entryId: string) =>
  removeWhere((pin) => pin.entryId === entryId);

async function removeWhere(gone: (pin: Pin) => boolean): Promise<void> {
  const saved = pins.get().flatMap((pin) => (gone(pin) && pin.savedAs) || []);
  // First remember what to delete. If the app closes in between, the pin is not stuck there
  const remembered = removedPins.set((ids) => [...ids, ...saved]);
  const taken = pins.set((all) => all.filter((pin) => !gone(pin)));
  await Promise.all([remembered, taken]);
}
