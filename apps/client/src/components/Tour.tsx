import {
  TourGuideOverlay,
  TourGuideProvider,
  TourTarget,
  useTourGuide,
  type TourButtonProps,
  type TourGuideConfig,
  type TourProgressProps,
  type TourStep,
} from '@wrack/react-native-tour-guide';
import { useEffect, type ReactNode } from 'react';
import {
  AccessibilityInfo,
  BackHandler,
  Pressable,
  StyleSheet,
  useWindowDimensions,
  type StyleProp,
  type ViewStyle,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useTranslation } from '@/lib/i18n';
import { radius, space, textSizes, useTheme } from '@/lib/theme';
import { useScriptFonts } from '@/lib/theme/fonts';
import { splitByScript } from '@/lib/theme/scripts';
import { useCalm } from '@/lib/useCalm';

import { Button } from './Button';
import { roomFor, Text } from './Text';

/** What the tour can point at */
export type Spot = 'bigMic' | 'recap' | 'journal' | 'circle' | 'globe' | 'you';

export type TourStop = { spot: Spot; title: string; text: string };

export type TourSpotProps = {
  spot: Spot;
  style?: StyleProp<ViewStyle>;
  children: ReactNode;
};

/** Put it around a button, so that the tour can find it. Give it the corners of the button */
export const TourSpot = ({ spot, ...rest }: TourSpotProps) => (
  <TourTarget id={spot} {...rest} />
);

/** Goes around the whole app. The tour shows on top of everything in it. For the web, see Tour.web.tsx */
export const TourStage = ({ children }: { children: ReactNode }) => (
  <TourGuideProvider>
    {children}
    <TourGuideOverlay />
    <BackSkips />
  </TourGuideProvider>
);

/**
 * The tour is a layer in the app, not a popup, so Android's back button would go back in the
 * page under it. Like the popup before, back ends the tour instead
 */
function BackSkips() {
  const { isActive, skipTour } = useTourGuide();
  useEffect(() => {
    if (!isActive) return;
    const back = BackHandler.addEventListener('hardwareBackPress', () => {
      skipTour();
      return true;
    });
    return () => back.remove();
  }, [isActive, skipTour]);
  return null;
}

/** Small, because it stands beside the title */
function Skip({ label, onPress }: TourButtonProps) {
  const { theme } = useTheme();
  return (
    <Pressable role="button" hitSlop={space.md} onPress={onPress} style={styles.skip}>
      <Text weight="semibold" color={theme.accent}>
        {label}
      </Text>
    </Pressable>
  );
}

function Progress({ currentStep, totalSteps }: TourProgressProps) {
  const { theme } = useTheme();
  return (
    <Text size="small" color={theme.muted}>
      {`${currentStep + 1} / ${totalSteps}`}
    </Text>
  );
}

const Main = ({ label, onPress }: TourButtonProps) => (
  <Button label={label} onPress={onPress} />
);

const WIDEST = 340;

/** Starts a tour of these stops */
export function useTour(): (stops: TourStop[]) => void {
  const look = useTourLook();
  const { startTour } = useTourGuide();
  return (stops) => {
    const say = (at: number) => {
      const now = stops[at];
      if (now) AccessibilityInfo.announceForAccessibility(`${now.title}. ${now.text}`);
    };
    const steps = stops.map(({ spot, title, text }, at): TourStep => ({
      id: spot,
      targetId: spot,
      title,
      description: text,
      tooltipPosition: 'auto',
      hideSkipButton: at === stops.length - 1,
    }));
    startTour(steps, {
      ...look,
      onTourStart: () => say(0),
      onStepChange: (_, to) => say(to),
    });
  };
}

/** The tour in our colours, fonts and words */
function useTourLook(): TourGuideConfig {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const calm = useCalm();
  const { width } = useWindowDimensions();
  // The library draws these texts itself, so it cannot pick a font for each script like Text
  const script = splitByScript(t('tour.next'))[0]?.script ?? 'latin';
  const title = useScriptFonts([script], 'semibold')(script);
  const text = useScriptFonts([script], 'regular')(script);
  const { fontSize, lineHeight } = textSizes.body;
  return {
    insets,
    // A layer in the app, not a popup. Then the library measures where its own layer is. As a
    // popup it adds the status bar to every place a second time, because our app already draws
    // under the status bar, so the light was too low on Android (#201). Taps outside the light
    // still stop at the dark layer
    overlayMode: 'inline',
    tooltipWidth: Math.min(WIDEST, width - 2 * space.lg),
    // Its own labels for screen readers are in English only
    enableAccessibility: false,
    enableBackButton: false,
    nextButtonText: t('tour.next'),
    skipButtonText: t('tour.skip'),
    doneButtonText: t('tour.done'),
    motion: calm ? 'none' : 'morph',
    components: { NextButton: Main, SkipButton: Skip, StepCounter: Progress },
    spotlightStyles: { overlayColor: theme.silk[4], overlayOpacity: 0.72 },
    tooltipStyles: {
      backgroundColor: theme.background,
      borderRadius: radius.lg,
      titleStyle: {
        fontSize: 19,
        lineHeight: roomFor(script, 19, 28),
        color: theme.ink,
        fontFamily: title,
        fontWeight: 'normal',
      },
      descriptionStyle: {
        fontSize,
        lineHeight: roomFor(script, fontSize, lineHeight),
        color: theme.ink,
        fontFamily: text,
        fontWeight: 'normal',
      },
      // Flat, like the rest of the app
      containerStyle: { shadowOpacity: 0, elevation: 0 },
    },
  };
}

const styles = StyleSheet.create({ skip: { marginLeft: space.md } });
