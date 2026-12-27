import { router } from 'expo-router';

import { IconButton } from '@/components/IconButton';
import { Screen } from '@/components/Screen';
import { Text } from '@/components/Text';
import { Feelings, Pins, ProfileCard } from '@/features/profile';
import { BookShelf } from '@/features/reading-session';
import { isSampleEntry, SAMPLE_ID } from '@/lib/api/sample';
import { useTranslation } from '@/lib/i18n';
import { useBooks, useEveryEntry } from '@/lib/queries';

/** The reader, and what stayed with them. Choices about the app are in Settings */
export default function You() {
  const { t } = useTranslation();
  const shelf = useBooks().data ?? [];
  // The sample says nothing about this reader, only what they said about it does
  const books = shelf.filter(({ id }) => id !== SAMPLE_ID);
  const entries = useEveryEntry(shelf).filter(({ id }) => !isSampleEntry(id));
  return (
    <Screen
      title={t('menu.you')}
      action={
        <IconButton
          icon="settings"
          label={t('settings.title')}
          onPress={() => router.push('/settings')}
        />
      }
    >
      <ProfileCard books={books} entries={entries} />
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
    </Screen>
  );
}
