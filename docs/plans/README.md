# The two plans

Blurt is built in two halves. Each half has its own plan and its own agent.

| Plan | Covers | Who edits it |
|---|---|---|
| [frontend.md](frontend.md) | UX, UI, web app and Android app | The frontend lead and their agent only |
| [backend.md](backend.md) | API, database, Sarvam AI, server | The backend lead and their agent only |

Everyone reads both. The first version of each came from the team whiteboard on
Dec 26, 2026.

## Rules for agents

1. **Know your side.** The frontend agent works in `apps/client`. The backend agent
   works in `services/api`. If you do not know which one you are, ask the person you
   are working with before you change anything.
2. **Never edit the other plan.** Not a typo, not a tick. If it looks wrong or out of
   date, write that in "Need from the other side" in your own plan.
3. **Before you start work,** pull the latest `main` and read both plans. In the other
   plan, look at "Where we are" and "Need from the other side" first.
4. **Before you open a pull request,** update your own plan in that same pull request:
   tick finished tasks, update "Where we are", and add a line to the log.
5. **Tick a task only when it works,** not when the code is written.
6. **If the other side's change affects you,** update your own plan to match, or raise
   it under "Need from the other side".
7. **The API belongs to both.** Agree on changes in
   [the API contract](../api-contract.md) before building them.
8. **Merge small pieces often.** The other agent only sees what is on `main`.
9. **Run `make check` before every pull request.** Do not open one while it fails.

## Easy setup: Docker, `make` and one config step

**The goal:** someone who has never seen this repo gets it running by following one page, or
by asking their AI to do it.

A new laptop needs three commands:

```bash
make doctor
make setup
make dev
```

### What runs where

| Part | Runs in | What you install |
|---|---|---|
| Postgres, backend, backend lint and tests | Docker Compose | Docker |
| Web app and Android app | Your laptop | Node, and an Android phone or emulator |

The app stays outside Docker because it needs to reach your phone or emulator. Everything
else is in Docker, so both laptops and GitHub run the same versions, and the frontend side
never has to install Python or Postgres.

### Local config: `make config`

`make setup` runs this for you. It builds the `.env` files on your laptop:

- Copies each `.env.example`, and fills in what it can by itself: a random database
  password, and ports that are free on your laptop.
- Asks you to type the Sarvam key, without showing it. **You can skip it.** Once we
  call Sarvam, the backend will use ready-made fake answers when there is no key, so the
  app can be built without one.
- Never replaces a value you already set. Run it again at any time.
- `make config-check` says what is missing or wrong, by name only. It never prints a value.
- `make config-phone` lets a phone on your Wi-Fi reach the backend. `make config-laptop`
  undoes it.

People type keys themselves. An AI agent must never ask for one, read `.env`, or print it.

### Everyday commands

If a person or an agent needs to run something more than once, it gets a `make` command.

| Command | What it does |
|---|---|
| `make help` | List every command |
| `make doctor` | Check the needed tools are installed and running, and say how to fix what is not |
| `make setup` | Install everything, build the config and prepare the database |
| `make config`, `make config-check` | Build or check your local config |
| `make dev` | Start the database, the backend and the web app |
| `make stop` | Stop everything. Your data stays |
| `make status`, `make logs` | See what is running, and what it says |
| `make check` | Style, types and tests for both sides |
| `make fix` | Fix style problems that can be fixed automatically |
| `make test` | Tests only |
| `make reset` | Delete local data and start clean. Asks first |

Rules for the Makefiles:

- **The root `Makefile` is shared and small.** It passes the work on to
  `services/api/Makefile` and `apps/client/Makefile`. Each side owns its own.
- Each side also has its own commands, such as `make api-dev` or `make app-android`. They
  are listed in each plan.
- Every command has one line in `make help`, and says what to do next when it fails.
- Commands that delete data ask first. Commands never print keys.
- When you add something people need to run, add its `make` command in the same pull
  request. Guides show the `make` command, not the long one behind it.
- Keep them working with GNU Make 3.81, the old version that Macs have. On Windows, use WSL.

### Checks on GitHub

