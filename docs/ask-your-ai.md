# Ask your AI

Open this folder in an AI coding tool, such as Claude Code, and paste one of these. The
rules in [AGENTS.md](../AGENTS.md) tell it how we work.

**Never give an AI your keys or `.env` files.** It does not need them. If it asks, say no.

## Set it up

> Set up this project on my laptop by following docs/getting-started.md. Tell me what each
> step does in plain words. If I need to install or click something, tell me exactly what
> to do and wait. Do not ask for my Sarvam key or open any .env file. When it works, show me
> the health check.

Your AI cannot type your key for you. Run `make config` in your own terminal to add it.

## Understand it

> Read README.md, docs/architecture.md and docs/plans/README.md. Explain to me, as if I
> have never written code, what Blurt does and what each folder is for.

> Explain what this file does in plain words, and when it runs: `path/to/file`

## Start work

> I work on the **backend**. Pull the latest main, read docs/plans/README.md and both plans,
> then tell me what is done, what is next and what is blocking us. Do not change anything
> yet.

For the app side, say **frontend** instead.

> Build the next open task in my plan. Before you start, tell me in a few lines what you
> will do. When you finish, run make check and update my plan.

## Something broke

> This went wrong: `paste the error here`. Use docs/troubleshooting.md and find out why
> before you change anything. Explain the cause in plain words, then suggest the smallest
> fix.

## Finish

> Run make check and fix what it finds. Then show me what changed in plain words and open a
> pull request.
