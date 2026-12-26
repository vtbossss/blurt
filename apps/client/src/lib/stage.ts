import { router } from 'expo-router';
import { useSyncExternalStore } from 'react';

/**
 * The voice stage on Home, on a wide screen: either ready to talk, or playing the recap.
 * `start` asks it to begin recording. It is not in the address, because then a page reload
 * would turn the microphone on by itself.
 */
type Stage = { mode: 'talk' | 'recap'; start: boolean };

let stage: Stage = { mode: 'talk', start: false };
const listeners = new Set<() => void>();

function setStage(next: Stage) {
  stage = next;
  listeners.forEach((listener) => listener());
}

const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
};
const get = () => stage;

export const useStage = () => useSyncExternalStore(subscribe, get, get);

/** Call once recording has begun, so it does not begin again */
export const startTaken = () => setStage({ mode: 'talk', start: false });

/** The next talk screen begins to record as soon as it opens */
export const askToTalk = () => setStage({ mode: 'talk', start: true });

/** One tap on any mic goes straight to recording */
export function startTalking(wide: boolean) {
  askToTalk();
  if (wide) router.navigate('/');
  else router.push('/talk');
}

export function openRecap(wide: boolean) {
  if (wide) {
    setStage({ mode: 'recap', start: false });
    router.navigate('/');
  } else {
    router.push('/recap');
  }
}

export const closeRecap = () => setStage({ mode: 'talk', start: false });
