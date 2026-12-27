# Architecture

## The big picture

```mermaid
flowchart LR
    client["apps/client<br/>Expo app"] --> pkg["packages/api-client<br/>typed API calls"]
    pkg -- HTTP --> api["services/api<br/>FastAPI"]
    api --> sarvam["Sarvam AI"]
    api --> books["Open Library<br/>book search"]
    api --> store[("Postgres")]
```

## Rules

1. **The app never calls Sarvam.** Only the backend holds the API key.
2. **Modules meet only at the API.** The app does not import backend code, or the
   other way round.
3. **The backend defines the API types.** The TypeScript types are generated from
   it, so the two sides cannot drift apart.
4. **Sarvam code lives in one place**, `services/api/app/clients`. Swapping a
   model should not touch anything else.

## Backend layers

A request goes down through the layers. A layer never imports from one above it.

| Layer | Folder | Job |
|---|---|---|
| Routes | `app/api/routes` | Receive the request, return the response. No logic |
| Services | `app/services` | The product rules, such as how a recap is made |
| Clients | `app/clients` | Talk to Sarvam and Open Library |
| Repositories | `app/repositories` | Save and load data |

`app/schemas` (request and response shapes), `app/prompts` (text sent to the
model) and `app/core` (settings, errors, logging) support these layers.

## App layout

Code is grouped by feature, so two people can work without editing the same files.

- `src/app`: screens and navigation only
- `src/features`: one folder per feature, holding its own components and logic
- `src/components`: pieces used by two or more features
- `src/lib`: general helpers, such as the API setup

A feature does not import from another feature. Shared code moves to
`src/components` or `src/lib`.

## The main flow

```mermaid
sequenceDiagram
    participant App
    participant API as Backend
    participant S as Sarvam AI
    App->>API: Voice recording
    API->>S: Speech to text, in pieces under 30 seconds
    API->>S: Write short notes
    API-->>App: Journal entry
    Note over App,API: Next reading session
    App->>API: Ask for the recap
    API->>S: Write the recap in native script, then speak it
    API-->>App: Recap text and audio
```

## Storage and hosting

Postgres runs in Docker, on our laptops and on one VM next to the backend. The
reasons and the VM checklist are in
[decision 2](decisions/0002-postgres-in-docker.md). The backend is live at
`https://blurt.vtbossss.com/api`, and the
[server guide](../services/api/deploy/README.md) says how it runs.

The web app is only files. They are in a small container of their own on the same VM, at
`https://blurt.vtbossss.com`, so the app and the backend deploy separately.

## Decided on Dec 27

- Nobody needs an account for the demo. Everyone is a guest, with every feature.
