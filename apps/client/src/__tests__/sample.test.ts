import sherlockRecaps from '@sample-recaps/sherlock/recaps.json';

import { isSherlock, SAMPLE_ID, sampleOf } from '@/lib/api/sample';
import {
  chooseLanguage,
  currentLanguage,
  languageIds,
  languages,
  texts,
} from '@/lib/i18n';
import {
  addSample,
  entriesOf,
  known,
  readyRecap,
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
  expect(readyRecap().text_shown).toContain('tore up the letter');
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
    const recap = readyRecap();
    expect(recap.id).toBe(`gandhi-${languages[id].spoken}`);
    expect(recap.seconds).toBeGreaterThan(15);
    expect(recap.sound).toBeDefined();
    const own = splitByScript(languages[id].own)[0]!.script;
    expect(splitByScript(recap.text_shown).map(({ script }) => script)).toContain(own);
    heard.add(recap.text_shown);
  }
  expect(heard.size).toBe(languageIds.length);
});

test('another language for the sample alone changes its words and its recap together', async () => {
  await chooseLanguage('en');
  await addSample();
  await translateSample('ta');
  const entries = () => entriesOf(known.get(), sample.get(), SAMPLE_ID)!;
  expect(entries()[0]).toMatchObject({
    transcript: texts.ta.sample.confessionSaid,
    language: 'ta-IN',
  });
  expect(readyRecap().id).toBe('gandhi-ta-IN');
  expect(currentLanguage()).toBe('en');
  // A new language for the whole app takes the sample along
  await chooseLanguage('hi');
  await translateSample();
  expect(readyRecap().id).toBe('gandhi-hi-IN');
});

test.each(languageIds)('Sherlock Holmes is ready for its sound in %s', (id) => {
  const { title, entries } = sampleOf('sherlock', Date.now(), id);
  expect(isSherlock(title)).toBe(true);
  expect(entries).toHaveLength(2);
  const script = splitByScript(languages[id].own)[0]!.script;
  const { text } = sherlockRecaps[languages[id].spoken];
  expect(splitByScript(text).map((run) => run.script)).toContain(script);
});
