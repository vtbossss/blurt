import { readdirSync, readFileSync } from 'fs';
import { join } from 'path';

import { splitForReading } from '@/features/recap/splitForReading';
import { chooseLanguage, languageIds, languages, t, texts } from '@/lib/i18n';
import { splitByScript, type Script } from '@/lib/theme/scripts';
import { dayOf } from '@/lib/time';

jest.mock('@/lib/storage', () => ({
  storage: { get: async () => null, set: async () => {}, remove: async () => {} },
}));

type Tree = { [key: string]: string | Tree };

function flat(tree: Tree, path = ''): [key: string, text: string][] {
  return Object.entries(tree).flatMap(([key, value]) =>
    typeof value === 'string'
      ? [[path + key, value] as [string, string]]
      : flat(value, `${path}${key}.`),
  );
}

const english = flat(texts.en);
const slots = (text: string) => (text.match(/\{\{\w+\}\}/g) ?? []).sort();
const others = languageIds.filter((id) => id !== 'en');

test('there are 10 Indian languages and English', () => {
  expect(others).toHaveLength(10);
  expect(new Set(languageIds.map((id) => languages[id].spoken)).size).toBe(11);
});

describe.each(others)('%s', (id) => {
  const own = flat(texts[id]);
  const script = splitByScript(languages[id].own)[0]!.script;

  test('has every text, in the same order, and nothing more', () => {
    expect(own.map(([key]) => key)).toEqual(english.map(([key]) => key));
  });

  test('keeps every number and name that goes into a text', () => {
    for (const [index, [key, text]] of own.entries()) {
      expect([key, slots(text)]).toEqual([key, slots(english[index]![1])]);
    }
  });

  test('is written in its own letters', () => {
    // Names, and the key on the keyboard
    const allowed = /\{\{\w+\}\}|Blurt|Sarvam AI|Space/g;
    for (const [key, text] of own) {
      const letters = new Set<Script>(
        splitByScript(text.replace(allowed, ' ').trim())
          .filter((run) => /\p{L}/u.test(run.text))
          .map((run) => run.script),
      );
      expect([key, [...letters]]).toEqual([key, [script]]);
    }
  });

  test('the recap of the sample has the same number of sentences to read', () => {
    const kept = (all: [string, string][]) =>
      all.filter(([key]) => key.includes('Kept')).map(([, text]) => text);
    expect(splitForReading(kept(own).join(' '))).toHaveLength(kept(english).length);
  });
});

test('no text is left over in the files', () => {
  const source = (folder: string): string =>
    readdirSync(folder, { withFileTypes: true })
      .filter(({ name }) => name !== '__tests__' && name !== 'locales')
      .map((item) => {
        const path = join(folder, item.name);
        return item.isDirectory() ? source(path) : readFileSync(path, 'utf8');
      })
      .join('\n');
  const code = source(join(__dirname, '..'));
  // Some keys are put together from a group and a name, such as `menu.${name}`
  const joined = [...code.matchAll(/`(\w+)\.\$\{/g)].map((match) => match[1]);
  const unused = english
    .map(([key]) => key.replace(/_(one|other)$/, ''))
    .filter((key) => !code.includes(`'${key}'`) && !joined.includes(key.split('.')[0]));
  expect(unused).toEqual([]);
});

test('a change of language reaches texts, counts and dates', async () => {
  const now = new Date(2026, 11, 27, 12);
  const earlier = new Date(2026, 11, 24).toISOString();
  await chooseLanguage('hi');
  expect(t('entry.count', { count: 1 })).toBe('1 बात');
  expect(t('entry.count', { count: 2 })).toBe('2 बातें');
  expect(dayOf(earlier, now)).toBe('24 दिसंबर');
  await chooseLanguage('ta');
  expect(dayOf(earlier, now)).toBe('24 டிசம்பர்');
  await chooseLanguage('en');
  expect(dayOf(earlier, now)).toBe('24 December');
});
