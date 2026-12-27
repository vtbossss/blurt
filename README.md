<p align="center">
  <img src="docs/images/banner.svg" alt="Blurt. Read in one language. Journal in your own." width="100%">
</p>

<p align="center">
  A voice reading journal for any kind of book: paper, digital or audio.<br>
  Say what stuck after you read. Next time, hear a 30-second recap made from your own words.
</p>

<p align="center">
  <a href="https://github.com/vtbossss/blurt/actions/workflows/checks.yml"><img src="https://github.com/vtbossss/blurt/actions/workflows/checks.yml/badge.svg?branch=main" alt="Checks on main"></a>
</p>

> **We are building this now** for the Sarvam AI Year-End Hackathon, Dec 25 to 29, 2026.
> The setup and the first backend features work today. The app does not exist yet. See
> [what works today](#what-works-today).

## Why

- **Books fade.** You finish a chapter, and a week later the ideas are gone.
- **Reading happens in gaps.** After days away, it is hard to remember where you were.
- **Journaling is a chore.** Typing notes is slow, and recording yourself feels like a
  performance.
- **You may read in English and think in Hindi, Tamil or Bengali.** Your notes should not
  have to be in the book's language.

## How it works

<table>
  <tr>
    <td width="88"><img src="docs/images/step-hear.svg" width="64" alt=""></td>
    <td><b>Hear your recap.</b><br>Open the app and it plays "Previously in your book", from what you said last time.</td>
  </tr>
  <tr>
    <td><img src="docs/images/step-read.svg" width="64" alt=""></td>
    <td><b>Read.</b><br>On paper, on a Kindle or in any app. Blurt stays out of the way until you have something to say.</td>
  </tr>
  <tr>
    <td><img src="docs/images/step-talk.svg" width="64" alt=""></td>
    <td><b>Say what stuck.</b><br>Just talk, in the language you think in. One takeaway or many.</td>
  </tr>
  <tr>
    <td><img src="docs/images/step-keep.svg" width="64" alt=""></td>
    <td><b>It is kept for you.</b><br>Your takeaways go into your journal, ready for the next recap. You can fix or delete them.</td>
  </tr>
</table>

### For example

You are reading an English thriller, and you talk about it in Hinglish.

| You say | "Mujhe uske bhai pe bharosa nahi hai. Woh kuch chhupa raha hai." |
|---|---|
| **Blurt keeps** | Uska bhai kuch chhupa raha hai |
| **Next time, you hear** | "Pichli baar, aapko uske bhai pe bharosa nahi tha. Aapko laga woh kuch chhupa raha hai…" |

The recap follows your language and tone. It is made only from what you said, so
it has nothing to spoil. You can also ask for the whole book so far.

## Speak in your language

**English** · **हिन्दी** Hindi · **বাংলা** Bengali · **ગુજરાતી** Gujarati · **ಕನ್ನಡ** Kannada ·
**മലയാളം** Malayalam · **मराठी** Marathi · **ଓଡ଼ିଆ** Odia · **ਪੰਜਾਬੀ** Punjabi · **தமிழ்** Tamil ·
**తెలుగు** Telugu

These are the languages we are building for. Mixing them with English is fine too.

## What Sarvam AI does

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/sarvam-flow-dark.svg">
    <img src="docs/images/sarvam-flow.svg" alt="After you read: your voice goes to Saaras, which turns speech into text. Sarvam 105B finds your takeaways and they go into your journal. Next time: Sarvam 105B writes a short recap from your journal, and Bulbul speaks it in your language." width="100%">
  </picture>
</p>

The app never calls Sarvam directly. It talks to our backend, which keeps the API key off
people's devices.

## What works today

| Stage | What is in it |
|---|---|
| **Works now** | Local setup in three commands, and automatic checks on GitHub. In the backend: starting as a guest, and turning a recording of up to 3 minutes into text |
| **Building for the hackathon** | Speaking, books and journal, the recap, and a first-time story, on Android and the web |
| **Next** | A card to share a line you loved, typing instead of speaking, and checking a photo of a chapter summary |
| **Later** | Ideas linked across your books, reading circles with friends, a wider community, and iPhone |

The full order is in [the plans](docs/plans/README.md).

**Your words stay yours.** There is no login in the first version: each phone or browser
gets its own private journal. Recordings go to Sarvam to be turned into text, and we will not
keep them ourselves.

## Run it

You need [Docker](https://docs.docker.com/get-started/get-docker/) and
[Node](https://nodejs.org).

```bash
git clone https://github.com/vtbossss/blurt.git
cd blurt
make doctor   # checks your laptop has what it needs
make setup    # installs everything
make dev      # starts it
```

New here? [Getting started](docs/getting-started.md) explains every step, or
[your AI can do it for you](docs/ask-your-ai.md). `make help` lists every command.

The Sarvam API key is optional for now, and belongs only in `services/api/.env`.
`make config` puts it there.

## What is inside

| Folder | What it is | Built with |
|---|---|---|
| [`apps/client`](apps/client/README.md) | The app for Android and the web | TypeScript, Expo |
| [`services/api`](services/api/README.md) | The backend: Sarvam calls and storage | Python, FastAPI, Postgres |
| [`packages/api-client`](packages/api-client/README.md) | Typed calls to the backend, generated from it | TypeScript |
| [`packages/sample-recaps`](packages/sample-recaps/README.md) | Ready recaps of the sample book, in 11 languages | Sound and JSON |
| [`docs`](docs) | [Architecture](docs/architecture.md), [API contract](docs/api-contract.md), [plans](docs/plans/README.md), [decisions](docs/decisions) and [Sarvam guide](docs/sarvam/README.md) | |

## Who is building it

| Who | Builds |
|---|---|
| [@vtbossss](https://github.com/vtbossss) | Backend |
| [@hanzalahwaheed](https://github.com/hanzalahwaheed) | App and design |

Read [CONTRIBUTING.md](CONTRIBUTING.md) before your first change.
