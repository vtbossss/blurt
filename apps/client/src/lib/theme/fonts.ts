import { Baloo2_400Regular } from '@expo-google-fonts/baloo-2/400Regular';
import { Baloo2_500Medium } from '@expo-google-fonts/baloo-2/500Medium';
import { Baloo2_600SemiBold } from '@expo-google-fonts/baloo-2/600SemiBold';
import { BalooBhai2_400Regular } from '@expo-google-fonts/baloo-bhai-2/400Regular';
import { BalooBhai2_500Medium } from '@expo-google-fonts/baloo-bhai-2/500Medium';
import { BalooBhai2_600SemiBold } from '@expo-google-fonts/baloo-bhai-2/600SemiBold';
import { BalooBhaina2_400Regular } from '@expo-google-fonts/baloo-bhaina-2/400Regular';
import { BalooBhaina2_500Medium } from '@expo-google-fonts/baloo-bhaina-2/500Medium';
import { BalooBhaina2_600SemiBold } from '@expo-google-fonts/baloo-bhaina-2/600SemiBold';
import { BalooChettan2_400Regular } from '@expo-google-fonts/baloo-chettan-2/400Regular';
import { BalooChettan2_500Medium } from '@expo-google-fonts/baloo-chettan-2/500Medium';
import { BalooChettan2_600SemiBold } from '@expo-google-fonts/baloo-chettan-2/600SemiBold';
import { BalooDa2_400Regular } from '@expo-google-fonts/baloo-da-2/400Regular';
import { BalooDa2_500Medium } from '@expo-google-fonts/baloo-da-2/500Medium';
import { BalooDa2_600SemiBold } from '@expo-google-fonts/baloo-da-2/600SemiBold';
import { BalooPaaji2_400Regular } from '@expo-google-fonts/baloo-paaji-2/400Regular';
import { BalooPaaji2_500Medium } from '@expo-google-fonts/baloo-paaji-2/500Medium';
import { BalooPaaji2_600SemiBold } from '@expo-google-fonts/baloo-paaji-2/600SemiBold';
import { BalooTamma2_400Regular } from '@expo-google-fonts/baloo-tamma-2/400Regular';
import { BalooTamma2_500Medium } from '@expo-google-fonts/baloo-tamma-2/500Medium';
import { BalooTamma2_600SemiBold } from '@expo-google-fonts/baloo-tamma-2/600SemiBold';
import { BalooTammudu2_400Regular } from '@expo-google-fonts/baloo-tammudu-2/400Regular';
import { BalooTammudu2_500Medium } from '@expo-google-fonts/baloo-tammudu-2/500Medium';
import { BalooTammudu2_600SemiBold } from '@expo-google-fonts/baloo-tammudu-2/600SemiBold';
import { BalooThambi2_400Regular } from '@expo-google-fonts/baloo-thambi-2/400Regular';
import { BalooThambi2_500Medium } from '@expo-google-fonts/baloo-thambi-2/500Medium';
import { BalooThambi2_600SemiBold } from '@expo-google-fonts/baloo-thambi-2/600SemiBold';
import { Fredoka_400Regular } from '@expo-google-fonts/fredoka/400Regular';
import { Fredoka_500Medium } from '@expo-google-fonts/fredoka/500Medium';
import { Fredoka_600SemiBold } from '@expo-google-fonts/fredoka/600SemiBold';
import * as Font from 'expo-font';
import { useEffect, useState } from 'react';

import type { Script } from './scripts';

export type Weight = 'regular' | 'medium' | 'semibold';

/** Fredoka has no Indian letters, so each Indian script has a matching Baloo font */
const FILES: Record<Script, Record<Weight, number>> = {
  latin: {
    regular: Fredoka_400Regular,
    medium: Fredoka_500Medium,
    semibold: Fredoka_600SemiBold,
  },
  devanagari: {
    regular: Baloo2_400Regular,
    medium: Baloo2_500Medium,
    semibold: Baloo2_600SemiBold,
  },
  bengali: {
    regular: BalooDa2_400Regular,
    medium: BalooDa2_500Medium,
    semibold: BalooDa2_600SemiBold,
  },
  gurmukhi: {
    regular: BalooPaaji2_400Regular,
    medium: BalooPaaji2_500Medium,
    semibold: BalooPaaji2_600SemiBold,
  },
  gujarati: {
    regular: BalooBhai2_400Regular,
    medium: BalooBhai2_500Medium,
    semibold: BalooBhai2_600SemiBold,
  },
  odia: {
    regular: BalooBhaina2_400Regular,
    medium: BalooBhaina2_500Medium,
    semibold: BalooBhaina2_600SemiBold,
  },
  tamil: {
    regular: BalooThambi2_400Regular,
    medium: BalooThambi2_500Medium,
    semibold: BalooThambi2_600SemiBold,
  },
  telugu: {
    regular: BalooTammudu2_400Regular,
    medium: BalooTammudu2_500Medium,
    semibold: BalooTammudu2_600SemiBold,
  },
  kannada: {
    regular: BalooTamma2_400Regular,
    medium: BalooTamma2_500Medium,
    semibold: BalooTamma2_600SemiBold,
  },
  malayalam: {
    regular: BalooChettan2_400Regular,
    medium: BalooChettan2_500Medium,
    semibold: BalooChettan2_600SemiBold,
  },
};

export const fontName = (script: Script, weight: Weight) => `blurt-${script}-${weight}`;

const load = (script: Script, weight: Weight) =>
  Font.loadAsync({ [fontName(script, weight)]: FILES[script][weight] });

/** Needed before the first screen. The Indian scripts load when some text needs them */
export const loadMainFont = () =>
  Promise.all([
    load('latin', 'regular'),
    load('latin', 'medium'),
    load('latin', 'semibold'),
  ]);

/** Gets the fonts for the language of the app early, so that its words do not change shape */
export const loadFontsFor = (script: Script) =>
  Promise.all([
    load(script, 'regular'),
    load(script, 'medium'),
    load(script, 'semibold'),
  ]);

/**
 * Loads the fonts these scripts need, and draws again when they arrive.
 * Until then, and if one fails, the phone's own font shows the text.
 */
export function useScriptFonts(scripts: Script[], weight: Weight) {
  const [, setLoaded] = useState(0);
  const wanted = [...new Set(scripts)].sort().join();

  useEffect(() => {
    let mounted = true;
    for (const script of wanted.split(',').filter(Boolean) as Script[]) {
      if (Font.isLoaded(fontName(script, weight))) continue;
      load(script, weight).then(
        () => mounted && setLoaded((count) => count + 1),
        () => {},
      );
    }
    return () => {
      mounted = false;
    };
  }, [wanted, weight]);

  return (script: Script) =>
    Font.isLoaded(fontName(script, weight)) ? fontName(script, weight) : undefined;
}
