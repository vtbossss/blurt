/**
 * Every colour in the app comes from here. To change the look, edit a theme or add one.
 * `silk` is the gradient, light to dark. As silk it means voice. As soft light
 * (`Radiance`) it is for the reader's own page.
 */
export type Theme = {
  name: string;
  dark: boolean;
  silk: readonly [string, string, string, string, string];
  /** The large voice surface is polished, with still reflections, and not folds of silk */
  glossy?: boolean;
  background: string;
  card: string;
  ink: string;
  muted: string;
  line: string;
  accent: string;
  onAccent: string;
  tint: string;
};

export const themes = {
  fever: {
    name: 'Fever Silk',
    dark: false,
    silk: ['#F9B4C2', '#E2618B', '#BB6461', '#AC2161', '#6A2E27'],
    background: '#FFF5F6',
    card: '#FFFFFF',
    ink: '#3B1512',
    muted: '#85504C',
    line: '#F3D3D8',
    accent: '#AC2161',
    onAccent: '#FFFFFF',
    tint: '#FDE3E8',
  },
  night: {
    name: 'Fever Night',
    dark: true,
    silk: ['#F9B4C2', '#E2618B', '#BB6461', '#AC2161', '#4A1C1C'],
    background: '#1B0D10',
    card: '#2A161A',
    ink: '#FFEDEF',
    muted: '#CFA3A9',
    line: '#48292F',
    accent: '#EC7A9F',
    onAccent: '#2A0815',
    tint: '#40202A',
  },
  monsoon: {
    name: 'Monsoon',
    dark: false,
    silk: ['#BFE3DD', '#4FA79F', '#5C7F8C', '#12615F', '#123238'],
    background: '#F2F9F8',
    card: '#FFFFFF',
    ink: '#0F2B30',
    muted: '#48666B',
    line: '#CDE3E0',
    accent: '#12615F',
    onAccent: '#FFFFFF',
    tint: '#DDF0ED',
  },
  marigold: {
    name: 'Marigold',
    dark: false,
    silk: ['#FFD98A', '#F2A03D', '#C9733F', '#A8420F', '#5A2410'],
    background: '#FFF9EF',
    card: '#FFFFFF',
    ink: '#3A1A0C',
    muted: '#7D5540',
    line: '#F3E0C2',
    accent: '#A8420F',
    onAccent: '#FFFFFF',
    tint: '#FFEBCB',
  },
  dream: {
    name: 'Blue Dream',
    dark: false,
    silk: ['#B8DDFB', '#678FF2', '#8C5B8F', '#1A57DF', '#0F1F4B'],
    background: '#F3F8FF',
    card: '#FFFFFF',
    ink: '#0F1F4B',
    muted: '#4E5F8C',
    line: '#D5E4F8',
    accent: '#1A57DF',
    onAccent: '#FFFFFF',
    tint: '#DDEBFC',
  },
  neutral: {
    name: 'Black and White',
    dark: false,
    silk: ['#ECECEF', '#A6A6AD', '#4B4B52', '#1C1C1F', '#060607'],
    glossy: true,
    background: '#FFFFFF',
    card: '#FFFFFF',
    ink: '#111113',
    muted: '#5E5E64',
    line: '#E3E3E6',
    accent: '#151517',
    onAccent: '#FFFFFF',
    tint: '#F2F2F3',
  },
} as const satisfies Record<string, Theme>;

export type ThemeId = keyof typeof themes;

export const themeIds = Object.keys(themes) as ThemeId[];

export function isThemeId(value: string | null): value is ThemeId {
  return value !== null && Object.hasOwn(themes, value);
}
