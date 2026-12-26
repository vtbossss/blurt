# API client (`packages/api-client`)

TypeScript types and calls for our backend, generated from the FastAPI OpenAPI
file. The app uses this instead of writing its own requests.

- Do not edit generated files by hand. Change the backend, then regenerate.
- Commit the generated files, so the app works without running the backend first.

After changing the API, run this from the top folder and commit what changes:

```bash
make api-client
```

GitHub fails the pull request if you forget. To use it in the app:

```ts
import { createBlurtClient } from "@blurt/api-client";

const api = createBlurtClient("http://localhost:8000");
const { data, error } = await api.GET("/health");
```
