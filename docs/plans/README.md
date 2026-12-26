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
9. **Run `make check` before every pull request,** once it exists. Do not open one while it
   fails.

## Commands: one `make` command for everything

Nobody should have to remember or look up a long command. If a person or an agent needs to
run something more than once, it gets a `make` command.

- **The root `Makefile` is shared and small.** It has the everyday commands and passes the
  work on to each side.
- **Each side owns its own Makefile:** `apps/client/Makefile` and `services/api/Makefile`.
- **A new laptop needs two commands:** `make setup`, then `make dev`.
- **`make check` is what GitHub runs too.** If it passes on your laptop, it should pass there.
- **`make help` lists every command** with one line on what it does.
- Commands that delete data ask first.
- Commands never print keys.

| Everyday command | What it does |
|---|---|
| `make help` | List every command |
| `make doctor` | Check the needed tools are installed, and say how to get what is missing |
| `make setup` | Install everything, and create `.env` files from the examples without replacing yours |
| `make dev` | Start the database, the backend and the web app |
| `make check` | Style, types and tests for both sides |
| `make fix` | Fix style problems that can be fixed automatically |
| `make test` | Tests only |

Each side also has its own commands, such as `make api-dev`, `make db-up`
or `make app-android`. They are listed in each plan.

**When you add something people need to run,** add its `make` command in the same pull
request, with a line for `make help`. READMEs and plans should show the `make` command, not
the long one behind it.

`make` comes with Linux and with Apple's developer tools. On Windows, use WSL. Keep the
Makefiles working with GNU Make 3.81, the old version that Macs have.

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
