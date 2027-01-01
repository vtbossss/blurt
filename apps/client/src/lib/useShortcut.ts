import type { RefObject } from 'react';

type Action = (() => void) | null;

/** Phones have no keys for this. See useShortcut.web.ts */
export function useShortcut(_key: 'Space' | '/', _action: Action) {}

export function useSaveKey(_button: RefObject<unknown>, _action: Action) {}

/** What people call the keys that save. Null where nobody has them */
export const saveKeys: string | null = null;

/** True for someone with a mouse, who most probably has a keyboard too */
export const hasKeys = false;
