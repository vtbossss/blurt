import { addBook, addSampleBook, listBooks, translateSampleBook } from '@/lib/api/books';
import { listEntries } from '@/lib/api/entries';
import { createRecap } from '@/lib/api/recaps';
import { chooseLanguage, languageIds, languages, texts } from '@/lib/i18n';

jest.mock('@/lib/storage', () => ({
  storage: { get: async () => null, set: async () => {}, remove: async () => {} },
}));

test('the sample has a recap at once, and leaves when there is a real book', async () => {
  const sample = await addSampleBook();
  await addSampleBook();
  expect(await listBooks()).toEqual([sample]);
  expect(await listEntries(sample.id)).toHaveLength(2);
  expect((await createRecap(sample.id)).text_shown).toContain('tore up the letter');

  for (const id of languageIds) {
    await chooseLanguage(id);
    await translateSampleBook();
    const words = texts[id].sample;
    expect((await listBooks())[0]?.title).toBe(words.title);
    const [entry] = await listEntries(sample.id);
    expect(entry).toMatchObject({
      transcript: words.confessionSaid,
      language: languages[id].spoken,
    });
    expect((await createRecap(sample.id)).text_shown).toContain(words.confessionKept2);
  }

  const own = await addBook({
    title: 'Godan',
    author: '',
    cover_url: null,
    catalogue_id: null,
  });
  expect(await listBooks()).toEqual([own]);
});
