import { SAMPLE_ID } from '@/lib/api/sample';
import { sampleRecap } from '@/lib/api/sampleRecaps';
import { chooseLanguage, languageIds, languages, texts } from '@/lib/i18n';
import {
  addSample,
  entriesOf,
  known,
  sample,
  shelfOf,
  translateSample,
} from '@/lib/journal';
import { splitByScript } from '@/lib/theme/scripts';

jest.mock('@/lib/storage', () => ({
  storage: { get: async () => null, set: async () => {}, remove: async () => {} },
}));

test('the sample has a recap at once, in every language', async () => {
  await addSample();
  await addSample();
  const entries = () => entriesOf(known.get(), sample.get(), SAMPLE_ID)!;
  expect(entries()).toHaveLength(2);
  expect(sampleRecap().text_shown).toContain('tore up the letter');
  const heard = new Set<string>();

  for (const id of languageIds) {
    await chooseLanguage(id);
    await translateSample();
    const words = texts[id].sample;
    expect(shelfOf(known.get(), sample.get())?.[0]?.title).toBe(words.title);
    expect(entries()[0]).toMatchObject({
      transcript: words.confessionSaid,
      language: languages[id].spoken,
    });
    // Sarvam also writes everyday English words, so only look for some of its own letters
    const recap = sampleRecap();
    expect(recap.id).toBe(`sample-${languages[id].spoken}`);
    expect(recap.seconds).toBeGreaterThan(15);
    expect(recap.sound).toBeDefined();
    const own = splitByScript(languages[id].own)[0]!.script;
    expect(splitByScript(recap.text_shown).map(({ script }) => script)).toContain(own);
    heard.add(recap.text_shown);
  }
  expect(heard.size).toBe(languageIds.length);
});
