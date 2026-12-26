import createClient from "openapi-fetch";

import type { paths } from "./schema";

export type { components, paths } from "./schema";

/** Calls to the Blurt backend. Every path, input and answer is type checked. */
export function createBlurtClient(baseUrl: string) {
  return createClient<paths>({ baseUrl });
}
