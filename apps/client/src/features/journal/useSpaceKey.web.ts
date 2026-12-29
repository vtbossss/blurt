import { useEffect } from 'react';

/** Space already does something in these */
const USES_SPACE =
  'input, textarea, button, a, [role="button"], [role="link"], [role="dialog"]';

/** A sheet or the tour is on top, so the mic is not the thing in front of them */
const covered = () => document.querySelector('[role="dialog"]') !== null;

/** Runs the action when someone presses Space, unless they are typing or on a button */
export function useSpaceKey(action: (() => void) | null) {
  useEffect(() => {
    if (!action) return;
    const onKeyDown = (event: KeyboardEvent) => {
      const target = event.target as Element | null;
      if (event.code !== 'Space' || event.repeat || target?.closest(USES_SPACE)) return;
      if (covered()) return;
      event.preventDefault();
      action();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [action]);
}
