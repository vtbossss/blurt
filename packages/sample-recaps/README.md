# Sample recaps (`packages/sample-recaps`)

The recaps of the sample book, in the 11 languages of the app, with their sound. The app plays them
to people who are new, or who do not want to speak. They need no internet and no backend.

- `recaps.json` has one recap for each language: the `text` to show, and its `seconds`. If `seconds` is `null`, there is no sound for it yet.
- The sound is in a file with the same name, such as `hi-IN.mp3`.

`sherlock/` has the same for the next sample book, The Adventures of Sherlock Holmes. It has no sound yet.

They talk like a real recap, and come from what the reader says about the sample book in the app
(`sample` in `apps/client/src/locales`). The backend keeps its own copy of those texts, in
`services/api/scripts/sample_book.json`. Change both together.

## The words

Write the way a friend talks, not like a book. Keep the English words people really use, in English
letters, such as "school में kettle की spelling". Keep sentences short, because the voice sounds
more natural that way.

## Fixing one

Both commands use Sarvam credits, so they ask first.

1. Correct the `text` in `recaps.json` by hand. Sarvam can also write a new one, for a few paise,
   but its words needed a lot of fixing:

   ```bash
   make api-sample-words language=ta-IN
   ```

2. Speak it again, for about 80 paise:

   ```bash
   make api-sample-sound language=ta-IN
   ```

Without a language, they only make what is missing.
