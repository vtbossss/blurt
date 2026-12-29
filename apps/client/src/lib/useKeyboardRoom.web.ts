import { useSyncExternalStore } from 'react';

/** Browsers move their own bars too. Those are lower than any keyboard */
const LOWEST_KEYBOARD = 120;

function subscribe(listener: () => void) {
  const view = window.visualViewport;
  view?.addEventListener('resize', listener);
  view?.addEventListener('scroll', listener);
  return () => {
    view?.removeEventListener('resize', listener);
    view?.removeEventListener('scroll', listener);
  };
}

function covered(): number {
  const view = window.visualViewport;
  // Someone who zooms in sees less of the page too, but there is no keyboard
  if (!view || view.scale > 1.01) return 0;
  const room = Math.round(window.innerHeight - view.height - view.offsetTop);
  return room < LOWEST_KEYBOARD ? 0 : room;
}

/** How much of the page the keyboard covers. In a phone's browser, it slides over the page */
export const useKeyboardRoom = () => useSyncExternalStore(subscribe, covered, () => 0);
