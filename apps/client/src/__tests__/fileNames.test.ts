import { readdirSync } from 'fs';
import { join } from 'path';

/** Without the ending, because an import leaves it out: `./Week` can find `week.ts` on a Mac */
const importName = (name: string) => name.replace(/(\.(web|ios|android))?\.tsx?$/, '');

function clashes(folder: string): string[] {
  const items = readdirSync(folder, { withFileTypes: true });
  const names = [...new Set(items.map(({ name }) => importName(name)))];
  const same = names.filter((name) =>
    names.some((other) => other !== name && other.toLowerCase() === name.toLowerCase()),
  );
  return [
    ...same.map((name) => join(folder, name)),
    ...items
      .filter((item) => item.isDirectory())
      .flatMap((item) => clashes(join(folder, item.name))),
  ];
}

test('no two files have names that a Mac cannot tell apart', () => {
  expect(clashes(join(__dirname, '..'))).toEqual([]);
});
