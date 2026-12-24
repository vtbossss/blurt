# Working together

## Who leads what

| Area | Lead |
|---|---|
| `apps/client` | To decide |
| `services/api` | To decide |
| `packages/api-client`, `docs`, root files | Shared: tell each other before changing |

Leading an area means you review changes to it. Either person can work anywhere.

## Making a change

1. Pull the latest `main`.
2. Create a short branch: `client/record-button`, `api/transcribe`, `docs/setup`.
3. Keep it small enough to merge the same day.
4. Open a pull request and get a quick look from the other person.
5. Merge, then delete the branch.

`main` should always run. If it breaks, fixing it comes first.

## Changing the API

The API is where our work meets, so it changes in this order:

1. Agree on the change in [docs/api-contract.md](docs/api-contract.md).
2. Update the backend.
3. Regenerate `packages/api-client`. Never edit generated files by hand.
4. Update the app.

Until an endpoint is ready, the app uses a fake response that matches the contract.

## Commit messages

Start with the area: `client: add record button`, `api: add transcribe endpoint`,
`docs: update setup`.

## This repo is public

Before every push, check that you are not sharing:

- API keys or `.env` files
- The name or docs link of any unreleased Sarvam model, including in commit
  messages, branch names and pull requests
- Real people's recordings or journal entries

If a key is ever pushed, revoke it and create a new one. Deleting the commit is
not enough.
