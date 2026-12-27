import { useTourGuide, type TourStep } from '@wrack/react-native-tour-guide';
import { useIsFocused } from 'expo-router';
import { useEffect, useRef } from 'react';
import { AccessibilityInfo } from 'react-native';

import { useTourLook, type Spot } from '@/components/Tour';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { useStage } from '@/lib/stage';
import { useIsWide } from '@/lib/useIsWide';

import { tourSeen } from './tourSeen';

/** Lets the page settle, so that nothing moves under the light */
const SETTLE_MS = 500;

/** Points at the few buttons that matter, the first time someone sees Home with a book */
export function useHomeTour({ hasRecap }: { hasRecap: boolean }) {
  const { t } = useTranslation();
  const wide = useIsWide();
  const look = useTourLook();
  const { startTour, isActive } = useTourGuide();
  const focused = useIsFocused();
  const { mode, start } = useStage();
  const seen = usePersisted(tourSeen);

  // Never cover the button that stops a recording
  const talking = useRef(false);
  useEffect(() => {
    if (start) talking.current = true;
    if (!focused) talking.current = false;
  }, [start, focused]);

  const step = (spot: Spot, title: string, description: string): TourStep => ({
    id: spot,
    targetId: spot,
    title,
    description,
    tooltipPosition: 'auto',
  });
  const steps = [
    step(wide ? 'bigMic' : 'mic', t('tour.mic'), t('tour.micText')),
    ...(hasRecap ? [step('recap', t('tour.recap'), t('tour.recapText'))] : []),
    step('chapter', t('tour.place'), t('tour.placeText')),
    step('journal', t('tour.journal'), t('tour.journalText')),
    { ...step('you', t('tour.you'), t('tour.youText')), hideSkipButton: true },
  ];
  const say = (at: number) => {
    const now = steps[at];
    if (now)
      AccessibilityInfo.announceForAccessibility(`${now.title}. ${now.description}`);
  };

  const begin = useRef(() => {});
  useEffect(() => {
    begin.current = () => {
      if (talking.current) return;
      void tourSeen.set(() => true);
      startTour(steps, {
        ...look,
        onTourStart: () => say(0),
        onStepChange: (_, to) => say(to),
      });
    };
  });

  const ready = focused && !seen && !isActive && mode === 'talk' && !start;
  useEffect(() => {
    if (!ready) return;
    const timer = setTimeout(() => begin.current(), SETTLE_MS);
    return () => clearTimeout(timer);
  }, [ready]);
}
