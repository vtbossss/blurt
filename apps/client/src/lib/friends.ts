/**
 * Real friends, from an invite link, and the circles with them. They live in the same place on
 * the device as the examples, so every screen shows them in the same way. The rules are in
 * docs/api-contract.md.
 */
import { useQuery } from '@tanstack/react-query';
import { Platform } from 'react-native';

import { listCircles } from '@/lib/api/circles';
import { acceptInvite, listFriends, makeInvite, saveName } from '@/lib/api/friends';
import { circles } from '@/lib/circles';
import { queryClient } from '@/lib/queries';

const KEY = ['friends'];
/** While someone waits for a friend to accept, the friend shows up by themselves */
const ASK_AGAIN_MS = 15_000;
const LIVE_SITE = 'https://blurt.vtbossss.com';

/** The examples go as soon as there is somebody real. Until then, they can stay */
async function fetchFriends(signal: AbortSignal): Promise<null> {
  const [friends, together] = await Promise.all([listFriends(), listCircles()]);
  if (signal.aborted) return null;
  const { example, ...before } = circles.get();
  const now = { friends, circles: together };
  if (example && friends.length + together.length === 0) return null;
  // It is asked again and again, so draw and save only what is new
  if (example || JSON.stringify(now) !== JSON.stringify(before)) {
    void circles.set(() => ({ ...now, example: null }));
  }
  return null;
}

/** Keeps the friends and circles on this device up to date while a screen shows them */
export const useFreshFriends = (watching: boolean) =>
  useQuery({
    queryKey: KEY,
    queryFn: ({ signal }) => fetchFriends(signal),
    enabled: watching,
    staleTime: 0,
    refetchInterval: ASK_AGAIN_MS,
  });

/** An answer from before a change must not win, so call this before the change is shown */
export const stopAsking = () => queryClient.cancelQueries({ queryKey: KEY });

export async function refreshFriends() {
  await stopAsking();
  await queryClient.fetchQuery({
    queryKey: KEY,
    queryFn: ({ signal }) => fetchFriends(signal),
    staleTime: 0,
  });
}

/** The part after # never goes to a server, so the code is in nobody's logs */
export const linkOf = (code: string) =>
  `${Platform.OS === 'web' ? window.location.origin : LIVE_SITE}/join#${code}`;

/** Gives the link. The tap that calls this is the yes to showing their name */
export async function inviteAs(name: string, circleId?: string): Promise<string> {
  await saveName(name);
  return linkOf(await makeInvite(circleId));
}

/** Gives the circle that the invite was for, if it was for one */
export async function joinAs(name: string, code: string): Promise<string | null> {
  await saveName(name);
  const circleId = await acceptInvite(code);
  // They are friends now. If only this fails, Circle asks again by itself
  await refreshFriends().catch(() => {});
  return circles.get().circles.some(({ id }) => id === circleId) ? circleId : null;
}

/** After the backend has removed them. An answer from before that must not bring them back */
export async function forgetFriend(id: string): Promise<void> {
  void circles.set((all) => ({
    ...all,
    friends: all.friends.filter((friend) => friend.id !== id),
  }));
  await refreshFriends().catch(() => {});
}
