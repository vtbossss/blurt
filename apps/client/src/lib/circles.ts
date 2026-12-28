/**
 * Friends, the circles they read in, and the thoughts they share.
 *
 * The backend has no place for any of this yet, so it all stays on this device, and the only
 * friends are examples. When the backend has circles, this is the file that changes: the shapes
 * are the ones that we asked for in docs/plans/frontend.md.
 */
import { randomUUID } from 'expo-crypto';

import { exampleBooks, exampleCircles, exampleFriends } from '@/lib/api/exampleCircles';
import type { Book } from '@/lib/api/types';
import { t } from '@/lib/i18n';
import { persisted } from '@/lib/persisted';

/** A book that several people can read. Each of them has their own copy on their own shelf */
export type SharedBook = Pick<Book, 'title' | 'author' | 'cover_url' | 'catalogue_id'>;

export type Friend = {
  id: string;
  name: string;
  /** Last read first */
  reading: { book: SharedBook; last_read_at: string }[];
};

export type Thought = {
  id: string;
  /** Null for the reader's own */
  author_id: string | null;
  text: string;
  /** It gives away the story, so it shows only after a tap */
  hidden: boolean;
  /** The journal entry it comes from. Only the reader's own thoughts have it */
  entry_id: string | null;
  created_at: string;
};

export type Circle = {
  id: string;
  /** Null for two people. They are "You and Asha" */
  name: string | null;
  book: SharedBook;
  /** Everyone but the reader */
  member_ids: string[];
  /** Thoughts from after this are new */
  seen_at: string;
  /** Newest first */
  thoughts: Thought[];
};

type Circles = {
  friends: Friend[];
  circles: Circle[];
  /** What the example friends were made with, so that they can change language */
  example: { since: string; own: SharedBook | null; books: SharedBook[] } | null;
};

/** With the reader */
export const MOST_PEOPLE = 5;
export const LONGEST_CIRCLE_NAME = 40;

export const circles = persisted<Circles>('circles', {
  friends: [],
  circles: [],
  example: null,
});

const plain = (text: string) => text.trim().toLocaleLowerCase();

/** A book that someone added by hand has no catalogue ID, so then the words must match */
export const sameBook = (one: SharedBook, other: SharedBook): boolean =>
  one.catalogue_id && other.catalogue_id
    ? one.catalogue_id === other.catalogue_id
    : plain(one.title) === plain(other.title) &&
      plain(one.author) === plain(other.author);

export const membersOf = ({ member_ids }: Circle, friends: Friend[]): Friend[] =>
  friends.filter(({ id }) => member_ids.includes(id));

/** "Asha", or the name that they gave their circle */
export const peopleOf = (circle: Circle, friends: Friend[]): string =>
  circle.name ??
  membersOf(circle, friends)
    .map(({ name }) => name)
    .join(', ');

/** "You and Asha", or the name that they gave their circle */
export const titleOf = (circle: Circle, friends: Friend[]): string =>
  circle.name ?? t('circle.pair', { name: peopleOf(circle, friends) });

export const newIn = ({ thoughts, seen_at }: Circle): Thought[] =>
  thoughts.filter(
    ({ author_id, created_at }) =>
      author_id !== null && Date.parse(created_at) > Date.parse(seen_at),
  );

const change = (id: string, to: (circle: Circle) => Circle) =>
  circles.set((all) => ({
    ...all,
    circles: all.circles.map((circle) => (circle.id === id ? to(circle) : circle)),
  }));

/** Starts one, or gives back the one that the same people already have for this book */
export function startCircle(book: SharedBook, memberIds: string[], name: string): string {
  const same = circles
    .get()
    .circles.find(
      (circle) =>
        sameBook(circle.book, book) &&
        circle.member_ids.length === memberIds.length &&
        memberIds.every((id) => circle.member_ids.includes(id)),
    );
  if (same) return same.id;
  const { title, author, cover_url, catalogue_id } = book;
  const circle: Circle = {
    id: randomUUID(),
    name: memberIds.length > 1 ? name.trim() : null,
    book: { title, author, cover_url, catalogue_id },
    member_ids: memberIds,
    seen_at: new Date().toISOString(),
    thoughts: [],
  };
  void circles.set((all) => ({ ...all, circles: [circle, ...all.circles] }));
  return circle.id;
}

