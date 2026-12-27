const mockFetch = jest.fn();
// The client keeps the fetch it finds when it loads, so replace fetch first
globalThis.fetch = mockFetch;
const { checkBackend } =
  jest.requireActual<typeof import('@/lib/api/health')>('@/lib/api/health');

const answer = (status: number, body: unknown) =>
  mockFetch.mockResolvedValueOnce(
    new Response(JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    }),
  );

test('the backend is running', async () => {
  answer(200, { status: 'ok', database: 'ok' });
  expect(await checkBackend()).toBe('ok');
});

test('the backend runs without its database', async () => {
  answer(503, { status: 'error', database: 'unreachable' });
  expect(await checkBackend()).toBe('unwell');
});

test('nothing answers', async () => {
  mockFetch.mockRejectedValueOnce(new TypeError('Network failed'));
  expect(await checkBackend()).toBe('unreachable');
});
