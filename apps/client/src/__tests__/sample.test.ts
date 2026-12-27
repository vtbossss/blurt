import { createRecap } from '@/lib/api/recaps';
import { SAMPLE_ID } from '@/lib/api/sample';
import { chooseLanguage, languageIds, languages, texts } from '@/lib/i18n';
import {
  addSample,
  entriesOf,
  known,
  sample,
  shelfOf,
  translateSample,
} from '@/lib/journal';

jest.mock('@/lib/storage', () => ({
  storage: { get: async () => null, set: async () => {}, remove: async () => {} },
}));

test('the sample has a recap at once, in every language', async () => {
  await addSample();
  await addSample();
  const entries = () => entriesOf(known.get(), sample.get(), SAMPLE_ID)!;
  expect(entries()).toHaveLength(2);
  expect((await createRecap(entries())).text_shown).toContain('tore up the letter');

  for (const id of languageIds) {
    await chooseLanguage(id);
    await translateSample();
    const words = texts[id].sample;
    expect(shelfOf(known.get(), sample.get())?.[0]?.title).toBe(words.title);
    expect(entries()[0]).toMatchObject({
      transcript: words.confessionSaid,
      language: languages[id].spoken,
    });
    expect((await createRecap(entries())).text_shown).toContain(words.confessionKept2);
  }
});

test('the recap uses their own words when there are no takeaways', async () => {
  await chooseLanguage('en');
  await translateSample();
  const [entry] = entriesOf(known.get(), sample.get(), SAMPLE_ID)!;
  const recap = await createRecap([{ ...entry!, takeaways: [] }]);
  expect(recap.text_shown).toContain(
    'He stole a little gold, and could not live with it.',
  );
});
