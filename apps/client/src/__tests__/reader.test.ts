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

const TOKEN = 'blurt.reader-token';
const mockFetch = jest.fn();
let made = 0;

const newReader = async () =>
  new Response(JSON.stringify({ reader_id: 'r', token: `token-${++made}` }), {
    status: 201,
    headers: { 'Content-Type': 'application/json' },
  });

/** A new copy of the module, like closing the app and opening it again */
function openApp() {
  jest.resetModules();
  // The client keeps the fetch it finds when it loads, so replace fetch first
  globalThis.fetch = mockFetch;
  return {
    ...jest.requireActual<typeof import('@/lib/api/reader')>('@/lib/api/reader'),
    ...jest.requireActual<typeof import('@/lib/api/client')>('@/lib/api/client'),
  };
}

beforeEach(() => {
  made = 0;
  mockSaved.clear();
  mockSet.mockClear();
  mockFetch.mockReset().mockImplementation(newReader);
});

test('makes one reader, even when asked twice at once', async () => {
  const { getReaderToken } = openApp();
  const [first, second] = await Promise.all([getReaderToken(), getReaderToken()]);
  expect(first).toBe(second);
  expect(mockFetch).toHaveBeenCalledTimes(1);
});

test('keeps the same reader after the app closes', async () => {
  const before = await openApp().getReaderToken();
  expect(await openApp().getReaderToken()).toBe(before);
});

test('tries again after a failure', async () => {
  const { getReaderToken } = openApp();
  mockFetch.mockRejectedValueOnce(new TypeError('Network failed'));
  await expect(getReaderToken()).rejects.toMatchObject({ code: 'offline' });
  await expect(getReaderToken()).resolves.toBe('token-1');
});

test('replaces a token that an early version of the app made up', async () => {
  mockSaved.set(TOKEN, 'fake-abc');
  expect(await openApp().getReaderToken()).toBe('token-1');
});

test('starts again as a new reader when the backend does not know the token', async () => {
  mockSaved.set(TOKEN, 'forgotten');
  const { asReader, ApiError } = openApp();
  const used: string[] = [];
  const answer = await asReader(async ({ Authorization }) => {
    used.push(Authorization);
    if (used.length === 1) throw new ApiError('unauthorized', 'Unknown', false);
    return 'worked';
  });
  expect(answer).toBe('worked');
  expect(used).toEqual(['Bearer forgotten', 'Bearer token-1']);
});
