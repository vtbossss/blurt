import { useEffect, useState } from 'react';
import { AccessibilityInfo } from 'react-native';

/** True if someone asked their phone or computer for less motion */
export function useCalm(): boolean {
  const [calm, setCalm] = useState(false);
  useEffect(() => {
    void AccessibilityInfo.isReduceMotionEnabled()
      .then(setCalm)
      .catch(() => {});
    const change = AccessibilityInfo.addEventListener('reduceMotionChanged', setCalm);
    return () => change?.remove();
  }, []);
  return calm;
}
