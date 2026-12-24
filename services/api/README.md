# Backend (`services/api`)

The FastAPI backend. It makes every Sarvam call and stores the journal.

```text
api/
├── app/
│   ├── api/routes/     Endpoints. No logic
│   ├── services/       Product rules: journal entries, recaps
│   ├── clients/        Sarvam calls, and nowhere else
│   ├── repositories/   Save and load data
│   ├── schemas/        Request and response shapes
│   ├── prompts/        Text sent to the model, kept apart from the code
│   └── core/           Settings, errors and logging
└── tests/              Mirrors the app folder
```

## Rules

- A layer never imports from one above it: routes, then services, then clients
  and repositories.
- Read settings from environment variables, in `core` only.
- Tests use fake Sarvam responses, so they are free and work offline.
- Do not log recordings, transcripts or keys.
- Find the database only through `DATABASE_URL`, and use it only in `repositories`.
- Do not store recordings in the database.

## Setup

To be added with the first code.
