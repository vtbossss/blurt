import { useIsFocused } from 'expo-router';
import { useEffect, type RefObject } from 'react';

type Action = (() => void) | null;

const TYPING = 'input, textarea, [contenteditable="true"]';
/** Space already does something in these */
const USES_SPACE = `${TYPING}, button, a, [role="button"], [role="link"], [role="radio"]`;
/** They are recording, and leaving the page would stop that */
const RECORDING = '[role="timer"]';
const DIALOG = '[role="dialog"]';

const isMac =
  typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform);
/** What people call the keys that save */
export const saveKeys: string | null = isMac ? '⌘ ↵' : 'Ctrl ↵';

/** True for someone with a mouse, who most probably has a keyboard too */
export const hasKeys =
  typeof window !== 'undefined' &&
  Boolean(window.matchMedia?.('(hover: hover) and (pointer: fine)').matches);

/** Runs the action for a key, unless they are typing, or a sheet or the tour is on top */
export function useShortcut(key: 'Space' | '/', action: Action) {
  // The other tabs stay on the page, out of sight
  const focused = useIsFocused();
  useEffect(() => {
    if (!action || !focused) return;
    const onKeyDown = (event: KeyboardEvent) => {
      const target = event.target as Element | null;
      if (event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
      if (key === 'Space' ? event.code !== key : event.key !== key) return;
      if (target?.closest(key === 'Space' ? USES_SPACE : TYPING)) return;
      if (document.querySelector(DIALOG)) return;
      if (key === '/' && document.querySelector(RECORDING)) return;
      event.preventDefault();
      action();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [key, action, focused]);
}

/** Cmd+Enter or Ctrl+Enter presses this button, while they type beside it */
export function useSaveKey(button: RefObject<unknown>, action: Action) {
  useEffect(() => {
    if (!action) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== 'Enter' || !(event.metaKey || event.ctrlKey)) return;
      if (event.repeat || event.isComposing) return;
      const field = (event.target as Element | null)?.closest(TYPING);
      const own = button.current as Element | null;
      // Words in a sheet must not press a button on the page below it
      if (!field || !own || field.closest(DIALOG) !== own.closest(DIALOG)) return;
      event.preventDefault();
      // Some fields also save with Enter alone, and once is enough
      event.stopPropagation();
      action();
    };
    window.addEventListener('keydown', onKeyDown, true);
    return () => window.removeEventListener('keydown', onKeyDown, true);
  }, [button, action]);
}
