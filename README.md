# Blurt

**Read in one language. Journal in your own.**

A voice reading journal for any book reader: physical, digital or audio. After
reading, you say what stuck, in the language you think in. Next time you open
the app, it plays a 30-second recap made from your own words.

Built for the Sarvam AI Year-End Hackathon.

> **Status:** project structure only. There is no app code yet.

## How it works

1. **Hear your recap** from last time.
2. **Start reading.** The phone goes face down and the screen stays quiet.
3. **Finish.** Pick the phone up when you are done reading.
4. **Say what stuck**, in your own language.
5. **It is saved to your journal** as short notes, ready for the next recap.

## Tech stack

| Part | Choice |
|---|---|
| App for Android, iOS and web | TypeScript, Expo (React Native) |
| Backend | Python, FastAPI |
| Database | Postgres in Docker |
| Speech to text | Sarvam Saaras |
| Notes and recap writing | Sarvam 105B |
| Recap voice | Sarvam text to speech |

## Repo structure

One repo, three modules. Each has its own README.

```text
blurt/
├── apps/
│   └── client/          Expo app: screens, recording, playback
├── services/
│   └── api/             FastAPI backend: all Sarvam calls and storage
├── packages/
│   └── api-client/      TypeScript types and calls generated from the API
├── docs/                Guides, plans, architecture, API contract and decisions
├── scripts/             Used by the `make` commands
├── compose.yaml         Runs the backend and database in Docker
├── Makefile             Every command you need
└── .github/             Checks and pull request template
```

The app never calls Sarvam directly. It talks only to our backend, which keeps
the API key off people's devices. See [the architecture](docs/architecture.md).

Building with Sarvam? Start with the [Sarvam docs guide](docs/sarvam/README.md).

## Setup

```bash
make doctor   # checks your laptop has what it needs
make setup    # installs everything
make dev      # starts it
```

New here? Follow [Getting started](docs/getting-started.md), or let
[your AI do it](docs/ask-your-ai.md). `make help` lists every command.

The Sarvam API key belongs only in `services/api/.env`. `make config` puts it there.

## Working together

Read [CONTRIBUTING.md](CONTRIBUTING.md) before your first change. In short: one
person leads the app, one leads the backend, and the
[API contract](docs/api-contract.md) is agreed before either side builds on it. What we build,
and in what order, is in [the two plans](docs/plans/README.md).
