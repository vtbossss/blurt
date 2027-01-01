/**
 * What people do in a circle. With the examples it stays on this device. With real friends the
 * backend does it first, and the screens show it when that has worked.
 */
import {
  coverThought,
  deleteThought,
  markSeen,
  openCircle,
  saveCircleName,
  sendThoughts,
  takeOut,
} from '@/lib/api/circles';
import { ApiError } from '@/lib/api/client';
import * as device from '@/lib/circles';
import { circles, putCircle } from '@/lib/circles';
import type { Circle, Picked, SharedBook, Thought } from '@/lib/circles';
import { stopAsking } from '@/lib/friends';

const withExamples = () => circles.get().example !== null;

async function show(answer: Promise<Circle>): Promise<Circle> {
  const circle = await answer;
  await stopAsking();
  void putCircle(circle);
  return circle;
}

/** Already gone is just as good */
async function gone(answer: Promise<void>): Promise<void> {
  await answer.catch((error: unknown) => {
    if (!(error instanceof ApiError) || error.code !== 'not_found') throw error;
  });
  await stopAsking();
}

/** Starts one, or opens the one that the same people already have for this book. Gives its ID */
export async function start(
  book: SharedBook,
  memberIds: string[],
  name: string,
): Promise<string> {
  if (withExamples()) return device.startCircle(book, memberIds, name);
  const wanted = memberIds.length > 1 ? name.trim() : null;
  return (await show(openCircle(book, memberIds, wanted))).id;
}

export async function rename(id: string, name: string): Promise<void> {
  if (withExamples()) await device.renameCircle(id, name);
  else await show(saveCircleName(id, name.trim()));
}

export async function remove(id: string, memberId: string): Promise<void> {
  if (!withExamples()) await gone(takeOut(id, memberId));
  void device.removeMember(id, memberId);
}

export async function leave(id: string): Promise<void> {
  if (!withExamples()) await gone(takeOut(id, 'me'));
  void device.leaveCircle(id);
}

/** If the backend does not hear it, the thoughts are new again the next time we ask */
export function see(id: string): void {
  void device.seeCircle(id);
  if (!withExamples()) void markSeen(id).catch(() => {});
}

/** Gives the ones that Blurt hid by itself, because they look like a spoiler */
export async function share(
  id: string,
  picked: Picked[],
  hidden: boolean,
): Promise<Thought[]> {
  if (withExamples()) {
    await device.shareThoughts(id, picked, hidden);
    return [];
  }
  const circle = await show(sendThoughts(id, picked, hidden || undefined));
  if (hidden) return [];
  return circle.thoughts.filter(
    (thought) =>
      thought.hidden &&
      picked.some(
        ({ text, entryId }) => thought.text === text && thought.entry_id === entryId,
      ),
  );
}

export async function cover(
  id: string,
  thoughtId: string,
  hidden: boolean,
): Promise<void> {
  if (withExamples()) await device.hideThought(id, thoughtId, hidden);
  else await show(coverThought(id, thoughtId, hidden));
}

export async function takeBack(id: string, thoughtId: string): Promise<void> {
  if (!withExamples()) await gone(deleteThought(id, thoughtId));
  void device.takeBack(id, thoughtId);
}
