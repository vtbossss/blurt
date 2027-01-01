# The live server

The web app is at `https://blurt.vtbossss.com`, and the backend at `https://blurt.vtbossss.com/api`.
They run and deploy separately. For example, the backend's health check is
[`/api/health`](https://blurt.vtbossss.com/api/health). The app uses that address, plus `/v1/...`.
The page that lists every endpoint is only on laptops, so it does not invite strangers.

## Everyday use

Run these on your laptop, from the top folder.

| Command | What it does |
|---|---|
| `make deploy` | Put the current `main` online: the backend, then the web app. Merge your pull request first. It shows what changes, and asks you to type `yes` |
| `make deploy-api` | The same, but only for the backend. The web app keeps running |
| `make deploy-app` | The same, but only for the web app. The backend and the database keep running |
| `make undo-app` | Put the web app back to the version before. The next deploy brings the newest one again |
| `make server-status` | See the version, health, memory and disk space |
| `make api-try on=live` | Send it real requests and check the answers. [More](../requests/README.md) |
| `make dashboard on=live` | Open our private dashboard with the real numbers. See below |
| `make server-logs` | Follow what the server says. Ctrl+C to leave |
| `make server-db` | Look inside the live database, without a password. Read-only. It holds private journals, so open it only to fix a problem |
| `make server-backup` | Save a backup now, with a copy in Oracle |
| `make server-test-restore` | Check that the newest backup works. It fills an empty database of its own, compares how many rows there are, and never touches the live one |
| `make server-reset-limits` | Start today's limits again for everyone, or with `reader=ID` for one reader. It shows what that can cost, and asks first |
| `make server-setup` | Prepare the server, or change the Sarvam key, the backup key, the Resend key or the backup link. Safe to run again. Run `make deploy-api` afterwards, so that the backend sees a new key |

`make deploy-api` builds the new version, saves a backup, updates the database, then swaps the
backend. People keep getting answers while it does, only a little slower. If the new version is
broken, it shows you why, and the last working version stays or comes back by itself. Database
changes are not undone, so see the rules below.

`make deploy-app` builds the web app and swaps only its container. If the new one does not build or
start, people keep the last one. It warns you if `main` has backend changes that are not online yet.
**If a change needs both, use `make deploy`.** It changes nothing if the web app does not build.

**Old versions:** after a deploy that worked, the server deletes old versions of the part it deployed. It keeps the last
three, and always the one that is running and the one that `make undo-app` goes back to. It never touches the
other apps' images.

**Before you deploy:** only from `main`, only after GitHub's checks pass, and not in the last hours
before a deadline unless something is broken. Only the backend lead deploys the backend. AI agents ask
every time.

## The live dashboard

`make dashboard on=live` opens it in your browser. Start at the top: **Is Blurt okay right now?** Red means
that you should look closer.

| Question | What it shows |
|---|---|
| Is Blurt okay right now? | Up or down, failures and people in the last hour, today's limits, the newest problems |
| Are we running out of credits? | What we spent, about how many credits are left, and for how many days |
| Is anything broken? Is it fast enough? | Errors, how Sarvam answered, and how long people wait |
| Is anyone using it? | How far people get, from opening Blurt to coming back, and what one reader costs |
| Do recaps sound right? | What readers did not like, in each language |
| Is the server healthy? | Memory, disk, the newest backup and its copy, and what was put online when |

- **Only the two leads can open it.** It has no address and no open port. The command goes through your own login
  to the server, and closing the window closes it.
- **It holds no journals.** Its database login can read only numbers, and a test fails if that changes.
- **The server checks itself** every 5 minutes, with a line in its own timetable, so the dashboard also shows
  when the backend was down.
- **The credits are our guess.** Look at the real balance on Sarvam's dashboard, and put it in `credits_were` and
  `credits_on`, at the end of `../dashboard/blurt.json`.
- **It cannot warn you by itself,** and it is gone when the whole server is down. Use an uptime check from
  outside for that.

## Someone who may only deploy the web app

They get their own login, and it opens a side door: [`door.sh`](door.sh). It knows only `make deploy-app`,
`make undo-app`, `make server-status`, `make server-logs` and `make dashboard on=live`. It never gives a
command line or a tunnel, and they do not need your login, the Oracle account or any key of ours.

**You, the backend lead:**

1. Ask for their **public** key. It is one line that starts with `ssh-ed25519`. Never take a private key.
2. Run `make server-let-in name=asha`, and paste the key. It shows a fingerprint. Ask them if it is the same
   on their side.
3. Send them the server's address in private. Neither the address nor their key belongs in this repo.

To take it away: `make server-keep-out name=asha`. `make server-status` shows who has a door, and what they
did last.

**They:** put `SERVER=blurt-app@the-address` in `.env` in the top folder. If their key does not have the usual
name, they also need an entry for the server in `~/.ssh/config`. Then they try `make server-status`.

**What the server checks each time,** whatever their laptop says:

- Only the newest `main`, and only after GitHub's checks passed.
- If `main` changes anything in this folder besides guides, you have to deploy it once yourself. So nobody can
  open their own door wider with a pull request.
- The logs are the app's and the backend's, never the database's. They hold no journals, voices or keys.
- It writes down who did what, in `.git/blurt-door.log` on the server.

The door itself belongs to `root`, outside this repo. After a change to `door.sh`, `make server-status`
reminds you to run `make server-let-in` again.

## Changing the database

1. Change the tables in `app/repositories/tables.py`.
2. Run `make db-migration name=add_books`. It writes a file with the change. Read it.
3. Merge it, then run `make deploy`. Your data stays.

- **If the change fails,** Postgres undoes all of it, and the old backend keeps running.
- **Add first, remove later.** The old backend runs for a few seconds after the change, so it must
  still work. Remove a column in a later deploy, once nothing uses it.
- **Backups:** every deploy saves one first. See below.

## Backups

- **Every night,** the server saves the whole database in `/var/backups/blurt`, and deletes what is over
  14 days old. The first deploy after Dec 27 sets this up, as one line in the server's own timetable
  (`crontab -l`). What happened each night is in `nightly.log`, in the same folder.
- **A copy goes to Oracle,** to the private bucket `blurt-backups`, in case the server dies. There are 14
  names, such as `blurt-3-of-14.dump`, and each night replaces the copy from 14 days before.
- **It stays free.** Oracle gives 10 GB for nothing. A backup over 500 MB is not copied, so 14 of them never
  pass 7 GB.
- **`make server-status`** warns you if there is no backup, or no copy, from the last day and a half.
- **Someone who deletes their journal** is gone from every backup after about 14 days.

### The link to Oracle

The server gets one link that can only add files to that bucket, never read or list them. It is still a
secret: never put it in a chat or in this repo.

1. In Oracle Cloud, open the bucket `blurt-backups`, then **Pre-authenticated requests**, and create one.
2. Choose the whole bucket, and the access that only **writes** objects. Leave listing off. Choose an end
   date far away, and write that date down: the copies stop on that day.
3. Oracle may show the link only once. Copy it, run `make server-setup`, and paste it when it asks.
4. Run `make server-backup`. It says `Copied it to Oracle`.

### If the server or its database is lost

There is no command for this yet, so take your time, and ask for help:

1. Download the newest copy from the bucket in Oracle Cloud, or take a file from `/var/backups/blurt`. It
   holds private journals, so delete it from your laptop afterwards.
2. Put Blurt on the server, as in "The first time" below, up to `make deploy`.
3. Stop the backend, restore the file into the empty database with `pg_restore`, and deploy again.

## The first time

You need a login to the server, and permission from whoever looks after it.

1. **Tell Blurt how you log in.** Add a line to `.env` in the top folder, with the name you use
   after `ssh`:

   ```text
   SERVER=name-of-your-ssh-login
   ```

   It stays on your laptop, because this repo is public.

2. **Prepare the server:**

   ```bash
   make server-setup
   ```

   It copies Blurt to `/srv/blurt`, makes up the database passwords, and asks for the Sarvam key,
   a backup key from another account, and the link for backups. They stay hidden while you paste them, and you can skip the last two.

3. **Put it online:**

   ```bash
   make deploy
   ```

   You should see `The backend is online` and `The web app is online`.

## How it fits together

```text
Internet -> shared Caddy proxy (HTTPS) -> /api/*          -> blurt-api -> Postgres
                                       -> everything else -> blurt-web (the app's files)
```

- **Other apps use this server too.** One shared Caddy proxy, `edge-caddy`, owns ports 80 and 443
  for all of them. It is not part of this repo. It must be running before the first deploy.
- **We add one file to it:** `blurt.caddy`, which covers only our own address. If Caddy refuses it,
  the old one goes back, so a mistake here cannot stop the other apps.
- **The database is private.** It has no open port, and only the backend can reach it.
- **The backend has its own login,** `blurt_api`. It can read, add, change and delete rows, but not
  change the tables. The owner's login, `blurt`, is only for database updates and backups.
- **Everything comes back by itself** after a crash or a server restart.
- **Settings and secrets** are in `/srv/blurt/.env`, which only the server's login can read. The
  choices are in [`.env.example`](.env.example). After changing one, run `make deploy`.

## If something is wrong

| What you see | What to do |
|---|---|
| `Tell Blurt how you log in to the server` | Do step 1 above |
| `make deploy` waits, then says it timed out | Check your internet. If you use a VPN, turn it off |
| `The shared proxy is not running` | Ask whoever looks after the server to start `edge-caddy` |
| `is broken, so nothing was changed` or `Blurt is back on version` | People still have the old version. Read the lines above, fix the problem, merge, and deploy again |
| `Blurt is DOWN` | Read `make server-logs`, and fix it now. People cannot use Blurt |
| The app says `daily_limit` | Someone reached today's limit. It starts again at midnight in India |
| `One internet address is sending too much` in `make server-logs` | Nothing. We refuse part of what that address sends, and everyone else can go on. If it is a room full of real people, raise `REQUESTS_PER_MINUTE_PER_ADDRESS` in the server's settings file, then run `make deploy-api` |
| The app says `sarvam_unavailable` | Look for the reason in `make server-logs`: the key, the credits, or Sarvam itself |

## Not here yet

`make restore`, `make rollback` and alerts. They are in the
[backend plan](../../../docs/plans/backend.md), phase 5 and step 1.13.
