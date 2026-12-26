import { createBlurtClient } from '@blurt/api-client';

/** Where the backend is. `make config` writes this into apps/client/.env */
export const apiUrl = process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000';

export const api = createBlurtClient(apiUrl);
