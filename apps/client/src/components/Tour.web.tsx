import { driver, type Driver, type Side } from 'driver.js';
import 'driver.js/dist/driver.css';
import { useIsFocused } from 'expo-router';
import { useEffect, useRef, type ReactNode } from 'react';
import { View, type ViewProps } from 'react-native';

import { useTranslation } from '@/lib/i18n';
import { radius, useTheme } from '@/lib/theme';
import { useScriptFonts } from '@/lib/theme/fonts';
import { splitByScript } from '@/lib/theme/scripts';
import { useCalm } from '@/lib/useCalm';
import { useIsWide } from '@/lib/useIsWide';

import type { Spot, TourSpotProps, TourStop } from './Tour';
import './Tour.css';

/** Room around the button that the light is on */
const ROOM = 4;

/** Put it around a button, so that the tour can find it */
export function TourSpot({ spot, ...rest }: TourSpotProps) {
  // React Native's own types do not know that the web turns this into data-tour
  const mark = { dataSet: { tour: spot } } as ViewProps;
  return <View {...rest} {...mark} />;
}

/** driver.js draws on top of the page by itself */
export const TourStage = ({ children }: { children: ReactNode }) => children;

/** The one that people can see: a page below this one can have the same button */
const find = (spot: Spot) =>
  [...document.querySelectorAll(`[data-tour="${spot}"]`)].find(
    (element) => element.getClientRects().length > 0,
  );

/** Starts a tour of these stops, with a light that slides from one to the next */
export function useTour(): (stops: TourStop[]) => void {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const calm = useCalm();
  const wide = useIsWide();
  const script = splitByScript(t('tour.next'))[0]?.script ?? 'latin';
  const bold = useScriptFonts([script], 'semibold')(script);
  const regular = useScriptFonts([script], 'regular')(script);

  // It must not stay on top of another page, for example after the browser's back button
  const running = useRef<Driver>(null);
  const focused = useIsFocused();
  useEffect(() => {
    if (!focused) return;
    return () => running.current?.destroy();
  }, [focused]);

  const sideOf = (spot: Spot): Side => {
    if (spot === 'recap') return 'bottom';
    if (spot === 'bigMic') return wide ? 'bottom' : 'top';
    return wide ? 'right' : 'top';
  };
  const look = {
    '--tour-background': theme.background,
    '--tour-ink': theme.ink,
    '--tour-muted': theme.muted,
    '--tour-accent': theme.accent,
    '--tour-on-accent': theme.onAccent,
    '--tour-bold': bold,
    '--tour-regular': regular,
  };

  return (stops) => {
    running.current?.destroy();
    running.current = driver({
      animate: !calm,
      overlayColor: theme.silk[4],
      overlayOpacity: 0.72,
      overlayClickBehavior: 'none',
      // Going on is with Next only, so that nobody leaves the tour by accident
      disableActiveInteraction: true,
      stagePadding: ROOM,
      stageRadius: radius.lg,
      popoverClass: 'blurt-tour',
      showProgress: true,
      progressText: '{{current}} / {{total}}',
      nextBtnText: t('tour.next'),
      doneBtnText: t('tour.done'),
      closeBtnLabel: t('tour.skip'),
      onPopoverRender: ({ wrapper, closeButton }) => {
        for (const [name, value] of Object.entries(look))
          wrapper.style.setProperty(name, value ?? null);
        closeButton.textContent = t('tour.skip');
      },
      steps: stops.flatMap(({ spot, title, text }, at) =>
        find(spot)
          ? {
              element: () => find(spot)!,
              popover: {
                title,
                description: text,
                side: sideOf(spot),
                align: 'center' as const,
                showButtons:
                  at === stops.length - 1 ? ['next' as const] : ['next', 'close'],
              },
            }
          : [],
      ),
    });
    running.current.drive();
  };
}
