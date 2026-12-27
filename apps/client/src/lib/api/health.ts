import { api } from './client';

/** `unwell` means the backend answered, but it cannot reach its database */
export type BackendStatus = 'ok' | 'unwell' | 'unreachable';

const TIMEOUT_MS = 6000;

export async function checkBackend(): Promise<BackendStatus> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const { data } = await api.GET('/health', { signal: controller.signal });
    return data?.status === 'ok' ? 'ok' : 'unwell';
  } catch {
    return 'unreachable';
  } finally {
    clearTimeout(timer);
  }
}
