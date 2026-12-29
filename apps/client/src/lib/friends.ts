/**
 * Real friends, from an invite link. They live in the same place on the device as the example
 * friends, so every screen shows them in the same way. The rules are in docs/api-contract.md.
 */
import { useQuery } from '@tanstack/react-query';
import { Platform } from 'react-native';

import { acceptInvite, listFriends, makeInvite, saveName } from '@/lib/api/friends';
import { circles, type Friend } from '@/lib/circles';
import { t } from '@/lib/i18n';
import { queryClient } from '@/lib/queries';

const KEY = ['friends'];
/** While someone waits for a friend to accept, the friend shows up by themselves */
const ASK_AGAIN_MS = 15_000;
const LIVE_SITE = 'https://blurt.vtbossss.com';

/** The examples go as soon as there is a real friend. Until then, they can stay */
async function fetchFriends(signal: AbortSignal): Promise<null> {
  const friends = await listFriends();
  if (signal.aborted) return null;
  const { friends: before, example } = circles.get();
  const nothingNew = friends.length === 0 && (example !== null || before.length === 0);
  if (!nothingNew) {
    void circles.set((all) =>
      all.example ? { friends, circles: [], example: null } : { ...all, friends },
    );
  }
  return null;
}

/** Keeps the friends on this device up to date while a screen shows them */
export const useFreshFriends = (watching: boolean) =>
  useQuery({
    queryKey: KEY,
    queryFn: ({ signal }) => fetchFriends(signal),
    enabled: watching,
    staleTime: 0,
    refetchInterval: ASK_AGAIN_MS,
  });

/** An answer from before the change must not win, so stop it and ask again */
async function refreshFriends() {
  await queryClient.cancelQueries({ queryKey: KEY });
  await queryClient.fetchQuery({
    queryKey: KEY,
    queryFn: ({ signal }) => fetchFriends(signal),
    staleTime: 0,
  });
}

/** Someone can take their name away again */
export const nameOf = ({ name }: Pick<Friend, 'name'>) => name || t('circle.someone');

/** The part after # never goes to a server, so the code is in nobody's logs */
export const linkOf = (code: string) =>
  `${Platform.OS === 'web' ? window.location.origin : LIVE_SITE}/join#${code}`;

/** Gives the link. The tap that calls this is the yes to showing their name */
export async function inviteAs(name: string): Promise<string> {
  await saveName(name);
  return linkOf(await makeInvite());
}

export async function joinAs(name: string, code: string): Promise<void> {
  await saveName(name);
  await acceptInvite(code);
  // They are friends now. If only this fails, Circle asks again by itself
  await refreshFriends().catch(() => {});
}

/** After the backend has removed them. An answer from before that must not bring them back */
export async function forgetFriend(id: string): Promise<void> {
  void circles.set((all) => ({
    ...all,
    friends: all.friends.filter((friend) => friend.id !== id),
  }));
  await refreshFriends().catch(() => {});
}
