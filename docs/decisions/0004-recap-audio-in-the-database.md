# 4. Keep recap audio in the database for now

- **Date:** 2026-12-27
- **Status:** Accepted, until we reach one of the numbers below

## Why

Speaking a recap is our most expensive step, so we save its sound and replay it for free. The first
plan kept it as a file on the server's disk. But the live backend cannot write any files, which
keeps the server safer, and a file can be left behind when its recap is deleted.

## Decision

The MP3 is in the `recaps` table, next to the recap's text.

- **Private:** changing or deleting an entry deletes the recap and its sound in one step.
- **Simple:** one backup has everything, and the server needs no changes.
- **Small enough:** a recap is up to about 450 KB, and we keep only the newest for each book. Even 50
  new ones every day for a year, with none deleted, is about 8 GB. The server has 200 GB.

The sound is only loaded when someone plays it, so lists of recaps stay fast.

## When to move it

Move it when one of these is true:

- The `recaps` table is over 10 GB
- A backup takes more than 10 minutes
- We run more than one server, or people far from it wait too long for the sound

To see the size: `SELECT pg_size_pretty(pg_total_relation_size('recaps'));`

## Where to move it

| | Files on our server | Object storage, such as Oracle's or Cloudflare R2 |
|---|---|---|
| Good for | Little work, no new account | Any size, any number of servers, its own copies |
| Costs | Nothing more | Little at first. Check the price then |
| We must build | A folder the backend may write to, a backup of it, and a clean-up of files left behind | The same clean-up, and private links that stop working after a few minutes |

**Object storage is the better one.** Files on our server only solve the first two reasons above.

## How to move it

The app never knows where the sound is, only `/v1/recaps/{id}/audio`. So nothing changes for it.

1. Add an empty `audio_key` column, and let `audio` be empty
2. Save new sounds in the new place. Read from there if there is a key, and from `audio` if not
3. Copy the old ones in the background, a few at a time, and check each copy
4. Delete the sound in the new place when its recap is deleted, and once a day look for any left behind
5. When every recap has a key, remove `audio`

All of it is in `app/repositories/recaps.py` and `app/services/saved_recaps.py`.