export const renameCircle = (id: string, name: string) =>
  change(id, (circle) => ({ ...circle, name: name.trim() }));

/** Their thoughts go with them */
export const removeMember = (id: string, friendId: string) =>
  change(id, (circle) => ({
    ...circle,
    member_ids: circle.member_ids.filter((member) => member !== friendId),
    thoughts: circle.thoughts.filter(({ author_id }) => author_id !== friendId),
  }));

export const leaveCircle = (id: string) =>
  circles.set((all) => ({
    ...all,
    circles: all.circles.filter((circle) => circle.id !== id),
  }));

export const seeCircle = (id: string) =>
  change(id, (circle) => ({ ...circle, seen_at: new Date().toISOString() }));

export type Picked = { text: string; entryId: string };

export const isShared = ({ thoughts }: Circle, { text, entryId }: Picked): boolean =>
  thoughts.some((thought) => thought.entry_id === entryId && thought.text === text);

/** Shares copies, so a later correction in the journal does not change them */
export const shareThoughts = (circleId: string, picked: Picked[], hidden: boolean) =>
  change(circleId, (circle) => ({
    ...circle,
    thoughts: [
      ...picked
        .filter((thought) => !isShared(circle, thought))
        .map(({ text, entryId }) => ({
          id: randomUUID(),
          author_id: null,
          text,
          hidden,
          entry_id: entryId,
          created_at: new Date().toISOString(),
        })),
      ...circle.thoughts,
    ],
  }));

export const takeBack = (circleId: string, thoughtId: string) =>
  change(circleId, (circle) => ({
    ...circle,
    thoughts: circle.thoughts.filter(({ id }) => id !== thoughtId),
  }));

export const takeBackEntry = (entryId: string) =>
  circles.set((all) => ({
    ...all,
    circles: all.circles.map((circle) => ({
      ...circle,
      thoughts: circle.thoughts.filter(({ entry_id }) => entry_id !== entryId),
    })),
  }));

/** The first one reads the same book as they do, so that sharing works from their journal */
export function addExamples(own: SharedBook | null) {
  const since = new Date().toISOString();
  return circles.set((all) =>
    all.example
      ? all
      : {
          friends: exampleFriends(since, own),
          circles: exampleCircles(since, own),
          example: { since, own, books: exampleBooks() },
        },
  );
}

/** Every friend is an example, so nothing is left after this */
export const removeExamples = () =>
  circles.set(() => ({ friends: [], circles: [], example: null }));

/** After a change of language. What they wrote and shared themselves stays as it is */
export const translateExamples = () =>
  circles.set((all) => {
    if (!all.example) return all;
    const { since, own, books } = all.example;
    const now = exampleBooks();
    const fresh = new Map(exampleCircles(since, own).map((one) => [one.id, one]));
    return {
      ...all,
      friends: exampleFriends(since, own),
      example: { since, own, books: now },
      circles: all.circles.map((circle) => {
        const example = fresh.get(circle.id);
        if (!example) {
          // They can start one on an example book, and its title has just changed
          const at = books.findIndex((book) => sameBook(book, circle.book));
          return { ...circle, book: now[at] ?? circle.book };
        }
        const texts = new Map(example.thoughts.map(({ id, text }) => [id, text]));
        return {
          ...circle,
          name: example.name,
          book: example.book,
          thoughts: circle.thoughts.map((thought) => ({
            ...thought,
            text: texts.get(thought.id) ?? thought.text,
          })),
        };
      }),
    };
  });
