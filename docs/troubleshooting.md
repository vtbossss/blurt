# Troubleshooting

Start here, whatever the problem is. These two commands change nothing:

```bash
make doctor
make config-check
```

Fix anything marked `FIX`. If it still does not work, find what you see below.

| What you see | Why | What to do |
|---|---|---|
| `Docker is installed but not running` | Docker Desktop is closed | Open it, wait until it says it is running, try again |
| `make: command not found` | `make` is not installed | Mac: `xcode-select --install`. Windows: use the Ubuntu window, then `sudo apt install make` |
| `No rule to make target` | You are in the wrong folder, or the command has a typo | Go to the `blurt` folder and run `make help` |
| `is missing. Run make config` | Your `.env` files are not there yet | `make config` |
| `port is already allocated` or `address already in use` | Another program took Blurt's port | See [Change a port](#change-a-port) |
| `password authentication failed` | The database was made with an older password | See [Start clean](#start-clean) |
| `The backend did not start` | The lines above it say why | Read them, or run `make logs` |
| `"database":"unreachable"` | The database stopped | `make dev` |
| `no space left on device` | Your disk is full | Free some space. In Docker Desktop you can also remove images you no longer use |
| The phone cannot reach the backend | Different Wi-Fi, or your laptop's address changed | Join the same Wi-Fi, run `make config-phone`, then `make dev` |
| `The app is not installed yet` | The app's packages are missing | `make app-setup` |
| The app says it cannot reach the backend, but the health link works | The backend does not allow the web app's address yet (CORS) | Nothing to fix on your laptop. It is in the backend plan, 0.14 |
| The API client check fails on GitHub | The API changed but the client was not regenerated | `make api-client`, then commit the changes |
| Style errors in `make check` | Code style | `make fix`, then `make check` |

## Change a port

1. Open `.env` in the `blurt` folder.
2. Delete the number after `API_PORT=` (backend) or `DB_PORT=` (database). Keep the rest.
3. Run `make config`. It picks a free one.
4. Run `make dev`.

## Start clean

This deletes the books and entries in the database **on your laptop**. It asks first.

```bash
make reset
make setup
```

## Still stuck?

Copy the error into your AI with the prompt in [Ask your AI](ask-your-ai.md#something-broke).
Check that it has no key or password in it first.
