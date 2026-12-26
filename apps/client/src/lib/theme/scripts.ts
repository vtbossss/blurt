export type Script =
  | 'latin'
  | 'devanagari'
  | 'bengali'
  | 'gurmukhi'
  | 'gujarati'
  | 'odia'
  | 'tamil'
  | 'telugu'
  | 'kannada'
  | 'malayalam';

/** Unicode gives each Indian script its own block of 128 characters, in this order */
const INDIAN_SCRIPTS: Script[] = [
  'devanagari',
  'bengali',
  'gurmukhi',
  'gujarati',
  'odia',
  'tamil',
  'telugu',
  'kannada',
  'malayalam',
];
const FIRST_BLOCK = 0x0900;
const BLOCK_SIZE = 0x80;

/** Spaces, digits, punctuation, the danda and joiners belong to any script */
const NEUTRAL = /[^\p{L}\p{M}]/u;

function scriptOf(character: string): Script | null {
  if (NEUTRAL.test(character)) return null;
  const block = Math.floor((character.codePointAt(0)! - FIRST_BLOCK) / BLOCK_SIZE);
  return INDIAN_SCRIPTS[block] ?? 'latin';
}

export type Run = { script: Script; text: string };

/** Split mixed text, such as Hinglish, into pieces that each need one font */
export function splitByScript(text: string): Run[] {
  const runs: Run[] = [];
  let waiting = '';
  for (const character of text) {
    const script = scriptOf(character);
    const last = runs.at(-1);
    if (script === null) {
      if (last) last.text += character;
      else waiting += character;
    } else if (last?.script === script) {
      last.text += character;
    } else {
      runs.push({ script, text: waiting + character });
      waiting = '';
    }
  }
  if (waiting) runs.push({ script: 'latin', text: waiting });
  return runs;
}
