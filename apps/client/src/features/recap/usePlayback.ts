import { useCallback, useEffect, useState } from 'react';

const TICK_MS = 100;

/**
 * STAND-IN for the sound. It moves through the text at speaking speed, so that the screen
 * can be tried today. Once a recap has an `audio_url`, use a player from `expo-audio` here
 * and keep the same answer.
 */
export function usePlayback(seconds: number) {
  const [position, setPosition] = useState(0);
  const [wanted, setWanted] = useState(false);
  const ended = position >= seconds;
  const playing = wanted && !ended;

  useEffect(() => {
    if (!playing) return;
    const timer = setInterval(
      () => setPosition((now) => Math.min(seconds, now + TICK_MS / 1000)),
      TICK_MS,
    );
    return () => clearInterval(timer);
  }, [playing, seconds]);

  const replay = useCallback(() => {
    setPosition(0);
    setWanted(true);
  }, []);

  return {
    position,
    playing,
    ended,
    replay,
    toggle: () => (ended ? replay() : setWanted(!wanted)),
  };
}
