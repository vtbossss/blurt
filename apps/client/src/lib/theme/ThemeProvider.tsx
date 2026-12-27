import {
  createContext,
  use,
  useCallback,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { storage } from '@/lib/storage';

import { isThemeId, themes, type Theme, type ThemeId } from './themes';

const STORAGE_KEY = 'blurt.theme';

type ThemeContextValue = {
  theme: Theme;
  themeId: ThemeId;
  setThemeId: (id: ThemeId) => void;
};

const ThemeContext = createContext<ThemeContextValue | null>(null);

export async function loadSavedTheme(): Promise<ThemeId> {
  try {
    const saved = await storage.get(STORAGE_KEY);
    return isThemeId(saved) ? saved : 'fever';
  } catch {
    return 'fever';
  }
}

export function ThemeProvider({
  initial = 'fever',
  children,
}: {
  initial?: ThemeId;
  children: ReactNode;
}) {
  const [themeId, setId] = useState<ThemeId>(initial);

  const setThemeId = useCallback((id: ThemeId) => {
    setId(id);
    // If it cannot be saved, the choice still holds until the app closes
    storage.set(STORAGE_KEY, id).catch(() => {});
  }, []);

  const value = useMemo(
    () => ({ theme: themes[themeId], themeId, setThemeId }),
    [themeId, setThemeId],
  );
  return <ThemeContext value={value}>{children}</ThemeContext>;
}

export function useTheme(): ThemeContextValue {
  const value = use(ThemeContext);
  if (!value) throw new Error('useTheme needs a ThemeProvider above it');
  return value;
}
