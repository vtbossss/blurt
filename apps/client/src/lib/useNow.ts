import { useEffect, useState } from 'react';

const MINUTE_MS = 60_000;

/** The time, fresh to the minute, for apps that stay open while someone reads */
export function useNow(): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), MINUTE_MS);
    return () => clearInterval(timer);
  }, []);
  return now;
}
