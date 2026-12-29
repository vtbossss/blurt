import { useIsFocused } from 'expo-router';
import { useEffect, useRef } from 'react';

import { useTour, type Spot, type TourStop } from '@/components/Tour';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { useStage } from '@/lib/stage';

import { tourSeen } from './tourSeen';

/** Lets the page settle, so that nothing moves under the light */
const SETTLE_MS = 500;

type Home = {
  hasRecap: boolean;
  /** Something can still appear on Home, and push the buttons away */
  loading: boolean;
};

/** Points at the few buttons that matter: right after the first steps, and when they ask again */
export function useHomeTour({ hasRecap, loading }: Home) {
  const { t } = useTranslation();
  const startTour = useTour();
  const focused = useIsFocused();
  const { mode, start } = useStage();
  const seen = usePersisted(tourSeen);

  // Never cover the button that stops a recording
  const talking = useRef(false);
  useEffect(() => {
    if (start) talking.current = true;
    if (!focused) talking.current = false;
  }, [start, focused]);

  const stop = (spot: Spot, title: string, text: string): TourStop => ({
    spot,
    title,
    text,
  });
  const begin = useRef(() => {});
  useEffect(() => {
    begin.current = () => {
      if (talking.current) return;
      void tourSeen.set(() => true);
      startTour([
        stop('bigMic', t('talk.question'), t('tour.micText')),
        ...(hasRecap ? [stop('recap', t('tour.recap'), t('tour.recapText'))] : []),
        // Every other page in the menu, in its order there
        stop('journal', t('tour.journal'), t('tour.journalText')),
        stop('circle', t('tour.circle'), t('tour.circleText')),
        stop('community', t('menu.community'), t('community.popular')),
        stop('you', t('tour.you'), t('tour.youText')),
      ]);
    };
  });

  const ready = focused && !loading && !seen && mode === 'talk' && !start;
  useEffect(() => {
    if (!ready) return;
    const timer = setTimeout(() => begin.current(), SETTLE_MS);
    return () => clearTimeout(timer);
  }, [ready]);
}
