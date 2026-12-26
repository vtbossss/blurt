# Getting started

From an empty laptop to a running Blurt. You need about 15 minutes, most of it waiting for
downloads.

Rather have your AI do it? Go to [Ask your AI](ask-your-ai.md). Don't know a word? Look in
[Words](words.md). Something went wrong? See [Troubleshooting](troubleshooting.md).

**What works today:** the backend starts and says it is healthy. In the app, you
can add a book, talk, see your words and keep them. Takeaways are only your own sentences,
and the recap has no sound yet.

## 1. Install the tools

| Tool | What it is for | Get it |
|---|---|---|
| Git | Downloads and saves the code | [git-scm.com](https://git-scm.com/downloads) |
| Docker Desktop | Runs the backend and the database | [docker.com](https://docs.docker.com/get-started/get-docker/) |
| Node (the LTS version, at least 22.13) | Runs the app | [nodejs.org](https://nodejs.org) |

- **Mac:** also open Terminal, type `xcode-select --install`, and press Enter. That gives
  you `make`. If it says the tools are already installed, you are fine.
- **Windows:** install [WSL](https://learn.microsoft.com/windows/wsl/install) first. Do
  every step below in the Ubuntu window it gives you. There, run
  `sudo apt install make` once.

Open Docker Desktop and wait until it says it is running.

## 2. Get the code

```bash
git clone https://github.com/vtbossss/blurt.git
cd blurt
```

Run every command from here on inside this `blurt` folder.

## 3. Check your laptop

```bash
make doctor
```

You should see `Your laptop is ready.` If a line says `FIX`, do what the line under it
says, then run it again.

## 4. Set everything up

```bash
make setup
```

It asks for a Sarvam key. Paste yours, or press Enter to skip. You do not need it to build: the backend uses a free, fake Sarvam unless you run
`make api-real`.
What you paste stays hidden, and is saved only on your laptop.

You should see `Setup is done.` The first time takes a few minutes.

## 5. Start it

```bash
make dev
```

You should see `The backend is running:` and two links. Open the **Health check** link. It
should say:

```json
{"status":"ok","database":"ok"}
```

Blurt's backend is running on your laptop.

The same command then starts the app and opens it in your browser. If it does not open by
itself, go to [localhost:8081](http://localhost:8081). You should see `What are you reading?`

The app keeps using this terminal window. Press Ctrl+C to stop the app. The backend goes on
until you run `make stop`.

The number in the link may differ from your friend's. Setup picks one that is free on
your laptop.

## Every day

| I want to | Type |
|---|---|
| Get the latest code | `git pull` |
| Start working | `make dev` |
| Start only the app | `make app-web` |
| See what the backend says | `make logs` |
| Stop everything | `make stop` |
| Check my work before a pull request | `make check` |
| Fix style mistakes | `make fix` |
| See every command | `make help` |

App and backend code reload by themselves when you save a file.

## Using a real phone

The phone must be on the same Wi-Fi as your laptop.

```bash
make config-phone
```

Then run `make api-dev`, and after it `make app-android`.

- **Android emulator, or a phone connected by USB:** the app opens by itself. This needs
  [Android Studio](https://docs.expo.dev/workflow/android-studio-emulator/).
- **Phone on Wi-Fi:** install [Expo Go](https://expo.dev/go), then scan the code in the
  terminal.

`make config-phone` also lets others on that Wi-Fi reach your backend, so use a
network you trust. `make config-laptop` undoes it.

## Where your settings live

`make config` makes these three files. They stay on your laptop and are never committed.

| File | What is in it |
|---|---|
| `.env` | Database password, and which ports to use |
| `services/api/.env` | Your Sarvam key |
| `apps/client/.env` | Where the app finds the backend. No secrets |

To add your Sarvam key later, run `make config` again. To change it, open
`services/api/.env` and edit the line yourself. Never paste a key into a chat, an AI or
GitHub.
