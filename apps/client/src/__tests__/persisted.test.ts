import AsyncStorage from '@react-native-async-storage/async-storage';

import { emptyPersisted, loadPersisted, persisted } from '@/lib/persisted';

const key = 'blurt.mine.late';

test('a value made after the app has opened still finds what was saved', async () => {
  await AsyncStorage.setItem(key, '{"chapter":"7"}');
  await loadPersisted();
  const late = persisted('late', { chapter: '' });
  expect(late.get()).toEqual({ chapter: '7' });
  await emptyPersisted();
  expect(late.get()).toEqual({ chapter: '' });
});

test('deleting also removes what no screen has used yet, and leaves the rest', async () => {
  await AsyncStorage.setItem('blurt.mine.never-used', '"private"');
  await AsyncStorage.setItem('blurt.theme', 'dream');
  await loadPersisted();
  await emptyPersisted();
  expect(await AsyncStorage.getItem('blurt.mine.never-used')).toBeNull();
  expect(await AsyncStorage.getItem('blurt.theme')).toBe('dream');
});