A basic GitHub Actions workflow runs on every pull request, and on `main` after a merge:

| Check | What it runs |
|---|---|
| Backend | `make api-check`, with a real Postgres and the fake Sarvam |
| App | `make app-check` |
| API client | Generates it again, and fails if someone forgot to commit it |
| Setup | Runs `make setup` on an empty machine, starts the backend, and checks `/health` answers |

- It uses the same `make` commands as your laptop, so a pass there should mean a pass here.
- It needs no Sarvam key, so it costs nothing and leaks nothing.
- Once it is green on `main`, make the checks required before merging.

### Guides anyone can follow

| Guide | What is in it |
|---|---|
| `docs/getting-started.md` | From an empty laptop to a running app. Every step says what to type and what you should see |
| `docs/troubleshooting.md` | Common problems: what you see, why, and the command that fixes it |
| `docs/ask-your-ai.md` | Prompts to copy, such as "Set up this project and tell me when it works" or "Explain what this folder does" |
| `docs/words.md` | Every technical word we use, in one plain sentence |

- Short sentences and no unexplained words. Every command can be copied as it is.
- Change the guide in the same pull request as the thing it describes.
- **The real test:** someone who did not build it follows the guide without help. Whatever
  stops them gets fixed in the guide or in the command.

## Phases

Both plans use the same phase numbers. A phase is done when both halves are done and
work together.

| Phase | What people can do after it | When |
|---|---|---|
| 0. Set up | Nothing yet: both halves run and can talk | Dec 26 |
| 1. Speak | Record, and see their own words | Dec 26 to 27 |
| 2. Books and journal | Add a book, and keep takeaways for it | Dec 27 |
| 3. Recap | Come back and hear the recap | Dec 27 |
| 4. Reading and first time | Read without distraction, and learn the app with a sample story | Dec 28 |
| 5. Ready to submit | Use it from a public link and an Android app | Dec 29, by 8 PM |
| 6. Sharing card | Share a line they loved | If there is time |
| 7. More ways in | Type instead of speaking, or be asked a question first | If there is time |
| 8. Pages | Check a chapter summary from a photo, read a PDF in the app | If there is time |
| 9. The reader's profile | See how their ideas connect across books | After the hackathon |
| 10. Community | Reading circles, status and more | Last phase |
| 11. Later ideas | See each plan | Not planned yet |

**Phases 0 to 5 are the hackathon demo.** Do not start phase 6 until the full loop in
phase 3 works on a real phone. The submission closes at 12 AM IST on Dec 30.

To change the order, both leads agree first. Then each agent updates its own plan, and
this table changes in the same pull request as the first of those updates.

## Decided on Dec 26

- **No login for now.** Each phone or browser gets its own private journal. Real
  accounts come in phase 10.
- **After reading, people just talk.** A small hint, such as "What stayed with you?",
  helps them start. The app does not ask a question out loud.
- **The recap** covers the last session plus a little before it. People can also ask
  for the whole book so far.
- **Community comes last.**
- **Languages:** 10 Indian languages plus English. See
  [decision 3](../decisions/0003-voice-and-language.md).

## Hackathon jobs for people

These are not in either plan, because a person has to do them. Check the
[hackathon page](https://www.sarvam.ai/year-end-hackathon) for the latest rules and points.

- [ ] Merge something every day, Dec 25 to 29
- [ ] Post about progress on social media, tag `@SarvamAI` and `@SarvamForDevs`, add
      `#SarvamYearEndHackathon`, then add each post's link on the hackathon site
- [ ] Send project updates on the hackathon site, by 8 PM. Reviews take about 3 hours, and
      none happen from 12 AM to 8 AM IST
- [ ] Use at least three Sarvam products. Phases 1 to 3 already use Saaras, Sarvam 105B
      and Bulbul
- [ ] Show the app working in several Indian languages. Each one earns points
- [ ] Fill in the product feedback form
- [ ] Choose the track: Read More Books or Beta Testers
- [ ] Record the demo video, and check the README setup steps work
- [ ] Submit by 8 PM on Dec 29. It closes at 12 AM IST on Dec 30
