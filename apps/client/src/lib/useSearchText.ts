import { useEffect, useRef, useState } from 'react';

import { MIN_SEARCH_LETTERS } from '@/lib/api/books';

/** Books we do not have yet can take seconds, so do not search on each letter */
const INTERVAL_MS = 500;

/**
 * What to search for while someone types: the first letters that are enough at once, and then the
 * newest text at most once in each interval. The last text always follows, so the books match it.
 * The second value searches now.
 */
export function useSearchText(text: string): [string, () => void] {
  const [searched, setSearched] = useState(text);
  const last = useRef(-Infinity);
  useEffect(() => {
    if (text === searched) return;
    const search = () => {
      // Too short to search for, so the next letter does not have to wait
      last.current = text.length < MIN_SEARCH_LETTERS ? -Infinity : Date.now();
      setSearched(text);
    };
    const wait = Math.max(0, last.current + INTERVAL_MS - Date.now());
    const timer = setTimeout(search, text.length < MIN_SEARCH_LETTERS ? 0 : wait);
    return () => clearTimeout(timer);
  }, [text, searched]);
  return [
    searched,
    () => {
      last.current = Date.now();
      setSearched(text);
    },
  ];
}
