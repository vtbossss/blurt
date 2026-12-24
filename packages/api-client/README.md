# API client (`packages/api-client`)

TypeScript types and calls for our backend, generated from the FastAPI OpenAPI
file. The app uses this instead of writing its own requests.

- Do not edit generated files by hand. Change the backend, then regenerate.
- Commit the generated files, so the app works without running the backend first.

The generate command will be added with the first endpoint.
