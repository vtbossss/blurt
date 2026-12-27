import { splitByScript } from '@/lib/theme/scripts';

const scripts = (text: string) => splitByScript(text).map((run) => run.script);

test('knows every script Blurt promises', () => {
  expect(scripts('Blurt')).toEqual(['latin']);
  expect(scripts('हिन्दी')).toEqual(['devanagari']);
  expect(scripts('বাংলা')).toEqual(['bengali']);
  expect(scripts('ਪੰਜਾਬੀ')).toEqual(['gurmukhi']);
  expect(scripts('ગુજરાતી')).toEqual(['gujarati']);
  expect(scripts('ଓଡ଼ିଆ')).toEqual(['odia']);
  expect(scripts('தமிழ்')).toEqual(['tamil']);
  expect(scripts('తెలుగు')).toEqual(['telugu']);
  expect(scripts('ಕನ್ನಡ')).toEqual(['kannada']);
  expect(scripts('മലയാളം')).toEqual(['malayalam']);
});

test('splits mixed text and loses nothing', () => {
  const text = '“मुझे Barrymore पर शक है।” 100%';
  expect(scripts(text)).toEqual(['devanagari', 'latin', 'devanagari']);
  expect(
    splitByScript(text)
      .map((run) => run.text)
      .join(''),
  ).toBe(text);
});

test('keeps joiners inside a word, so letters still connect', () => {
  expect(splitByScript('क्\u200dष')).toHaveLength(1);
});

test('text with no letters is one piece', () => {
  expect(splitByScript('0:24')).toEqual([{ script: 'latin', text: '0:24' }]);
  expect(splitByScript('')).toEqual([]);
});
