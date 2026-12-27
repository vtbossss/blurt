import { randomUUID } from 'expo-crypto';

import type { Book } from '@/lib/api/types';
import { persisted } from '@/lib/persisted';

/** A phrase that someone keeps on their own page */
export type Pin = {
  id: string;
  text: string;
  /** Kept with the pin, so that it can always name its book. Null if it has none */
  book: Pick<Book, 'id' | 'title' | 'author'> | null;
  /** The journal entry that it comes from. Null if they typed it, as a line from the book */
  entryId: string | null;
};

/** Longer than this would copy the book */
export const LONGEST_PIN = 200;

/** Newest first. The backend has no place for pins yet, so they stay on this device */
export const pins = persisted<Pin[]>('pins', []);

export const addPin = ({ text, book, entryId }: Omit<Pin, 'id'>) =>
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
  pins.set((all) => all.map((pin) => (pin.id === id ? { ...pin, text } : pin)));

export const removePin = (id: string) =>
  pins.set((all) => all.filter((pin) => pin.id !== id));

/** Who deletes an entry wants its words gone everywhere */
export const removePinsOf = (entryId: string) =>
  pins.set((all) => all.filter((pin) => pin.entryId !== entryId));
