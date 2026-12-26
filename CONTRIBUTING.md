# Working together

## Who leads what

| Area | Lead |
|---|---|
| `apps/client` | `hanzalahwaheed` |
| `services/api`, `packages/api-client` | `vtbossss` |
| `docs`, root files | Shared: tell each other before changing |

The lead makes the final call in their area. Either person can work anywhere, but
tell the lead first.

Each side has its own plan in [docs/plans](docs/plans/README.md). Only that side and its
agent edit it.

## Making a change

1. Pick or create a GitHub issue and assign it to yourself.
2. Pull the latest `main` and create a short branch: `client/record-button`,
   `api/transcribe`, `docs/setup`.
3. Keep it small enough to merge the same day.
4. Run `make check`, once it exists. Fix anything it finds.
5. Open a pull request and link the issue, for example `Closes #12`.
6. Squash and merge. GitHub deletes the branch for you.

`main` should always run. If it breaks, fixing it comes first.

## When to ask for a review

Ask the other person, and wait for them, when you change:

- The API contract or `packages/api-client`
- Shared or root files
- Anything you are unsure about

Otherwise, check your own work and merge it. Nobody should be stuck waiting.

## Rules on `main`

GitHub enforces these:

- Every change goes through a pull request. No approval is required.
- Squash merge only, so each pull request becomes one commit.
- No force pushes, and `main` cannot be deleted.

Automatic checks will be added with the first code, then required before merging.

## Staying in sync

- **Two short check-ins a day:** what is done, what is next, what is stuck.
- **GitHub Issues** is the to-do list for code, with one owner per issue. The
  whiteboard is for ideas.
- **Merge something into `main` every day** during the hackathon.

## Changing the API

The API is where our work meets, so it changes in this order:

1. Agree on the change in [docs/api-contract.md](docs/api-contract.md).
2. Update the backend.
3. Regenerate `packages/api-client`. Never edit generated files by hand.
4. Update the app.

Until an endpoint is ready, the app uses a fake response that matches the contract.

## Commit messages and pull request titles

The pull request title becomes the commit on `main`. Start with the area: `client: add record button`, `api: add transcribe endpoint`,
`docs: update setup`.

## This repo is public

Before every push, check that you are not sharing:

- API keys or `.env` files
- The name or docs link of any unreleased Sarvam model, including in commit
  messages, branch names and pull requests
- Real people's recordings or journal entries

If a key is ever pushed, revoke it and create a new one. Deleting the commit is
not enough.
