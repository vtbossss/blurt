/**
 * Every word that the app shows comes from `src/locales`, with one file for each language.
 * In a component, use `const { t } = useTranslation()`, so that it draws again when the
 * language changes. Everywhere else, use `t` from here.
 */
import { getLocales } from 'expo-localization';
import { createInstance } from 'i18next';
import { Platform } from 'react-native';
import { initReactI18next } from 'react-i18next';

import { storage } from '@/lib/storage';
import bn from '@/locales/bn.json';
import en from '@/locales/en.json';
import gu from '@/locales/gu.json';
import hi from '@/locales/hi.json';
import kn from '@/locales/kn.json';
import ml from '@/locales/ml.json';
import mr from '@/locales/mr.json';
import or from '@/locales/or.json';
import pa from '@/locales/pa.json';
import ta from '@/locales/ta.json';
import te from '@/locales/te.json';

import { isLanguage, type AppLanguage } from './languages';

export { useTranslation } from 'react-i18next';
export { languageIds, languages, type AppLanguage } from './languages';

const STORAGE_KEY = 'blurt.language';

export const texts = { en, hi, bn, mr, te, ta, gu, kn, or, ml, pa } satisfies Record<
  AppLanguage,
  typeof en
>;

/** The first language of this device that Blurt has, or English */
const deviceLanguage = (): AppLanguage =>
  getLocales()
    .map(({ languageCode }) => languageCode)
    .find(isLanguage) ?? 'en';

const i18n = createInstance();
void i18n.use(initReactI18next).init({
  resources: Object.fromEntries(
    Object.entries(texts).map(([id, translation]) => [id, { translation }]),
  ),
  lng: 'en',
  fallbackLng: 'en',
  // React already makes text safe
  interpolation: { escapeValue: false },
  // Everything is inside the app, so there is nothing to wait for
  initAsync: false,
});

export const t = i18n.t;

/** The texts of one language, whatever the app speaks now */
export const i18nFor = (language: AppLanguage) => i18n.getFixedT(language);

export const currentLanguage = () => i18n.language as AppLanguage;

/** For dates and times. With 0 to 9, like every other number in the app */
export const dateLocale = () => `${currentLanguage()}-IN-u-nu-latn`;

async function show(language: AppLanguage) {
  await i18n.changeLanguage(language);
  // Tells screen readers which voice to use
  if (Platform.OS === 'web') document.documentElement.lang = language;
}

/** Null follows the device */
let choice: AppLanguage | null = null;

export const languageChoice = () => choice;

export async function loadLanguage(): Promise<void> {
  const saved = await storage.get(STORAGE_KEY).catch(() => null);
  choice = isLanguage(saved) ? saved : null;
  await show(choice ?? deviceLanguage());
}

export async function chooseLanguage(language: AppLanguage | null): Promise<void> {
  choice = language;
  // If it cannot be saved, the choice still holds until the app closes
  void Promise.resolve(
    language ? storage.set(STORAGE_KEY, language) : storage.remove(STORAGE_KEY),
  ).catch(() => {});
  await show(language ?? deviceLanguage());
}
