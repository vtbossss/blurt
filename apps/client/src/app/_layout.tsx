import { Stack } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';

import { getReaderToken } from '@/lib/reader';
import {
  loadMainFont,
  loadSavedTheme,
  ThemeProvider,
  useTheme,
  type ThemeId,
} from '@/lib/theme';

SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const [savedTheme, setSavedTheme] = useState<ThemeId | null>(null);

  useEffect(() => {
    // Without the font the app still works, in the phone's own font
    const font = loadMainFont().catch(() => {});
    Promise.all([loadSavedTheme(), font]).then(([themeId]) => {
      setSavedTheme(themeId);
      SplashScreen.hideAsync();
    });
    // Nothing waits for this yet. If it fails, the next call tries again
    getReaderToken().catch(() => {});
  }, []);

  if (!savedTheme) return null;
  return (
    <ThemeProvider initial={savedTheme}>
      <Screens />
    </ThemeProvider>
  );
}

function Screens() {
  const { theme } = useTheme();
  return (
    <>
      <StatusBar style={theme.dark ? 'light' : 'dark'} />
      <Stack
        screenOptions={{
          headerShown: false,
          title: 'Blurt',
          contentStyle: { backgroundColor: theme.background },
        }}
      />
    </>
  );
}
