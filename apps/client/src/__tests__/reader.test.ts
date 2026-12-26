const mockSaved = new Map<string, string>();
const mockSet = jest.fn(async (key: string, value: string) => {
  mockSaved.set(key, value);
});

jest.mock('@/lib/storage', () => ({
  storage: {
    get: async (key: string) => mockSaved.get(key) ?? null,
    set: (key: string, value: string) => mockSet(key, value),
  },
}));

/** A new copy of the module, like closing the app and opening it again */
function openApp(): typeof import('@/lib/reader') {
  jest.resetModules();
  return jest.requireActual('@/lib/reader');
}

beforeEach(() => {
  mockSaved.clear();
  mockSet.mockClear();
});

test('makes one reader, even when asked twice at once', async () => {
  const { getReaderToken } = openApp();
  const [first, second] = await Promise.all([getReaderToken(), getReaderToken()]);
  expect(first).toBe(second);
  expect(mockSet).toHaveBeenCalledTimes(1);
});

test('keeps the same reader after the app closes', async () => {
  const before = await openApp().getReaderToken();
  expect(await openApp().getReaderToken()).toBe(before);
});

test('tries again after a failure', async () => {
  const { getReaderToken } = openApp();
  mockSet.mockRejectedValueOnce(new Error('storage is full'));
  await expect(getReaderToken()).rejects.toThrow('storage is full');
  await expect(getReaderToken()).resolves.toBeTruthy();
});
