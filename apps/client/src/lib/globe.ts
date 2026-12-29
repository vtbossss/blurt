/**
 * The window with everyone's newest blurts, and how it stays up to date. The rules are in
 * docs/api-contract.md, under "Blurts".
 */
import { useQuery } from '@tanstack/react-query';

import { readBlurts, type Blurt, type BlurtWindow } from '@/lib/api/blurts';
import { ApiError } from '@/lib/api/client';
import { queryClient } from '@/lib/queries';

export type Feed = {
  /** On the screen, newest first */
  shown: Blurt[];
  /** New ones. They wait for a tap, so that nothing moves while someone reads */
  waiting: Blurt[];
  /** Taken off by this reader. An answer that was already on its way can still have them */
  removed: string[];
  newest: string;
  askAgainIn: number;
};

const KEY = ['blurts'];
/** After a failure, when we do not know how long to wait */
const TRY_AGAIN_MS = 30_000;

const newestFirst = (blurts: Blurt[]) =>
  [...blurts].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));

/** Puts an answer into what is on the screen, without moving anything */
export function merge(feed: Feed | null | undefined, answer: BlurtWindow): Feed {
  const removed = feed?.removed ?? [];
  const { newest, ask_again_in: askAgainIn } = answer;
  const blurts = answer.blurts.filter(({ id }) => !removed.includes(id));
  if (!feed || answer.start_again) {
    return { shown: blurts, waiting: [], removed, newest, askAgainIn };
  }

  const arrived = new Map(blurts.map((blurt) => [blurt.id, blurt]));
  const update = (list: Blurt[]) =>
    list
      .filter(({ id }) => !answer.gone.includes(id))
      .map((blurt) => arrived.get(blurt.id) ?? blurt);
  const shown = update(feed.shown);
  const waiting = update(feed.waiting);
  const known = new Set([...shown, ...waiting].map(({ id }) => id));
  const last = shown.at(-1);
  const fresh = blurts.filter(
    ({ id, created_at }) =>
      !known.has(id) &&
      // Older than the end of the list, so it is only a change in one that nobody sees
      (!last || Date.parse(created_at) > Date.parse(last.created_at)),
  );
  // With nothing to read yet, nothing can move
  return shown.length === 0
    ? {
        ...feed,
        shown: newestFirst([...fresh, ...waiting]),
        waiting: [],
        newest,
        askAgainIn,
      }
    : {
        ...feed,
        shown,
        waiting: newestFirst([...fresh, ...waiting]),
        newest,
        askAgainIn,
      };
}

const change = (to: (feed: Feed) => Feed) =>
  queryClient.setQueryData<Feed | null>(KEY, (feed) => feed && to(feed));

export const showWaiting = () =>
  change((feed) => ({
    ...feed,
    shown: newestFirst([...feed.waiting, ...feed.shown]),
    waiting: [],
  }));

/** Their own goes on top at once */
export const showOwn = (blurt: Blurt) =>
  change((feed) => {
    const others = (list: Blurt[]) => list.filter(({ id }) => id !== blurt.id);
    return {
      ...feed,
      shown: [blurt, ...others(feed.shown)],
      waiting: others(feed.waiting),
    };
  });

export const takeOff = (ids: string[]) =>
  change((feed) => {
    const others = (list: Blurt[]) => list.filter(({ id }) => !ids.includes(id));
    return {
      ...feed,
      shown: others(feed.shown),
      waiting: others(feed.waiting),
      removed: [...feed.removed, ...ids],
    };
  });

/** `data` is null while blurts are switched off. It asks for new ones only while `open` */
export const useFeed = (open: boolean) =>
  useQuery({
    queryKey: KEY,
    queryFn: async ({ signal }): Promise<Feed | null> => {
      const now = () => queryClient.getQueryData<Feed | null>(KEY);
      try {
        const answer = await readBlurts(now()?.newest, signal);
        // What they did while the answer was on its way still counts
        return merge(now(), answer);
      } catch (error) {
        if (error instanceof ApiError && error.code === 'not_found') return null;
        throw error;
      }
    },
    enabled: open,
    staleTime: 0,
    refetchInterval: ({ state: { data, status } }) => {
      if (data === null) return false;
      return data && status === 'success' ? data.askAgainIn * 1000 : TRY_AGAIN_MS;
    },
  });
