# 2. Postgres in Docker, on laptops and one VM

- **Date:** 2026-12-25
- **Status:** Accepted for the MVP

## Why

We need to store books, journal entries and recaps. Both of us should run the same
setup, and the live version should stay awake for the judges.

## Decision

- **Postgres in Docker** on both laptops, with the same version on the VM.
- **One VM running Docker Compose** for the live version, with three containers:

| Container | Job |
|---|---|
| `caddy` | Handles HTTPS and passes requests to the backend |
| `api` | The FastAPI backend |
| `postgres` | The database, saved to a volume |

- The backend finds the database only through `DATABASE_URL`.
- Audio stays out of the database. We store the transcript and notes, not the recording.

## Must have on the VM

- **HTTPS, so a domain or subdomain.** Browsers only allow the microphone on secure
  pages, and mobile apps often block plain HTTP.
- **A private database.** Never open the Postgres port to the internet. Only `api`
  connects to it.
- **A daily backup** copied off the VM, for example with `pg_dump`.

## What it costs

We look after the server, HTTPS and backups ourselves.

## Fallback

**Neon**, which is hosted Postgres. If the VM is not working by the end of Dec 26,
switch by changing `DATABASE_URL`. The backend itself would then need another host.
