import 'i18next';

import type en from '@/locales/en.json';

/** Makes a text that does not exist a type error */
declare module 'i18next' {
  interface CustomTypeOptions {
    resources: { translation: typeof en };
  }
}
