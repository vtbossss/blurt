import type { IconName } from '@/components/Icon';
import { languageChoice, languages, useTranslation } from '@/lib/i18n';
import { useLogin } from '@/lib/login';
import { useSettings } from '@/lib/queries';
import { useTheme } from '@/lib/theme';

import { languageName, scriptName, speakerOf } from './choices';

/** Every part of Settings, in the order of the list. A new one goes here, and in `Section.tsx` */
export const sectionIds = [
  'login',
  'app-language',
  'recap',
  'letters',
  'theme',
  'feedback',
  'data',
] as const;
export type SectionId = (typeof sectionIds)[number];

export const isSectionId = (value: unknown): value is SectionId =>
  sectionIds.some((id) => id === value);

type About = {
  title: string;
  icon: IconName;
  /** What is chosen now, if there is a choice */
  value?: string;
  /** Left out of the list, because the backend does not have it yet */
  hidden?: boolean;
};

export function useSections(): Record<SectionId, About> {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const { data } = useSettings();
  const login = useLogin().data;
  const choice = languageChoice();
  return {
    login: {
      title: login?.email ? t('login.mine') : t('login.open'),
      icon: 'you',
      value: login?.email ?? t('login.here'),
      hidden: !login,
    },
    'app-language': {
      title: t('settings.appLanguage'),
      icon: 'globe',
      value: choice ? languages[choice].own : t('settings.sameAsDevice'),
    },
    recap: {
      title: t('recap.label'),
      icon: 'sound',
      value:
        data && `${t(`settings.${speakerOf(data)}`)} · ${languageName(data.language, t)}`,
    },
    letters: {
      title: t('settings.script'),
      icon: 'letters',
      value: data && scriptName(data.script, t),
    },
    theme: { title: t('settings.theme'), icon: 'palette', value: theme.name },
    feedback: { title: t('feedback.tell'), icon: 'message' },
    data: { title: t('settings.data'), icon: 'lock' },
  };
}
