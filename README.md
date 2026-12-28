<p align="center">
  <img src="docs/images/banner.svg" alt="Blurt. Read in one language. Journal in your own." width="100%">
</p>

<h3 align="center">Previously on… your book.</h3>

<p align="center">
  After you read, say what stuck with you. Next time you open the book,<br>
  Blurt plays you a short recap, like before a new episode, made from <b>your own thoughts</b>.
</p>

<p align="center">
  <a href="https://blurt.vtbossss.com"><b>Try Blurt in your browser</b></a><br>
  Free, with no sign-up. It starts with a sample book, so you hear a recap in the first minute.
</p>

<p align="center">
  <a href="https://github.com/vtbossss/blurt/actions/workflows/checks.yml"><img src="https://github.com/vtbossss/blurt/actions/workflows/checks.yml/badge.svg?branch=main" alt="Checks on main"></a>
</p>

## Hear one now

Imagine you read a chapter of Gandhi's "My Experiments with Truth" yesterday, and told Blurt what you
thought. Today it says this. Pick a language, and it plays in your browser:

[English](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/en-IN.mp3) ·
[हिन्दी](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/hi-IN.mp3) ·
[বাংলা](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/bn-IN.mp3) ·
[ગુજરાતી](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/gu-IN.mp3) ·
[ಕನ್ನಡ](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/kn-IN.mp3) ·
[മലയാളം](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/ml-IN.mp3) ·
[मराठी](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/mr-IN.mp3) ·
[ଓଡ଼ିଆ](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/od-IN.mp3) ·
[ਪੰਜਾਬੀ](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/pa-IN.mp3) ·
[தமிழ்](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/ta-IN.mp3) ·
[తెలుగు](https://raw.githubusercontent.com/vtbossss/blurt/main/packages/sample-recaps/te-IN.mp3)

> Last time, Gandhi spelled "kettle" wrong at school. His teacher wanted him to copy from the next
> boy, but he did not even understand that. **You loved how honest he was.** Then he stole a little
> gold, and told his father everything in a letter. **You thought his father would be angry,** but he
> just cried, and tore up the letter. **You cried too.**

It does not sum up the book. It reminds you of what *you* felt, in the language *you* spoke. You never
have to pick one first: just talk, and Blurt follows.

This one is our ready example, for people who are new. We wrote its words, and Bulbul speaks them. Your
own recap is written by Sarvam 105B, only from what you said.

## Why

- **Books fade.** You finish a chapter, and a week later the ideas are gone.
- **Reading happens in gaps.** After days away, you have lost the thread, so you stop.
- **Notes are a chore.** Typing is slow, so most of us never do it.
- **You may read in English and think in Hindi, Tamil or Bengali.** Your notes should not have to be
  in the book's language.

## How it works

<table>
  <tr>
    <td width="88"><img src="docs/images/step-hear.svg" width="64" alt=""></td>
    <td><b>Hear your recap.</b><br>Open Blurt and tap "Where you left off". It plays a short recap, made from what you said last time.</td>
  </tr>
  <tr>
    <td><img src="docs/images/step-read.svg" width="64" alt=""></td>
    <td><b>Read.</b><br>On paper, on a Kindle or in any app. Blurt stays out of the way until you have something to say.</td>
  </tr>
  <tr>
    <td><img src="docs/images/step-talk.svg" width="64" alt=""></td>
    <td><b>Say what stuck.</b><br>Tap the mic and talk for up to 3 minutes, in the language you think in. One takeaway or many.</td>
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

### Three things we decided early

- **Any book, anywhere.** Paper, Kindle, audiobook or borrowed. There is nothing to upload. Search for it by title
  or author, or add it yourself.
- **No quiz, no score, no streak.** There is no wrong answer about what a book meant to you.
- **Only what you said.** The recap is made from your journal, not from the book, so it has nothing to
  spoil. You can correct or delete every note.

## What Sarvam AI does

Take away any one of these three, and there is no Blurt:

| | Its job |
|---|---|
| **Saaras v4** | Turns your voice into text, also when you mix languages in one sentence |
| **Sarvam 105B** | Finds your takeaways and the mood, then writes the recap in your language |
| **Bulbul v4 Flash** | Speaks it. A tense chapter sounds a little faster, and a sad one a little slower |

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/sarvam-flow-dark.svg">
    <img src="docs/images/sarvam-flow.svg" alt="After you read: your voice goes to Saaras, which turns speech into text. Sarvam 105B finds your takeaways and they go into your journal. Next time: Sarvam 105B writes a short recap from your journal, and Bulbul speaks it in your language." width="100%">
  </picture>
</p>

Some details that took the most work:

- **The recap stays true to you.** Our code decides its shape, such as the opening, which notes go in
  and how long it is. Sarvam 105B writes the sentences. That keeps it from adding things.
- **Two scripts.** Bulbul reads Indian words best in their own script, but many people read them in
  English letters. So we write both: one to hear, one to see.
- **Long thoughts.** Longer recordings are cut at pauses, so words stay whole, and the parts are sent
  together.
- **It is quick.** A new recap takes about 1 to 3 seconds. After that, it is saved, and plays at once.
- **The takeaways that matter.** If you say a lot, Sarvam Prism helps to choose which ones to keep. Your own words stay in
  your journal too.
- **Finding your book.** The search starts from 3 letters, and forgives small mistakes. "the alkemist" still finds
  The Alchemist. The books come from [Open Library](https://openlibrary.org).

The app never calls Sarvam directly. It talks to our backend, which keeps the API key off people's
devices.

## Speak in your language

**English** · **हिन्दी** Hindi · **বাংলা** Bengali · **ગુજરાતી** Gujarati · **ಕನ್ನಡ** Kannada ·
**മലയാളം** Malayalam · **मराठी** Marathi · **ଓଡ଼ିଆ** Odia · **ਪੰਜਾਬੀ** Punjabi · **தமிழ்** Tamil ·
**తెలుగు** Telugu

- **Nothing to set up.** Blurt hears which language you speak, and your recap comes back in it.
- **Mix them.** "Mujhe ending pasand aayi" is fine. Most of us talk like that.
- **Always want the same one?** Choose your recap's language in Settings, for example Tamil, even if you
  sometimes talk in English. You can go back to Automatic at any time.
- **Your letters.** Read Indian languages in their own script, or in English letters.

We chose the Hindi and English voices by ear, from 16, without knowing which ones we used before. If you speak one
of the other languages, please [tell us](https://github.com/vtbossss/blurt/issues) how it sounds.

## Your words stay yours

- **No sign-up.** We never ask for your email, and a name is your choice. Each phone or browser has its
  own private journal.
- **We do not keep your voice.** A recording goes to Sarvam AI to become text, and we never save it.
- **You can delete it.** Remove one entry, or all of them with "Delete my data" in Settings. What you delete is gone from our
  backups after about 14 days.

As a guest, only your device can open your journal. If you uninstall Blurt or clear your browser's
data, you cannot get it back.

## Where we are

We are building Blurt for the Sarvam AI Year-End Hackathon, Dec 25 to 29, 2026, on the
**Read More Books** track: help people read more, and remember it.

**What works today,** at [blurt.vtbossss.com](https://blurt.vtbossss.com) and in our Android app:

- Four short steps to start, and a sample book to try it with
- Talk in any of 11 languages, and get your words and takeaways in your journal. You can correct them
- A recap of last time, and one of the whole book so far
- The app itself in 11 languages, with several colour themes
- **You:** your name, the phrases you never want to lose, and how your books felt
- **Circle:** see how reading with friends will work. The friends in it are examples for now

**Coming next.** The backend is ready for all of these, and the app gets them one by one:

- Real friends and circles of up to five people, by an invite link. You see each other's books, and only the thoughts someone
  chooses to share. A thought that gives away the story stays hidden until you tap it
- Type instead of talking, for the bus or a quiet room
- Choose if a woman or a man speaks your recap
- Tell us what you think, in one tap
- "Delete my data" also deletes your books and settings, in one go

**Later:** more sample books, keeping your journal on a new phone, and iPhone.

The full order is in [the plans](docs/plans/README.md).

## Run it

You need [Docker](https://docs.docker.com/get-started/get-docker/) and [Node](https://nodejs.org).
You do **not** need a Sarvam key: on your laptop, a free, pretend Sarvam gives ready-made answers.

```bash
git clone https://github.com/vtbossss/blurt.git
cd blurt
make doctor   # checks your laptop has what it needs
make setup    # installs everything
make dev      # starts the backend and the app
```

Want the real voices? Run `make config` to add your Sarvam key, then `make api-real`. It uses your
credits. The key stays on your laptop.

`make check` runs every style, type and test check, the same as GitHub.

New here? [Getting started](docs/getting-started.md) explains every step, or
[your AI can do it for you](docs/ask-your-ai.md). `make help` lists every command.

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
