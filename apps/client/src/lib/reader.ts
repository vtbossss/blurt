import { createReader, isUsableToken } from '@/lib/api/readers';
import { storage } from '@/lib/storage';

const TOKEN_KEY = 'blurt.reader-token';

let pending: Promise<string> | null = null;

/**
 * The private token of this phone or browser. Made on first open, then kept, so there is
 * no sign in. Many callers at once share one request, so only one reader is made.
 */
export function getReaderToken(): Promise<string> {
  pending ??= loadOrCreate().catch((error: unknown) => {
    pending = null;
    throw error;
  });
  return pending;
}

async function loadOrCreate(): Promise<string> {
  const saved = await storage.get(TOKEN_KEY);
  if (isUsableToken(saved)) return saved;
  const { token } = await createReader();
  await storage.set(TOKEN_KEY, token);
  return token;
}
