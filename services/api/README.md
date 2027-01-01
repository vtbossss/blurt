# Backend (`services/api`)

The FastAPI backend. It makes every Sarvam call and stores the journal.

```text
api/
├── app/
│   ├── api/routes/     Endpoints. No logic
│   ├── services/       Product rules: journal entries, recaps
│   ├── clients/        Sarvam and Open Library calls, and nowhere else
│   ├── repositories/   Save and load data
│   ├── schemas/        Request and response shapes
│   ├── prompts/        Text sent to the model, kept apart from the code
│   └── core/           Settings, errors and logging
├── dashboard/          What our private dashboard shows
├── deploy/             How the live server runs. Start with its README
├── requests/           Requests to try the API with, on any backend
├── scripts/            Helpers for laptops. Not on the live server
└── tests/              Mirrors the app folder
```

## Rules

- A layer never imports from one above it: routes, then services, then clients
  and repositories.
- Read settings from environment variables, in `core` only.
- Tests and laptops use a fake Sarvam with ready-made answers, so they are free and work
  offline. Only `make api-real` and the live server call the real one.
- Do not log recordings, transcripts, takeaways, tokens or keys. `core/logs.py` leaves out
  error messages and searches, because they can hold these.
- Find the database only through `DATABASE_URL`, and use it only in `repositories`.
- Do not store recordings in the database. `services/recordings.py` keeps the text of a failed
  recording in memory for a day, so trying again does not pay twice.
- Each `/v1` request and each Sarvam call leaves a row of numbers in the database, for our
  private dashboard. Never add content to them. A new kind of Sarvam call goes through `_post`
  in `clients/sarvam.py`, which notes it by itself.
- The dashboard's database login can read only those rows and the feedback about Blurt, and ask `todays_pool()` for what everyone together used
  of today's limits. `app/dashboard_login.py` sets both up, and a test fails if it can open any other table.
- The live backend has its own database login too, which cannot change the tables.
  `app/api_login.py` sets it up in each deploy, and covers new tables by itself.
- `MAX_RECORDING_SECONDS` sets the longest recording we take. Change it together with the
  [API contract](../../docs/api-contract.md) and the app.
- A typed entry counts as the shortest recording in the daily limits, because its language and takeaways
  cost a little too. We never change what someone typed.
- `SARVAM_BACKUP_KEY` is another account's key. We use it only when the first one has no credits left or its key stops
  working. Never use it to send more at once, because Sarvam's limits are for each account.
- Daily limits protect our Sarvam credits. `DAILY_SPEECH_SECONDS_PER_READER` is 600,
  `DAILY_SPEECH_SECONDS` for everyone together is 7200, and `DAILY_GUESTS_PER_ADDRESS` is 100.
  A recording counts as at least `MIN_COUNTED_SPEECH_SECONDS`, which is 10, because every entry also
  pays for takeaways.
  One internet address gets `DAILY_SPEECH_SECONDS_PER_ADDRESS`, which is 1500, and
  `DAILY_RECAPS_PER_ADDRESS`, which is 20, so one person with many guests cannot use up the day for
  everyone. We never save the address itself, only a made-up name for it.
  Setting a speech limit to 0 turns speech off. Calls to the fake Sarvam are not counted. New
  guests are counted in memory, so run only one backend process.
- `app/api/speed.py` limits how fast one internet address can go, so nobody can make Blurt slow for
  everyone: `REQUESTS_PER_MINUTE_PER_ADDRESS` is 600, `RECORDINGS_PER_MINUTE_PER_ADDRESS` is 30 and
  `RECORDINGS_AT_ONCE_PER_ADDRESS` is 10. Over that, the answer is status 429 with `server_error`, which
  the app already offers to try again. Also counted in memory.
- The search looks in our own list of books first, and asks Open Library only for a book that we do not have.
  `BOOK_LIST_REFRESH_DAYS` says how often the popular ones are brought up to date. It is 30, and 0 on a laptop,
  where `make db-fill-books` does it. Never save or log what someone typed.
- `OPEN_LIBRARY_EMAIL` goes to Open Library with each search. It then allows three searches a second for all our readers
  together, and not one. `make server-setup` asks for it. Never put the address in this repo.
- We keep a copy of each cover that people look at, in `COVERS_FOLDER`, and `COVERS_URL` is where phones reach them. Both
  are empty on a laptop, so covers come from Open Library there. Never collect covers in advance, because
  [Open Library](https://openlibrary.org/dev/docs/api/covers) does not allow it. The database always holds Open Library's address.
- `LOGIN_OPEN` switches on login with an email and a code. It is on for a laptop, and off on the live server until
  we have a Resend account and have tried real emails. On a laptop, `MAIL_MODE` is `fake`: nothing is sent, and the code is always 123456. The live
  server sends with Resend, whose key is `RESEND_API_KEY`. `DAILY_CODES` is 90, because Resend's free plan stops at 100 a day, and
  `DAILY_CODES_PER_EMAIL`, `DAILY_CODES_PER_DEVICE`, `DAILY_CODES_PER_ADDRESS` and `SECONDS_BETWEEN_CODES` are 5, 5, 10 and 60. Codes and these
  counts are only in memory. Never log an email or a code.
- `BLURTS_OPEN` switches on the window with everyone's blurts. It is on for a laptop, and on the live server since
  Dec 29. To close it there, put `BLURTS_OPEN=false` in the settings file on the server and deploy again. The newest 200 are
  also in memory, with the limits for each day, so run only one backend process. `make server-reports` shows what
  people reported, and asks if you want to remove or keep each one. On a laptop, it is `make look-at-reports`.
- A browser may call the backend only from the addresses in `WEB_ORIGINS`, with commas
  between. On a laptop that is `http://localhost:8081`. On the server, set it in the
  settings file, as in [`deploy/README.md`](deploy/README.md).

## Setup

Run these from the top folder. You need Docker, but not Python or Postgres.

| Command | What it does |
|---|---|
| `make setup` | Build everything, once |
| `make api-dev` | Start the backend and database |
| `make api-real` | The same, with the real Sarvam. Uses credits |
| `make api-fake answer=busy` | The fake Sarvam fails on purpose. Run it without `answer` to see the choices |
| `make api-samples` | Try our prompts on made-up samples. `only=typed` tries only typed texts. Uses credits, so it asks first |
| `make reset-limits` | Start today's limits again on your laptop. Add `reader=ID` for one reader |
| `make api-recap-samples` | Write recaps of made-up journals. Uses credits, so it asks first |
| `make api-try` | Send real requests and check the answers, [locally or live](requests/README.md) |
| `make dashboard` | Open our private dashboard: credits, errors, speed and use. The first time downloads about 1 GB. `on=live` shows the [real numbers](deploy/README.md#the-live-dashboard) |
| `make api-check` | Style, types and tests |
| `make api-fix` | Fix style |
| `make api-add name=httpx` | Add a Python library |
| `make db-migration name=add_books` | Create a database change |
| `make deploy` | Put the current `main` on the [live server](deploy/README.md): the backend and the web app |
| `make deploy-api`, `make deploy-app` | Only one of them. The other keeps running |
| `make api-client` | Update the app's TypeScript client after an API change |

`make help` lists the rest. New here? Start with
[Getting started](../../docs/getting-started.md).
