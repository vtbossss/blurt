# App (`apps/client`)

The Expo app in TypeScript. One codebase for Android, iOS and web. Built for the web in
landscape first.

```text
client/
├── assets/                  Icons. The drawings behind them are in assets/logo
├── public/                  The web page around the app, and the link preview picture
└── src/
    ├── app/                 Screens and navigation only
    │   └── (tabs)/          The four screens in the menu
    ├── components/          Pieces shared by two or more features
    ├── features/
    │   ├── reading-session/ Pick a book, and the sessions inside it
    │   ├── journal/         Record, see and correct saved notes
    │   ├── recap/           Play "previously in your book"
    │   ├── circle/          Friends, reading together, and shared thoughts
    │   ├── profile/         The You screen: name, pinned phrases, moods
    │   ├── settings/        Its list of parts, and what each part holds
    │   └── sharing/         Sharing cards, only if there is time
    ├── locales/             Every text in the app, one file for each language
    ├── testing/             Helpers for tests
    └── lib/                 General helpers
        ├── api/             Every call to the backend
        ├── i18n/            Which language the app shows
        └── theme/           Colours, sizes and fonts
```

## Rules

- Call the backend only through `packages/api-client`, from `src/lib/api`.
- Keep screens thin. Logic goes in its feature folder.
- Do not import one feature from another.
- Never put a secret here. Everything in the app can be read by its users.
- Show text with `components/Text`. It picks the right font for each script.
- Never write words in a screen. Put them in `src/locales` and show them with `t('...')`.
- Take colours from `useTheme()`. Never write a colour in a screen.
- The silk (`Silk`) always means voice. Do not use it for anything else. The soft light
  (`Radiance`) is for the reader's own page.

## Setup

Run these from the top folder. New here? Start with
[Getting started](../../docs/getting-started.md).

| Command | What it does |
|---|---|
| `make app-setup` | Install what the app needs, once |
| `make app-web` | Start the web app |
| `make app-android` | Open the app on an Android phone or emulator |
| `make app-check` | Style, types and tests |
| `make app-fix` | Fix style |
| `make app-build-web WEB_URL=https://...` | Build the web app into `apps/client/dist` |
| `make app-build-android` | Build `blurt.apk` into `apps/client/dist`. Needs Android Studio |

## The Android app file

GitHub builds it, so nobody needs Android Studio: open **Actions**, then **Android**, pick a
run, and download `blurt-android`. It runs when the app's settings change, and after each
merge to `main`. To start one by hand, use **Run workflow**.

- It uses the live backend. To use another one, set `EXPO_PUBLIC_API_URL` under **Settings**,
  **Secrets and variables**, **Actions**, **Variables**. It is not a secret.
- It is signed with a test key. It installs on any phone, but not from the Play Store.

## How to

- **Change the look:** edit `src/lib/theme/themes.ts`. Every screen follows it.
- **Change a text:** edit it in `src/locales`, in every language. The part in `{{ }}` is filled
  in by the app, so keep it as it is.
- **Add a text:** add its key to `en.json` and to every other file there, then use
  `const { t } = useTranslation()` from `@/lib/i18n`. The tests name any language that misses it.
- **Add a language:** add its file to `src/locales`, and one line in
  `src/lib/i18n/languages.ts` and in `src/lib/i18n/index.ts`. A new script also needs a font in
  `src/lib/theme`.
- **Add a screen:** add a file in `src/app`. Its name is its address.
- **Add an icon:** add its path to `src/components/Icon.tsx`.
- **Change how a recap plays:** `usePlayback.ts` in `src/features/recap` holds the player, and
  `src/lib/sounds.ts` gets the sound with the reader's token. A browser needs its own way, in
  `sounds.web.ts`.
- **Change the ready recap of the sample book:** it is in `packages/sample-recaps`, with its own
  README. The app picks the one in its own language, in `src/lib/api/sampleRecaps.ts`.
- **Change what is in the journal:** go through `src/lib/journal.ts`. It calls the backend and
  updates the copy on the device, which the screens show.
- **Save something on the device:** use `persisted` from `src/lib/persisted.ts`. "Delete my data"
  then removes it too.
- **Change how recording or sending works:** edit `recorderMachine.ts` or `createOutbox.ts`,
  then run `make app-test`. Those tests try every order of taps, answers and failures. When
  one breaks a rule, they print the steps that lead there.
- **Change the corners:** edit `radius` in `src/lib/theme/sizes.ts`.
