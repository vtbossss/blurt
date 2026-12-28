# Notes for AI agents

- Read `README.md`, `docs/architecture.md` and `docs/api-contract.md` for what we are
  building, and `docs/decisions/` for choices already made.
- This repo is public. Never commit keys, `.env` files, or the name or docs link of an
  unreleased model.
- Follow `CONTRIBUTING.md`: changes go through pull requests, and API changes are
  agreed first.

## Two halves, two plans, two agents

| Your side | Your folder | The only plan you may edit |
|---|---|---|
| Frontend | `apps/client` | `docs/plans/frontend.md` |
| Backend | `services/api` | `docs/plans/backend.md` |

- If you do not know which side you are on, ask the person you are working with before
  changing anything.
- **Before you start:** pull the latest `main` and read `docs/plans/README.md` and both plans.
- **Never edit the other side's plan,** even to fix a typo. Put what you need under
  "Need from the other side" in your own plan.
- **Before you open a pull request:** update your own plan in the same pull request,
  and run `make check`.
- **Use `make` commands.** If you need to run something more than once and it has no
  command, add one in the same pull request. Run `make help` to see them all.
- **Setting up for someone?** Follow `docs/getting-started.md`: `make doctor`,
  `make setup`, `make dev`. Explain each step in plain words.
- **The live server is for real people.** Never run `make deploy`, `make deploy-api`,
  `make deploy-app`, `make undo-app`, `make server-let-in` or `make server-setup` unless your person
  said yes to that exact run. Do not open `make server-db`: it holds private journals.
- **Never ask for, read or print keys or `.env` files.** People type keys themselves into
  `make config`.

## Sarvam AI

- Before writing or changing any code that calls Sarvam AI, read
  `docs/sarvam/README.md`, then open the live docs page for the endpoint you are
  calling. Do not rely on memory for model names, limits or parameters.
- `docs/sarvam/all-pages.md` lists every Sarvam docs page by service. It is long, so
  search it instead of reading it all.
- Credits are limited. Use the fake Sarvam, and ask the person you are working with before
  making any real call.
