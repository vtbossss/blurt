import { router } from 'expo-router';
import { ScrollView, StyleSheet, useWindowDimensions, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Button } from '@/components/Button';
import { IconButton } from '@/components/IconButton';
import { PageRadiance } from '@/components/Radiance';
import { Text } from '@/components/Text';
import { Feelings, Pins, ProfileCard } from '@/features/profile';
import { BookShelf } from '@/features/reading-session';
import { isSampleEntry, SAMPLE_ID } from '@/lib/api/sample';
import { useTranslation } from '@/lib/i18n';
import { useBooks, useEveryEntry, useFreshYou } from '@/lib/queries';
import { space } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

/** Leaves the top of the pinned phrases in view, so people know that there is more */
const SHARE_OF_PHONE = 0.6;
const TALLEST = 600;
/** The card on a wide screen */
const WIDEST = 440;
const NARROWEST = 320;

/** The reader, and what stayed with them. Choices about the app are in Settings */
export default function You() {
  const { t } = useTranslation();
  const insets = useSafeAreaInsets();
  const wide = useIsWide();
  const { width, height } = useWindowDimensions();
  const side = Math.min(WIDEST, Math.max(NARROWEST, Math.round(width * 0.3)));
  useFreshYou();
  const shelf = useBooks().data ?? [];
  // The sample says nothing about this reader, only what they said about it does
  const books = shelf.filter(({ id }) => id !== SAMPLE_ID);
  const entries = useEveryEntry(shelf).filter(({ id }) => !isSampleEntry(id));

  const card = (
    <ProfileCard
      books={books}
      entries={entries}
      height={wide ? '100%' : Math.min(TALLEST, Math.round(height * SHARE_OF_PHONE))}
      cover={Math.round(Math.min(wide ? side : width * 0.8, WIDEST) * 0.35)}
    />
  );
  const rest = (
    <>
      <Button
        kind="light"
        icon="share"
        label={t('share.title')}
        onPress={() => router.push('/share')}
      />
      <Pins books={shelf} />
      <Feelings entries={entries} />
      {books.length > 0 && (
        <>
          <Text role="heading" size="heading" weight="medium">
            {t('profile.shelf')}
          </Text>
          <BookShelf books={books} onOpen={() => router.navigate('/journal')} />
        </>
      )}
    </>
  );

  return (
    <View style={styles.screen}>
      <PageRadiance />
      {wide ? (
        <View style={styles.wide}>
          <ScrollView
            style={[styles.side, { width: side }]}
            contentContainerStyle={styles.grow}
          >
            {card}
          </ScrollView>
          <ScrollView style={styles.main} contentContainerStyle={styles.mainContent}>
            {rest}
          </ScrollView>
        </View>
      ) : (
        <ScrollView
          contentContainerStyle={[styles.phone, { paddingTop: insets.top + space.md }]}
        >
          <View style={styles.header}>
            <Text role="heading" size="title" weight="medium">
              {t('menu.you')}
            </Text>
            <IconButton
              icon="settings"
              label={t('settings.title')}
              onPress={() => router.push('/settings')}
            />
          </View>
          {card}
          <View style={styles.phoneRest}>{rest}</View>
        </ScrollView>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  phone: { paddingHorizontal: space.md, paddingBottom: space.xxl * 2, gap: space.md },
  header: {
    paddingHorizontal: space.md,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  phoneRest: { paddingTop: space.md, paddingHorizontal: space.sm, gap: space.lg },
  wide: { flex: 1, flexDirection: 'row', gap: space.xl, paddingLeft: space.xl },
  side: { flexGrow: 0, flexShrink: 0 },
  grow: { flexGrow: 1, paddingVertical: space.xl },
  main: { flex: 1, minWidth: 0 },
  mainContent: { gap: space.lg, padding: space.xl },
});
