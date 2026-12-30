/**
 * Friends, the circles they read in, and the thoughts they share.
 *
 * This is the copy on the device, which every screen shows. Real ones come from the backend, in
 * friends.ts and together.ts. The examples are only here. The two kinds are never mixed.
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
  /** Empty if they have taken their name away. Null for the reader's own */
  author_name: string | null;
  text: string;
  /** It gives away the story, so it shows only after a tap */
  hidden: boolean;
  /** The journal entry it comes from. Only the reader's own thoughts have it */
  entry_id: string | null;
  created_at: string;
};

export type Member = Pick<Friend, 'id' | 'name'>;

export type Circle = {
  id: string;
  /** Null for two people. They are "You and Asha" */
  name: string | null;
  /** Only who started it can remove others */
  started_by_me: boolean;
  book: SharedBook;
  /** Everyone but the reader. They need not be friends of the reader. Empty if all have left */
  members: Member[];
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

// Under "circles" is what the app kept before it had real ones, in another shape
export const circles = persisted<Circles>('reading-circles', {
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

/** Someone can take their name away again */
export const nameOf = ({ name }: Pick<Friend, 'name'>) => name || t('circle.someone');

/** "Asha", or the name that they gave their circle */
export const peopleOf = ({ name, members }: Circle): string =>
  name ?? members.map(nameOf).join(', ');

/** "You and Asha", or the name that they gave their circle */
export const titleOf = (circle: Circle): string => {
  if (circle.name !== null) return circle.name;
  if (circle.members.length === 0) return t('circle.alone');
  return t('circle.pair', { name: peopleOf(circle) });
};

export const isIn = (id: string, { members }: Circle): boolean =>
  members.some((member) => member.id === id);

export const isFull = ({ members }: Circle): boolean => members.length >= MOST_PEOPLE - 1;

export const newIn = ({ thoughts, seen_at }: Circle): Thought[] =>
  thoughts.filter(
    ({ author_id, created_at }) =>
      author_id !== null && Date.parse(created_at) > Date.parse(seen_at),
  );

/** Puts a circle in place of the one before, or first if it is new */
export const putCircle = (circle: Circle) =>
  circles.set((all) => ({
    ...all,
    circles: all.circles.some(({ id }) => id === circle.id)
      ? all.circles.map((one) => (one.id === circle.id ? circle : one))
      : [circle, ...all.circles],
  }));

const change = (id: string, to: (circle: Circle) => Circle) =>
  circles.set((all) => ({
    ...all,
    circles: all.circles.map((circle) => (circle.id === id ? to(circle) : circle)),
  }));

/*
 * From here on: changes to the examples, which are only on this device. See together.ts.
 */

/** Starts one, or gives back the one that the same people already have for this book */
export function startCircle(book: SharedBook, memberIds: string[], name: string): string {
  const same = circles
    .get()
    .circles.find(
      (circle) =>
        sameBook(circle.book, book) &&
        circle.members.length === memberIds.length &&
        memberIds.every((id) => isIn(id, circle)),
    );
  if (same) return same.id;
  const { title, author, cover_url, catalogue_id } = book;
  const circle: Circle = {
    id: randomUUID(),
    name: memberIds.length > 1 ? name.trim() : null,
    book: { title, author, cover_url, catalogue_id },
    started_by_me: true,
    members: circles
      .get()
      .friends.filter(({ id }) => memberIds.includes(id))
      .map(({ id, name }) => ({ id, name })),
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
    members: circle.members.filter((member) => member.id !== friendId),
    thoughts: circle.thoughts.filter(({ author_id }) => author_id !== friendId),
  }));

export const leaveCircle = (id: string) =>
  circles.set((all) => ({
    ...all,
    circles: all.circles.filter((circle) => circle.id !== id),
  }));

export const seeCircle = (id: string) =>
  change(id, (circle) => ({
    ...circle,
    // The clock of this device can be behind the one of the backend
    seen_at: [
      new Date().toISOString(),
      ...circle.thoughts.map(({ created_at }) => created_at),
    ].reduce((one, other) => (Date.parse(other) > Date.parse(one) ? other : one)),
  }));

export const hideThought = (circleId: string, thoughtId: string, hidden: boolean) =>
  change(circleId, (circle) => ({
    ...circle,
    thoughts: circle.thoughts.map((one) =>
      one.id === thoughtId ? { ...one, hidden } : one,
    ),
  }));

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
          author_name: null,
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

/** While there are examples, every friend is one, so nothing is left after this */
export const removeExamples = () =>
  circles.set(() => ({ friends: [], circles: [], example: null }));

/** After a change of language. What they wrote and shared themselves stays as it is */
export const translateExamples = () =>
  circles.set((all) => {
    if (!all.example) return all;
    const { since, own, books } = all.example;
    const friends = exampleFriends(since, own);
    const names = new Map<string | null, string>(
      friends.map(({ id, name }) => [id, name]),
    );
    const now = exampleBooks();
    const fresh = new Map(exampleCircles(since, own).map((one) => [one.id, one]));
    return {
      ...all,
      friends,
      example: { since, own, books: now },
      circles: all.circles.map((circle) => {
        const example = fresh.get(circle.id);
        if (!example) {
          // They can start one on an example book, and its title has just changed
          const at = books.findIndex((book) => sameBook(book, circle.book));
          return {
            ...circle,
            book: now[at] ?? circle.book,
            members: circle.members.map((one) => ({
              ...one,
              name: names.get(one.id) ?? one.name,
            })),
          };
        }
        const texts = new Map(example.thoughts.map(({ id, text }) => [id, text]));
        return {
          ...circle,
          name: example.name,
          book: example.book,
          members: example.members.filter(({ id }) => isIn(id, circle)),
          thoughts: circle.thoughts.map((thought) => ({
            ...thought,
            text: texts.get(thought.id) ?? thought.text,
            author_name: names.get(thought.author_id) ?? null,
          })),
        };
      }),
    };
  });
