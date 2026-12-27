import AsyncStorage from '@react-native-async-storage/async-storage';
import { useSyncExternalStore } from 'react';
import { Platform } from 'react-native';

/** Everything under this belongs to the reader, and goes when they delete their data */
const MINE = 'blurt.mine.';

/**
 * What was on the disk when the app opened. A file runs only when a screen first needs it, so
 * some values are made long after this is read.
 */
let onDisk = new Map<string, string>();

type Store = {
  load: () => void;
  empty: () => Promise<void>;
  /** Takes what another tab saved, or null if it removed the value */
  take: (text: string | null) => void;
};
const stores = new Map<string, Store>();

// Two tabs share one disk. If they did not share changes, the last one to write would win, and
// a recording from the other tab would be lost
if (Platform.OS === 'web' && typeof window !== 'undefined') {
  window.addEventListener('storage', ({ key, newValue }) => {
    if (key !== null) stores.get(key)?.take(newValue);
  });
}

/** Reads every saved value. Runs once, before the first screen */
export async function loadPersisted(): Promise<void> {
  try {
    const keys = (await AsyncStorage.getAllKeys()).filter((key) => key.startsWith(MINE));
    const found = await Promise.all(
      keys.map(async (key) => [key, await AsyncStorage.getItem(key)] as const),
    );
    onDisk = new Map(found.filter((item): item is [string, string] => item[1] !== null));
  } catch {
    // Unreadable, so everything starts from its first value
  }
  stores.forEach((store) => store.load());
}

/** Puts every saved value back to its start, also those that no screen has used yet */
export async function emptyPersisted(): Promise<void> {
  const unused = [...onDisk.keys()].filter((key) => !stores.has(key));
  onDisk.clear();
  await Promise.all([
    ...[...stores.values()].map((store) => store.empty()),
    ...unused.map((key) => AsyncStorage.removeItem(key)),
  ]);
}

/** A value that stays on this phone or browser, and redraws the screens that use it */
export function persisted<T>(name: string, initial: T) {
  const key = MINE + name;
  let value = initial;
  const listeners = new Set<() => void>();
  let writing = Promise.resolve();

  const take = (text: string | null) => {
    try {
      value = text === null ? initial : (JSON.parse(text) as T);
    } catch {
      // Unreadable, so keep what we have
    }
    listeners.forEach((listener) => listener());
  };
  const load = () => {
    const saved = onDisk.get(key);
    if (saved !== undefined) take(saved);
  };

  const store = {
    get: () => value,
    /** Shows the change at once. Wait for the promise only if it must survive a crash */
    set: (change: (current: T) => T): Promise<void> => {
      value = change(value);
      listeners.forEach((listener) => listener());
      // If it cannot be saved, it still holds until the app closes
      const text = JSON.stringify(value);
      writing = writing.then(() => AsyncStorage.setItem(key, text)).catch(() => {});
      return writing;
    },
    subscribe: (listener: () => void) => {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
  };
  stores.set(key, { load, take, empty: () => store.set(() => initial) });
  load();
  return store;
}

export function usePersisted<T>(store: {
  get: () => T;
  subscribe: (listener: () => void) => () => void;
}): T {
  return useSyncExternalStore(store.subscribe, store.get, store.get);
}
