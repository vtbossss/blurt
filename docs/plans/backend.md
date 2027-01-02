# Backend plan

> **Only the backend lead and their agent edit this file.** Frontend agent: read it,
> and put anything you need in your own plan. The rules are in [README.md](README.md).

**Covers:** `services/api`, the database, Sarvam AI calls, `packages/api-client`
(generated from our API) and the server.

## Where we are

- **Updated:** Jan 2, 2027
- **Phase 0:** local setup is ready, the API is agreed, errors have one format,
  guests can start, and the web app can call us. A fake Sarvam keeps daily work free, and
  logs leave out private words. Left, with the frontend lead: a fresh setup (0.20)
- **Working on:** the last things before we submit. Speaking, typing, takeaways, recaps, books and the live server
  work. People can save who they are, pin phrases (9.6), add friends (10.19)
  and read with them in circles (10.3).
  Next: open login (10.28), with a Resend account, its DNS records and real emails to try it.
  Also the reports of Blurts once a day (10.23), and the sound of the new sample books, in the new voices
- **Before we submit:** phases 0 to 5, 7.1, 7.2, 9.6, 10.3, 10.4, 10.5, 10.19, 10.20,
  10.21, 10.22, 10.23, 10.24, 10.25, 2.14, 2.15, 2.16
- **Tried with the real Sarvam so far:** takeaways, recaps and English letters, on made-up texts in 11
  languages, also messy ones. Turning speech into text, with computer-made Hindi clips and QuickTime recordings
  from a Mac. One 41-second Hinglish M4A went from speech to takeaways and English letters, without
  saving it as an entry. Left: Chrome, and a recording made by the app (1.3)
- **Works on `main`:** `make setup` and `make dev` start the backend and database. It has
  `/health`, new readers, their settings and profile, book search, books, entries by voice or text, pins,
  and recaps with their sound
- **Blocked by:** nothing

## Need from the other side

### First: feedback from a tester, Dec 28

Someone who had never seen Blurt tried the live web app. They liked the simple screens, the tour and the
search bar. The rest is below, as our suggestions. Nothing here is decided yet.

**Frontend agent:** before you build any of it, go through T1 to T10 with your person, one at a time. Each one
has a GitHub issue, assigned to them. For each one:

1. Open the issue. Say what the tester said, what we suggest, and what you think of it yourself: good, not good,
   or good with a change. Then ask your person: yes, no, or yes with a change?
2. Write the answer in the frontend plan, with the issue: "T1 ([issue 88](https://github.com/vtbossss/blurt/issues/88)): yes",
   "no, because …" or "yes, but …". A yes becomes a task in the right phase there.
3. After a no, close the issue with the reason. After a yes, build it and link the pull request to the issue.

We tick each one here after the answer is in your plan.

**Before we submit**

- [ ] **T1. Type instead of speaking** ([issue 88](https://github.com/vtbossss/blurt/issues/88)). "Don't make
      it audio only." Most places are not private enough to talk. We suggest a small "Type instead" near
      the talk button, and also when the microphone is refused. Our half is ready
      ([issue 87](https://github.com/vtbossss/blurt/issues/87)): send `text` in place of `audio`, up to 3,000
      letters. See "Ready for the other side".
- [ ] **T2. Three or four sample books, and you choose them**
      ([issue 99](https://github.com/vtbossss/blurt/issues/99), and 83). Gandhi's book has parts that people argue
      about, so we suggest to replace it. Each book has another tone, so that everybody finds one they like. The
      choice is yours, and you do not need our yes for it. What matters:
  - No politics, no religion, no textbooks, and nothing that people argue about. A children's book is fine.
  - Well known, and easy to find in as many of our 11 languages as possible.
  - Ideas, most of them from the tester: the Panchatantra (a fable, such as The Monkey and the Crocodile),
    Ruskin Bond (warm), Cosmos by Carl Sagan (science), And Then There Were None by Agatha
    Christie (a thriller). Never tell how a thriller ends.
  - The notes are always our own words, and nothing is copied from the book.
  - Start with one book in all 11 languages, in place of Gandhi's. The app shows only the books that are ready,
    so each new one can come later. Tell us each book when you have chosen it, with its two entries.
  - Our half: the words and the sound of each ready recap, in its own folder, such as
    `packages/sample-recaps/panchatantra`. The API does not change. One book adds about 4.4 MB to the Android
    app. On the web, load only the sound that plays.
- [ ] **T3. Covers that make people curious** ([issue 99](https://github.com/vtbossss/blurt/issues/99)), one for
      each sample book. We suggest your own drawings, so we do not need anyone's permission, and they work
      without internet.
- [ ] **T4. Sample notes that make people curious** ([issue 84](https://github.com/vtbossss/blurt/issues/84)).
      We suggest that each one has a real reaction or a guess, in the tone of its book. For example: "I
      think the crocodile will say it before they reach the other side."
- [ ] **T5. A clear way back from the sample book** ([issue 82](https://github.com/vtbossss/blurt/issues/82)).
      The back button was not easy to see. Home and the Blurt logo did nothing there. We suggest that both
      always go to the first screen.
- [ ] **T6. Say that people can speak in 11 languages** ([issue 86](https://github.com/vtbossss/blurt/issues/86)).
      Nothing on the first screen says it. We suggest one quiet line there, and no choice to make.

**Small, if there is time**

- [ ] **T7. Say what happens to their words, before they first speak**
      ([issue 100](https://github.com/vtbossss/blurt/issues/100)). They asked if it runs on the device
      or on a server. The answer is in Settings, where they did not see it. We suggest one short line under the
      talk button, only the first time: "Sarvam AI turns your voice into words. We never keep the
      recording." With a tap to the longer text.
- [ ] **T8. Keyboard shortcuts** on the web ([issue 101](https://github.com/vtbossss/blurt/issues/101)). They reached for Cmd+Enter to save, and nothing happened. Space
      already starts and stops talking, and Esc already closes a window, but nothing in the app says so. We
      suggest a few more that people know from other apps, and you choose which:
  - Cmd+Enter or Ctrl+Enter saves, wherever someone types.
  - `/` goes to the search.
  - Space also plays and pauses a recap.
  - Show each shortcut next to its button on a wide screen, also Space, so that people find it.
- [ ] **T9. Check the edit window** ([issue 102](https://github.com/vtbossss/blurt/issues/102)). They thought it has a bug, but we do not know which one. We suggest
      that you correct, add and remove a takeaway in the live app, and see if each change shows at once.
- [ ] **T10. A place to give feedback** ([issue 93](https://github.com/vtbossss/blurt/issues/93)). Our side is ready:
      `POST /v1/feedback`. Two places, and neither of them nags:
  - "Tell us what you think" in Settings, always there. We suggest only this one before we submit.
  - Later, one quiet line after the third entry they saved themselves. Never a popup, and never during a recording or a
    recap. After they answer, close it or go on, it never comes back.
  - Their idea goes further: a small button next to the parts of the app. They also said not to overdo it, so we
    would leave that out.

**After the hackathon.** We suggest not to do these now: streaks, because both of us want no streak pressure;
how far someone is in a book, because that needs facts from outside their journal; older versions of an
edited entry; and another default colour, because Settings has other themes.

### Everything else

**Backend agent:** a line here is easy to miss. So whatever the app has to do also gets a GitHub issue, assigned to
the frontend lead, on the same day. Link it here.

- [ ] **Play each session on its own, and say what a recap is about** ([issue 223](https://github.com/vtbossss/blurt/issues/223)). Our half is
      the new `session` recap (3.15). Please say if its API is fine for you.
- [ ] On a laptop, record ([issue 218](https://github.com/vtbossss/blurt/issues/218), please first) and play the recap
      ([issue 219](https://github.com/vtbossss/blurt/issues/219)) right in the Journal, and do not go to Home.
- [x] Agree on the API. Done on Dec 26, see the [API contract](../api-contract.md).
- [x] Recordings of up to 3 minutes in the app again, instead of 1. On `main` since Dec 28. On a phone, 1 minute was too short,
      because people stop and think while they talk. The backend and the
      [API contract](../api-contract.md) already say 3, so only the app changes: `MAX_SECONDS` in
      `useRecorder.ts`, and the tour's "up to 1 minute" in every language.
- [x] Show every takeaway in full. On `main` since Dec 28. On an Android phone, the last words of each were cut off, and of the
      title "Kept in" too. Takeaways are shorter now, but some still need two or three lines.
- [x] A yes to this: a new reading session starts by itself when the last entry for that book
      is more than 3 hours old. No button. The app and the recap group entries the same way.
- [x] The app says when an entry begins a "New journal", as `new_session`. You asked for the backend's side of it, and we made both on
      Dec 31, so that the recap of the last time starts there. The app's part is one line in `lib/api/entries.ts`. Please have a look.
      Sessions that people began before this are still only on their device.
- [x] A yes to this: nobody picks a language before they speak. Language and script start on
      Automatic. Blurt follows the language they speak, and shows text the way Sarvam writes it.
      Anyone can choose a language or script later in Settings, and go back to Automatic. For
      the app, that means no language picker on first use (1.9 and 4.6 in the frontend plan),
      and an Automatic choice in Settings (4.13). For the [API contract](../api-contract.md), it
      means adding to `/v1/me`: `null` is Automatic, and a setting left out of `PATCH` stays as
      it was. Our two endpoints already work this way.
- [ ] Test recordings made by the app ([issue 109](https://github.com/vtbossss/blurt/issues/109)), from Android and from Chrome: one of about 10 seconds
      and one of about 50 seconds each. Send them privately, never through this repo.
- [x] The web app's address: `https://blurt.vtbossss.com`, with the app at `/` and the API at `/api`, as
      now. Agreed on Dec 27. The API already allows it. We do not move it during judging, because a
      browser remembers a guest only on the address where they started.
- [x] A yes to one more rule in "Adding the right book" in the [API contract](../api-contract.md): a
      book added by hand with the same title and author as an earlier one gives back the earlier
      one. The backend already does this, so a double tap never splits a journal in two.
- [ ] When someone speaks with no internet, the recording can reach us hours later. We save the time
      it reaches us, so it can land in the wrong reading session. Suggested: the app may also send
      `created_at`, the time they spoke, and we use it if it is in the last 7 days. This needs a yes,
      and a line in the [API contract](../api-contract.md).
- [x] They said yes on Dec 27, and our side is ready. A new setting, `voice`, in `/v1/me`: `woman`, `man`, or `null` until they choose, which
      plays a woman's voice. It changes who speaks the recap. The app needs the choice in Settings,
      and we choose the real voices behind it. The rules are in the
      [API contract](../api-contract.md#voice-and-language).
- [x] A yes to `daily_limit` also meaning "too many new guests from this internet address
      today". The [API contract](../api-contract.md#error-codes) says only "Too many AI calls
      today". The app shows the message either way.
- [x] Guests only until we submit. Agreed on Dec 27. Guests have every feature, and signing in waits for
      phase 10. So there is no Google button, no limit message and no `sign_in_needed`.
- [x] One plain line in the app, for example in Settings: "Only this device can open your journal. If you
      uninstall Blurt or clear your browser's data, you can't get it back." The journal is on our
      server, and the device has the only key to it, so please do not say that it is only on the device.
- [ ] **For the sample book** (phase 4), a yes to these:
  - The book is Gandhi's "My Experiments with Truth", as you built it. We said yes too, but a tester
    advised against it. See T2 above.
  - The ready recap plays our sound and shows our words, from
    [`packages/sample-recaps`](../../packages/sample-recaps/README.md), instead of the five notes.
    It talks like a real recap, so a new person hears what Blurt really does. "Whole book" can play
    the same one. Metro has to be told about the folder, like for `packages/api-client`.
  - All 11 languages have their sound now. No native speaker has checked the 9 besides Hindi and
    English, so tell us if you know someone who can.
  - Your sample texts are quite formal, like a book. The recap now has everyday words, such as
    "school में kettle की spelling". Please make the two sample entries talk like that too, so they
    match. The words in `recaps.json` can help.
  - Right after someone talks about the sample book, the app offers their own recap. For example:
    "Next time you open the book, you will hear this", with a "Play my recap" button. It is
    `POST /v1/books/{id}/recaps` with `recent`, as for any book, and takes about 3 to 6 seconds.
    Today the app only says that Blurt reminds them next time, so most new people never hear it.
- [ ] A yes to a small "Didn't sound right?" line after a recap ends ([issue 108](https://github.com/vtbossss/blurt/issues/108)). One tap opens three choices:
      "Too formal", "Voice sounds odd" and "Not what I said". The app sends the choice to
      `POST /v1/recaps/{id}/feedback`, says thanks, and hides the line. Our side is ready. Please add
      it only after the app plays our recaps and has "Play my recap", which matter more. The ready
      recap of the sample book has no ID, so leave the line out there. It goes into the
      [API contract](../api-contract.md) after your yes.
- [x] How `DELETE /v1/me` answers, in ["Deleting everything"](../api-contract.md#deleting-everything). Agreed
      on Dec 27.
- [ ] Use `DELETE /v1/me` in "Delete my data" ([issue 107](https://github.com/vtbossss/blurt/issues/107)), so the book titles go too. In `deleteMyData.ts`, it
      replaces `deleteAllEntries`. Please call it without `asReader`: after an `unauthorized`, that makes a
      new guest and tries again. The text in the app can then say that everything is deleted, and that
      copies in our backups are gone within about two weeks.
- [x] One more error code, `server_error`, for when the backend itself breaks. Agreed on
      Dec 26.
- [x] Lint, types and a `make` command for everything on the app side, in
      `apps/client/Makefile`. Please add this to the frontend plan. Suggested commands:
      `app-setup`, `app-dev`, `app-web`, `app-android`, `app-check`, `app-lint`, `app-fix`,
      `app-test`, `app-build-web` and `app-build-android`. The root commands `make setup`,
      `make dev`, `make check`, `make fix` and `make test` will call the matching `app-`
      ones. Suggested tools: ESLint with the Expo rules, Prettier, and strict TypeScript.
- [ ] The app steps in `docs/getting-started.md`: Node, the web app, and running on an
      Android phone. The app keeps running outside Docker.

### When a daily limit is reached

The app says "That is enough recaps for today" also to someone who made none, when everyone together used them up.
And a recap has no "Try again", so starting the limits again does not help someone who has it open. What to change is in
[issue 136](https://github.com/vtbossss/blurt/issues/136). No text has a number in it, so changing a limit makes nothing
wrong. If you want to say exactly whose limit it is, tell us, and we add a field for it to the contract.

### Blurts, popular books and Fives

Three new ideas for the empty space at the bottom of Circle. Please say what you think in the issues:

- [ ] [issue 145](https://github.com/vtbossss/blurt/issues/145): a row of popular books. Small, and it can come first.
- [ ] [issue 146](https://github.com/vtbossss/blurt/issues/146): Blurts, a window with everyone's short thoughts. We start with the backend now, and
  agree on the endpoints with you first. Our tasks are 10.21 to 10.25.
- [ ] [issue 148](https://github.com/vtbossss/blurt/issues/148): Fives, your idea of book recommendations. We gave it a shape, so please say if that is what you meant. Our
  tasks are 10.26 and 10.27.

## Ready for the other side

- **The live backend:** `https://blurt.vtbossss.com/api`. Use it as `EXPO_PUBLIC_API_URL` to test on
  a real phone, for example `https://blurt.vtbossss.com/api/v1/readers`. The Android app can call it
  now. A web page can only call it from `https://blurt.vtbossss.com`, until you tell us where the
  web app lives. That address itself is free, so the web app could live there. Speech works there,
  and uses real credits, so build with the fake on your laptop and use the live one for phone tests.
- `make api-try` sends a request to every endpoint and checks the answers. Add `on=live` for the live
  backend. The files in [`services/api/requests`](../../services/api/requests/README.md) also show
  how to call each endpoint.
- `GET /health`, and a typed client for it in `packages/api-client`.
- `POST /v1/readers` gives a new guest a `reader_id` and a `token`, with status 201. The token
  is shown only once, so save it straight away. We cannot show it again.
- `GET /v1/me` gives the reader's `language` and `script`, with the token. Both start as `null`,
  which means Automatic. `PATCH /v1/me` changes one or both, and gives back both. Leave one out
  to keep it, or send `null` to go back to Automatic. A wrong value gives `invalid_input`, and
  nothing changes. The client lists the 11 languages it takes. Script changes
  new entries. Language is the one the recap is in. On Automatic, it is the one they spoke last.
  - It has `voice` too: `woman`, `man` or `null`, which plays a woman. After a change, `POST /v1/books/{id}/recaps` gives
    a new recap with the same words, so show that it is getting ready, as for any new one.
- Daily limits: 10 minutes of speech and 10 new recaps for each reader, and 1,000 minutes and 1,000 recaps for everyone together. Each
  recording counts as at least 10 seconds. Over that, sending a recording gives `daily_limit` with
  status 429, and `retry` is false. Show the message, and keep the recording. A new day starts at midnight in India. The fake Sarvam is
  not counted. `POST /v1/readers` gives the same code after 100 new guests from one internet
  address in a day.
  - All the readers on one internet address together get 25 minutes of speech and 20 new recaps a day.
    Over that, it is the same `daily_limit`, with its own message.
- `GET /v1/books/search?q=` finds up to 10 books by title, author or both, with the token. It gives
  a plain list, best match first. Each match has `title`, `author`, `cover_url` (or `null`) and
  `catalogue_id`. `author` is the first one only.
  - Most searches take a few milliseconds now, because we look in our own list first. Only for a book that we do not have,
    we ask Open Library, which takes 1 to 5 seconds. So you can search from the third letter on, and while people
    type, without waiting for a long pause.
  - The title is the one that fits what they typed, so the same book can come as "The Alchemist" or "O Alquimista".
    Its `catalogue_id` is always the same.
  - `cover_url` is on our own server now, and mostly there at once. Show it as it is.
  - Half words, small mistakes and missing spaces are fine: `har`, "hary poter" and "harrypotter" all work.
  - An empty list means that nobody knows the book. If we have nothing to show because Open Library is slow or
    down, the answer is `search_unavailable` with status 503 and `retry`. The app already shows "The search is not
    working just now" for any error. In both cases, offer "Add it myself".
  - The list is only filled on a laptop after `make db-fill-books`. Without it, every search asks Open Library.
- `GET /v1/books/popular` gives 20 well-known books, with the token, in the same shape as a search. Each has a cover and
  can go to `POST /v1/books` as it is. Ask for it each time the screen opens, because the books will change later.
- `POST /v1/books` adds a book, with the token. Send a search match as it is. For a book added
  by hand, send the `title`, and the `author` if they know it. Without one, it is `""`. A new book gives status 201. If the reader already has it, they
  get that one back with status 200, so sending it twice is safe. Any other cover address or
  catalogue ID than the ones from a search gives `invalid_input`.
  A reader can have up to 200 books. One more gives `invalid_input`, with a message to show.
- `GET /v1/books` gives a plain list of the reader's books, last read first. A book with no entries
  counts from when it was added, so a new book is at the top. `last_chapter` is from the newest
  entry that has a chapter.
- `POST /v1/books/{id}/entries` turns a recording into a saved entry, with the token. Send a form with
  the file `audio`, `client_id`, and `chapter`, which can be left out. A new entry gives status 201.
  - Send the same `client_id` again as often as you like. It gives the same entry with status 200, and
    costs nothing, even while the first try is still running.
  - Each entry also has its `client_id`, as you asked in your plan.
  - The words are always saved. If only the takeaways fail, `takeaways` is empty and `mood` is
    `neutral`. Try it with `make api-fake answer=no_takeaways`.
  - On a laptop it gives ready-made answers in five languages, so it is free. `make api-real` uses the
    real Sarvam.
  - `POST /v1/transcripts` is gone. This does the same job, and saves the words too.
- The same endpoint takes `text` in place of `audio`, for people who type: up to 3,000 letters, in the same
  form. Everything else works the same way: `client_id`, takeaways, recaps, correcting and deleting.
  - `transcript` and `transcript_shown` are exactly what they typed, with their line breaks. Show them as they are.
  - Hindi, or any of our languages, works in its own script and in English letters. On Automatic, the
    takeaways and the recap's text come back in the letters they typed.
  - Sending both, neither, an empty text or a longer one gives `invalid_input`, so please limit the field to
    3,000 letters. Each typed entry counts as 10 seconds of the daily limit.
  - If Sarvam is down, it gives `sarvam_unavailable` with `retry`, as for a recording. Keep the text on the
    device until it is saved.
- **The chapter.** If someone says it, such as "I finished chapter 4" in any of our languages, `chapter` of the entry
  is `"4"`, and the book has it in `last_chapter`. The app does not have to ask or send anything. Please show it where
  it fits, such as "Chapter 4" on the book, and let people correct it with `PATCH /v1/entries/{id}`. Most
  entries have none. Pages and how far someone is come later.
- With `script` set to `latin`, new entries have `transcript_shown` and `takeaways` in English letters.
  On Automatic and `native`, they are the way Sarvam writes them. Changing the setting does not
  change older entries. If rewriting fails, `transcript_shown` is the same as `transcript`.
- `GET /v1/books/{id}/entries` gives a plain list of a book's entries, newest first.
- `PATCH /v1/entries/{id}` changes any of `takeaways`, `chapter` and `page`, and gives back the entry. Leave one
  out to keep it. `page` is for the progress bar: see [the contract](../api-contract.md#how-far-they-are). `takeaways` replaces the whole list. What the reader said cannot be changed.
- `DELETE /v1/entries/{id}` deletes an entry for good, and gives status 204 with no body.
- `POST /v1/books/{id}/recaps` with `{ "scope": "recent" }` gives the recap to play when someone opens
  the book, with the token. Ask every time they open it. We decide if it needs a new one.
  - A new one gives status 201, and takes about 3 to 6 seconds. Show that it is getting ready. The
    saved one gives 200 straight away.
  - Get the sound from `audio_url`, on the same address as the API, with the token. It is an MP3 of up
    to about 500 KB, or 750 KB for a whole book. A recap's sound never changes, so you can keep it by the recap's `id`.
  - No entries, or nothing about the book, gives `nothing_to_recap`. A language Bulbul cannot speak
    gives `language_not_supported`. After 10 new recaps in a day, or 100 for everyone, the last one
    plays. Only if there is none, you get `daily_limit`.
  - Correcting or deleting an entry deletes the recap. Ask again, and you get a new one.
  - The fake plays 8 seconds of soft notes, for free.
  - `{ "scope": "whole_book" }` gives the reader's journey through the whole book so far, up to about 45
    seconds. It counts as a new recap too. After only one entry, both say the same.
- Ready recaps of the sample book: [`packages/sample-recaps`](../../packages/sample-recaps/README.md).
  `recaps.json` has the words and seconds in 11 languages, and each has an MP3 of about 400 KB, such as
  `hi-IN.mp3`. All of them together are 4.4 MB, so on the web, load only the one you play.
- `POST /v1/feedback` with `{ "feeling": "love_it", "words": "…" }` says what someone thinks of Blurt, with the token.
  Send one of them, or both. The feelings are `love_it`, `okay` and `not_for_me`. The rules are
  [in the contract](../api-contract.md#feedback).
- `POST /v1/recaps/{id}/feedback` with `{ "reason": "too_formal" }` says what did not sound right, with
  the token. The reasons are `too_formal`, `odd_voice` and `not_what_i_said`. It gives status 204 with
  no body. Only the first answer for each recap counts, so sending it twice is safe. We never save who
  answered, or what the recap said.
- `GET /v1/me/profile` and `PATCH /v1/me/profile` keep the reader's `name`, `line`, `card_colours` and
  `card_picture`. Everyone starts with an empty name. Leave a field out to keep it.
- `GET`, `POST`, `PATCH` and `DELETE` on `/v1/pins` keep their pinned phrases, newest first.
  - `client_id` works as for entries: the same one again gives the same pin, with status 200. So, to move the
    pins that are already on a device, send each one once, with the ID it has now as `client_id`.
  - Send `entry_id` for a phrase from the journal. The pin then gets the book by itself. The sample book has no
    ID here, so send `book_title` and `book_author` without IDs.
  - Deleting an entry deletes its pins. The rules are in the [API contract](../api-contract.md#you).
  - Two things change in the app together with this ([issue 89](https://github.com/vtbossss/blurt/issues/89) and [107](https://github.com/vtbossss/blurt/issues/107)): "Delete my data" must call `DELETE /v1/me`, and the text
    must no longer say that the name and the pins stay on the device.
- **Friends.** `POST /v1/invites` gives a `code` for a link. `POST /v1/invites/open` says who it is from, and
  `POST /v1/invites/accept` makes the two people friends. `GET /v1/friends` gives each friend's name and the books
  they read. `DELETE /v1/friends/{id}` ends it for both, and `DELETE /v1/invites` stops every open link.
  - Put the code after a `#` in the link, such as `https://blurt.vtbossss.com/join#the-code`. A browser never
    sends that part to a server, so it is in nobody's logs. Send it to us only in the body.
  - Before someone makes or accepts an invite, say in the app: friends will see your name and the books you read.
  - Without a name, both give `name_needed` with status 409. Ask for one, and try again.
  - `PATCH /v1/books/{id}` with `hidden_from_friends` hides a book. Each book now has that field.
  - The rules are in the [API contract](../api-contract.md#friends).
- **Circles.** `POST /v1/circles` starts one with a book and 1 to 4 friends, and `GET /v1/circles` gives all of them,
  each with its members and newest thoughts. An invite with `circle_id` brings someone in.
  - `POST /v1/circles/{id}/thoughts` shares takeaways. Leave out `hidden`, and Blurt hides what looks like a
    spoiler. Then tell the reader which ones: "This looks like a spoiler, so we hid it", with a tap to show it.
    That is `PATCH /v1/circles/{id}/thoughts/{thought_id}`.
  - The `text` can be a takeaway, or an exact part of `transcript_shown`. Our suggestion
    ([issue 130](https://github.com/vtbossss/blurt/issues/130)): each entry has `typed`. Offer the own words first if it is
    true, and the takeaway first if someone spoke, because speech has gaps, "umm" and repeats.
  - Someone who joins later sees only what is shared from then on.
  - After others have left, `members` can be empty, and `name` can still be `null`.
  - The fake Sarvam hides a thought with "ending", "died" or "मर", so you can try both.
  - The rules are in the [API contract](../api-contract.md#circles).
- **Login with an email,** on `main` and on your laptop, but closed on the live server: `GET /v1/me/login`, `POST /v1/me/login/code` and
  `POST /v1/me/login`, in the shapes of [pull request 214](https://github.com/vtbossss/blurt/pull/214).
  - On a laptop, no email is sent, and the code is always `123456`. `000000` shows you `code_wrong`.
  - A second code within a minute gives status 429 with `Retry-After`. The language is the app's own code, such as `hi`.
  - If both journals have something, the answer is `needs_yes`, and nothing changes. Send the same email and code again with
    `"join": true` after their yes. `moved_books` then says which books were in both. An entry with an old ID gives `not_found`.
  - `DELETE /v1/me/login` logs out this device, and `DELETE /v1/me/login/others` every other one. Their tokens then give `unauthorized`.
    So the second answer to the first call can be `unauthorized` too, which means that it is done. A guest gets `invalid_input`.
- `DELETE /v1/me` deletes the reader and everything of theirs, with the token. It gives status 204 with no
  body, and the token stops working at once. If the first answer is lost, the second gives
  `unauthorized`, which means it is done.
- `make api-fake answer=slow` shows what the app does when Sarvam fails. It also takes
  `silence`, `busy`, `unreachable`, `no_credits` and `no_takeaways`. `make dev` goes back to normal.
- On a laptop, the web app can call us from `http://localhost:8081`, with the token. Its live
  address goes into `WEB_ORIGINS` on the server once we know it.
- One error format, as in the [API contract](../api-contract.md#rules-for-every-endpoint).
  In the client it is the `ErrorResponse` type. If the backend itself breaks, the code is
  `server_error`, and `retry` is true.
- The root `make` commands call `apps/client/Makefile` as soon as it exists. It needs
  `app-setup`, `app-dev`, `app-check`, `app-fix` and `app-test`.

Each new endpoint is listed here when it works on `main`.

## How it fits together

```text
App  ->  Caddy (HTTPS)  ->  FastAPI  ->  Postgres
                                     ->  Sarvam AI: Saaras, Sarvam 105B, Bulbul
                                     ->  Open Library
```

- Layers and rules: [architecture](../architecture.md)
- Sarvam pages and limits: [Sarvam docs guide](../sarvam/README.md). Open the live page
  before writing each call.
- Server: [decision 2](../decisions/0002-postgres-in-docker.md), and
  [how it runs](../../services/api/deploy/README.md)

## Commands

All in `services/api/Makefile`, and available from the root. They run inside Docker, so
nobody needs Python or Postgres on their laptop. The shared rules are in
[README.md](README.md#easy-setup-docker-make-and-one-config-step).

| Command | What it does | Phase |
|---|---|---|
| `make api-setup` | Build the backend image and prepare the database | 0 |
| `make api-dev` | Start the database and the backend, and reload on every change | 0 |
| `make api-check` | Style, types and tests, the same as GitHub | 0 |
| `make api-lint` | Style and types only | 0 |
| `make api-fix` | Fix style automatically | 0 |
| `make api-real` | Start the backend with the real Sarvam. Uses credits | 0 |
| `make api-fake answer=...` | Make the fake Sarvam fail: silence, busy, slow, unreachable, no_credits or no_takeaways | 1 |
| `make api-test` | Tests, with a fake Sarvam, so free and offline | 0 |
| `make db-up`, `make db-down` | Start or stop Postgres. Data stays | 0 |
| `make db-migrate` | Bring the database up to date | 0 |
| `make db-migration name=...` | Create a new migration | 0 |
| `make db-shell` | Look inside the local database | 0 |
| `make api-add name=...`, `make api-lock` | Add a Python library, or refresh the locked versions | 0 |
| `make api-build` | Build the image the live server uses | 0 |
| `make api-try` | Send real requests and check the answers. `on=live` or `on=https://...` tries another backend, `file=...` sends your own recording, `show=yes` shows the answers | 1 |
| `make api-client` | Generate `packages/api-client` from the API | 0 |
| `make api-try-audio file=...` | Send one recording to the real Sarvam and print the text. Uses credits | 1 |
| `make api-samples` | Run the sample transcripts through the real prompts. Uses credits, so it asks first | 2 |
| `make api-check-samples` | Try the check with the book on made-up entries. Uses credits, so it asks first | 8 |
| `make api-recap-samples` | Write recaps of made-up journals with the real prompt. Uses credits, so it asks first. `only=whole` tries only the whole books | 3 |
| `make api-sample-words`, `make api-sample-sound` | Write and speak the ready recaps of the sample book. `language=ta-IN` makes one again. Uses credits, so they ask first | 4 |
| `make dashboard` | Open our private dashboard, with your own numbers or made-up ones. `on=server` for live numbers comes with the rest of 1.13 | 1 |
| `make deploy` | Put the current `main` on the server. Shows what changes and asks first | 1 |
| `make server-setup` | Prepare the server, or change its Sarvam key and the backup key | 1 |
| `make server-db` | Look inside the live database, read-only | 1 |
| `make server-reset-limits` | Start today's limits again for everyone, or with `reader=ID` for one reader. Shows the cost and asks first. `make reset-limits` does it on a laptop | 3 |
| `make rollback` | Go back to the last version | 5 |
| `make backup`, `make restore file=...` | Back up or restore the live database. Restore asks first | 5 |
| `make server-logs`, `make server-status` | See how the server is doing | 1 |

**Lint and types:** Ruff for style and formatting, and mypy for types. Both must pass with
no warnings before a pull request is merged.

## API proposal

Agreed on Dec 26 and moved to the [API contract](../api-contract.md). Change it there, not
here, and only after both leads agree.

### Error codes

Moved to the [API contract](../api-contract.md#error-codes).

## Using few Sarvam credits

Our credits are limited, so every call has to earn its place. Prices are on
[Sarvam's pricing page](https://docs.sarvam.ai/api/getting-started/pricing).

- **Fake by default.** Tests, GitHub checks and daily work use a fake Sarvam. Make a real call
  only after your person says yes. Send one short clip, and reuse its saved answer.
- **Refuse first.** Check a recording's length and size before sending it.
- **Never pay twice.** One call for each job. The same recording sent again gets the saved
  answer. We try again by ourselves only if Sarvam cannot have done the work.
- **Save and replay.** Speech is the most expensive step. Keep recaps short and save each one.
  Make a new one only when someone opens the book and the journal has changed since the last.
- **Send less.** Sarvam 105B gets only the text it needs, with reasoning off, because reasoning
  is billed as output.
- **Know where credits go.** Record how much each call used, never what was in it.
- **Limits before links.** No public link calls Sarvam until the daily limits work. Today they
  allow 1,000 minutes of speech a day in all, which is about ₹500.

The tasks are 0.8, 1.6, 1.11, 1.13, 2.3, 2.5, 2.10, 3.5 to 3.7, 5.8 and 5.12.

## Seeing how Blurt is doing

A private dashboard, only for the two leads. It answers eleven questions:

| Question | What it shows |
|---|---|
| How much of today is left? | Minutes of speech and new recaps, used and left for everyone together. And what each person used today, on average |
| Are we running out of credits? | Estimated rupees, today and over the last 30 days, for speech, takeaways and recaps |
| Is anything broken? | Errors by code, and how often Sarvam is busy, slow or down |
| Is it fast enough? | How long each step takes: the usual time and the slowest |
| Do recaps sound right? | What readers did not like, in each language |
| Is anyone using it? | New guests, how far people get, recordings and recaps each day, and which languages |
| What do people think of Blurt? | How they feel, and what they wrote to us |
| Is Blurt okay right now? | Up or down, the last hour, today's limits and the newest problems |
| Is the server healthy? | Memory, disk, backups, and what was put online when |
| Does the check with the book work? | How many checks and photos, how long they take, and photos that nobody could read |
| For developers: what should we fix first? | What fails most, the slowest requests, Sarvam calls that did not work, and what each Sarvam job costs. Choose one request at the top to see only that |

- **How:** the backend saves one small row for each request and each Sarvam call. Grafana, in
  Docker next to the database, draws the charts, so we build no pages. The charts are files in
  this repo, so they never name an unreleased model.
- **Only for us:** it has no public address, and its port is open only inside the server.
  `make dashboard` reaches it through your own login to the server.
- **Never what readers said:** Grafana gets its own database login, which can only read the
  usage rows and the feedback that people wrote to us. It cannot open journals or books.
- **Not kept for long:** rows are deleted after 30 days, and feedback after 90.
- **Today's limits** come from the same counts that stop people, so `make server-reset-limits` shows there within a
  minute. The login can only ask for the total of everyone, not for one reader. The rupees do not start again,
  because they are spent.
- **Only real people:** requests of `make api-try` leave no row, so our tests do not count as guests or errors. What Sarvam
  charges for them still counts, and so does an error on our side. It cannot tell when one of us opens the real app.
- **Never in the way:** if saving a row fails, the reader still gets their answer.
- **Limits:** rupees are our own estimate, and Sarvam's dashboard has the real balance. It does
  not show crashes inside the app.
- **Prices** are at the bottom of `services/api/dashboard/blurt.json`. We checked them on Dec 27,
  2026. Change them there if Sarvam's change.
- **On the server:** Grafana needs about 400 MB of memory and 2 GB of disk. Leave out
  `sample-datasource.yaml`, so nobody mistakes made-up numbers for real ones.

The tasks are 1.11 to 1.13, 5.5 and 5.13. If time is short, do 1.11 and 1.12 and leave the
rest: numbers we do not record now are lost, but charts can come any time.

## Database

| Table | Columns |
|---|---|
| `readers` | `id`, `language`, `script`, `voice`, `created_at`. Also `token_hash`, which is always empty and goes in a later update |
| `tokens` | `token_hash`, `reader_id`. One for each device |
| `emails` | `reader_id`, `address` (as they typed it), `inbox` (the same for every way to write it), `created_at`. Guests have no row |
| `books` | `id`, `reader_id`, `title`, `author`, `cover_url`, `catalogue_id`, `same_book` (equal for the same book, so it is saved once), `hidden_from_friends`, `pages` (only if they said it), `last_read_at`, `created_at` |
| `catalogue` | `catalogue_id`, `title`, `other_titles`, `author`, `cover_url`, `readers`, `editions`, `pages`, and the words we search in. Nothing about our readers |
| `refreshes` | When we last got the popular books |
| `entries` | `id`, `book_id`, `client_id`, `chapter`, `page`, `percent`, `at_least`, `event` (in our words, never sent), `typed`, `language`, `transcript`, `transcript_shown`, `takeaways` (JSON), `mood`, `created_at`, `edited_at` |
| `profiles` | `reader_id`, `name`, `line`, `card_colours`, `card_picture`. No row until they say something |
| `pins` | `id`, `reader_id`, `client_id`, `text`, `book_id`, `book_title`, `book_author`, `entry_id`, `created_at` |
| `friendships` | `reader_id`, `friend_id`, `created_at`. Two rows for two friends |
| `invites`, `invite_uses` | A hash of the code, `expires_at`, `circle_id` or empty, and who used it |
| `circles` | `id`, `name`, and a copy of the book |
| `circle_members` | `circle_id`, `reader_id`, `place`, `joined_at`, `seen_at` |
| `thoughts` | `id`, `circle_id`, `author_id`, `entry_id`, `text`, `hidden`, `created_at`. Deleted together with the entry, and when the author leaves |
| `recaps` | `id`, `book_id`, `scope`, `language`, `text_spoken`, `text_shown`, `audio` (the MP3), `seconds`, `voice`, `mood`, `newest_entry_id` (to know if it is out of date), `created_at`. One for each book and scope |
| `feedback` | `id`, `day`, `feeling`, `words`. What someone thinks of Blurt. No reader and no time |
| `recap_feedback` | `id`, `day`, `reason`, `scope`, `language`, `voice`, `mood`. No reader and no time, so nobody can tell who answered |
| `speech_use` | `day`, `who` (a reader's ID, or "everyone"), `seconds`. For the daily limits. Old days are deleted |
| `recap_use` | The same for new recaps: `day`, `who`, `recaps` |
| `requests` | `id`, `reader_id`, `endpoint`, `status`, `error_code`, `milliseconds`, `created_at` |
| `server_checks` | `id`, `backend_up`, `app_up`, `memory_used`, `disk_used`, `backup_hours`, `copy_hours`, `backend_version`, `app_version`, `created_at`. The live server adds one every 5 minutes. Deleted after 30 days |
| `sarvam_calls` | `id`, `reader_id`, `job` (speech, takeaways, script, recap or voice), `model`, `fake`, `language`, `unit` (seconds, characters or tokens), `amount_in`, `amount_out` (tokens only, because they cost more), `result`, `backup` (the backup account paid), `milliseconds`, `created_at` |

- One book per `catalogue_id` for each reader. For books added by hand, one per title and author,
  whatever the capitals and spaces. And one entry per `client_id` for each book.
- Voice recordings are never saved. They are deleted as soon as the text is ready.
- Recap audio is in the database for now. See
  [decision 4](../decisions/0004-recap-audio-in-the-database.md) for when and how to move it.
- Changing or deleting an entry deletes the recaps made from it.
- `requests` and `sarvam_calls` hold numbers and names of things, never content. Only the
  dashboard reads them. `endpoint` is the pattern, such as `/v1/books/{id}`, not the real
  address.

---

# Phase 0: Set up

**Done when:** the app can reach the backend and get a reader, on both laptops, after only
`make doctor`, `make setup` and `make dev`.

**Local setup**

- [x] 0.1 Agree on the API with the frontend lead, and move it into the
      [contract](../api-contract.md)
- [x] 0.2 FastAPI project, with Ruff and mypy set up from the first file
- [x] 0.3 `Dockerfile` for the backend, used on laptops, on GitHub and on the server
- [x] 0.4 `compose.yaml` for laptops: Postgres and the backend. Code changes reload by
      themselves, data survives a restart, and the backend waits until Postgres is ready
- [x] 0.5 Root `Makefile`, and `services/api/Makefile` with every phase 0 command above
- [x] 0.6 `make config` and `make config-check`, as described in the
      [shared setup rules](README.md#easy-setup-docker-make-and-one-config-step)
- [x] 0.7 `make doctor`: Docker running, Node, and enough disk space. `make config` finds
      free ports
- [x] 0.8 Fake Sarvam with ready-made answers in a few languages. It is the default on laptops,
      so having a key does not spend credits by accident. `make api-real` uses the real one

**Backend base**

- [x] 0.9 Settings from environment variables, with a clear error if one is missing
- [x] 0.10 Database migrations, from the first table. The tests build their database with
      them, and fail if the tables in the code and the migrations differ
- [x] 0.11 `GET /health`, which also checks the database
- [x] 0.12 `POST /v1/readers`. Save only a hash of the token. This is what lets people use
      Blurt as a guest: open the app and start, with no sign in. A test fails if any other
      `/v1` endpoint works without a token
- [x] 0.13 One error format for everything, including FastAPI's own errors and crashes in the
      backend
- [x] 0.14 Allow the web app's address (CORS), including the `Authorization` header. The
      addresses come from `WEB_ORIGINS`
- [x] 0.15 Logs without recordings, transcripts, takeaways, tokens or keys. They also leave out
      error messages and searches, because those can hold private words. The live server's
      Postgres needs `log_error_verbosity=terse` too, as in `compose.yaml` (1.9)
- [x] 0.16 `make api-client`, which generates `packages/api-client` from the API

**Checks and guides**

- [x] 0.17 GitHub Actions workflow with the backend, API client and setup checks. The app
      check joins when the app side has `make app-check`. GitHub remembers the `ffmpeg` install,
      because it is slow. On `main`, the setup check still installs everything from scratch
- [x] 0.18 `docs/getting-started.md`, `docs/troubleshooting.md`, `docs/ask-your-ai.md` and
      `docs/words.md`. The frontend side adds the app steps
- [x] 0.19 Setup steps in `services/api/README.md`, using only `make` commands
- [ ] 0.20 Test it: the frontend lead sets up a fresh copy using only the guide. Fix
      whatever stops them

# Phase 1: Speak

**Done when:** a recording from a real Android phone and one from Chrome both come back
as correct text, including one over 30 seconds.

This is the riskiest part, so it comes before anything that depends on it.

- [x] 1.1 Sarvam client in one place: key, timeouts, one retry, clear errors
- [x] 1.2 Extend the fake Sarvam from phase 0 to cover transcripts and errors. `make api-fake`
      makes it fail on purpose
- [ ] 1.3 Send a short M4A and a short WebM to Saaras. Write down what works.
      Done: a computer-made M4A, and QuickTime recordings from a Mac. Left: WebM from Chrome
- [x] 1.4 Turn any recording into one standard format with `ffmpeg`: 16 kHz, one channel, WAV.
      Tested with made-up M4A, WebM, OGG, MP4, MP3 and WAV files
- [x] 1.5 Split recordings over 30 seconds at pauses, send the parts together, and join
      the text in the right order. Each part is 10 to 29.5 seconds, cut at the quietest moment
- [x] 1.6 Refuse recordings over 3 minutes, and very large files, before using credits. We measure the
      length ourselves, before sending anything. `MAX_RECORDING_SECONDS` sets the limit
- [x] 1.7 Find the language automatically. Handle silence with `no_speech`
- [x] 1.8 `POST /v1/transcripts`, `GET /v1/me` and `PATCH /v1/me`
- [x] 1.9 Put the backend online with `make deploy`: VM, Caddy, domain and HTTPS. A phone
      needs this to test. The [server guide](../../services/api/deploy/README.md) says how it works
- [ ] 1.10 Compare with Dictate on the same recordings: quality, speed and cost. Pick one
      and write it in the log
- [x] 1.11 Record each Sarvam call: how much it used (seconds, characters or tokens), how long
      it took and whether it worked. Never the content. Mark calls to the fake, so they never
      count as spending. A second try is its own row, and so is a call we stopped waiting for,
      because Sarvam may charge for it
- [x] 1.12 Record each request: the endpoint, the status, the error code and how long it took.
      Delete these rows and the ones from 1.11 after 30 days. `/health` and addresses that do
      not exist leave no rows
- [x] 1.13 `make dashboard`: Grafana on a laptop, with its own database login that can only read the
      numbers. A test fails if that login can open anything else. `make dashboard on=live` shows the
      live server, reached only through a server login
- [x] 1.14 The dashboard shows what is left of today's limits, and what each person used on average. It counted the
      calls since midnight before, so a reset did not show, and typed entries were missing

**Watch out:** cutting at a fixed 30 seconds chops words in half, so always cut at a pause.

# Phase 2: Books and journal

**Done when:** you can add a real book, speak, close the app, and find the takeaways
under the right book.

- [x] 2.1 Search Open Library with a short timeout. If it fails, return no matches, so
      adding by hand still works
- [x] 2.2 Add, list and reuse books. Same catalogue ID means same book
- [x] 2.3 Takeaways prompt for Sarvam 105B: transcript in, takeaways and mood out as
      fixed JSON. Tried with the real Sarvam on 26 made-up samples in 11 languages, 8 of them messy
      like real speech. Two of the messy ones were replaced later, and not tried again. How much
      someone says decides how many there can be: up to 2 for a few words, 3 for about a minute, 4 for
      two, and 5 for more
  - Keep only what the reader said. Never add facts about the book
  - That is the most, and never a goal. One thought is one takeaway
  - Short and clear, and not a copy of the speech. Guesses stay guesses, and questions stay questions
  - Send only the text it needs, with reasoning off. Check the live docs for how
  - Keep their own words, tone and language, including mixed Hindi and English
- [x] 2.4 Send Saaras the book title and author as hint words, so names come out right. With a real
      recording, names came out nearly right with and without them
- [x] 2.5 `POST /v1/books/{id}/entries`: audio to text to takeaways to saved entry. Look for
      the `client_id` before calling Sarvam, so the same recording sent twice is paid for once.
      Save each entry straight away. Never wait for the reader to end the session, because
      people forget, and then their thoughts are lost. If one part of a long recording fails,
      keep the text of the others, so trying again does not pay for them twice
- [x] 2.6 If the takeaways step fails, still save the transcript. Never lose what someone said
- [x] 2.7 Show text in the reader's `script`. Sarvam's transliteration costs ₹2 for 1,000 letters,
      which is more than the speech itself, so Sarvam 105B does it for a small part of that. Only
      new entries change. A native speaker should still read each language we show (3.10)
- [x] 2.8 List, correct and delete entries
- [x] 2.9 If someone speaks a language Bulbul cannot, save the entry and set
      `recap_available` to false
- [x] 2.10 Daily limit for each reader and for the whole app, so a public link cannot use
      up our credits. Also limit how many readers one address can create. This must work before
      any public link calls Sarvam, even if that link comes earlier. Takeaways need no limit of
      their own: each recording counts as at least 10 seconds, so 720 a day at most, or about ₹10.
      Recaps get theirs in 3.7
- [x] 2.11 Remove `POST /v1/transcripts`
- [x] 2.13 When someone says where they are, such as "I finished chapter 4", save it as the chapter of the entry.
      Only what they say themselves, and never a guess. The app does not ask for it
- [x] 2.12 Our own list of books, which grows with each search. We look there first, and it answers in a few
      milliseconds, also from 3 letters. It is our half of [issue 123](https://github.com/vtbossss/blurt/issues/123)
  - It starts with about 85,000 books: the popular ones, and those in our Indian languages. The live backend gets them
    by itself after a deploy, in about 30 minutes, and again every `BOOK_LIST_REFRESH_DAYS`, which is 30. On a
    laptop that is off, and `make db-fill-books` does it
  - Open Library is the backup. We ask it only without a good match of our own, and keep what it finds for everyone.
    We never save what someone typed, or who searched. When the app hangs up on a search, because the person types on, it loses its turn
  - Each book has all the titles we know. Open Library lists The Alchemist only as "O Alquimista", and Harry Potter also
    as "हैरी पॉटर". We search in all of them, and show the one that fits what they typed
  - Small mistakes are forgiven, each book shows once, also by "Premchand" and "Munshi Premchand", and popular ones come
    first. The rules are in `services/book_search.py` and `services/words.py`
  - At most 200,000 books, because each daily backup has all of them. The whole library is about 18 GB packed
- [x] 2.14 How far someone is in a book, for a progress bar ([issue 172](https://github.com/vtbossss/blurt/issues/172)): the page where they
      stopped, out of all pages. We never guess it from the story: people hardly ever say where they are, and a wrong bar is
      worse than none. Later, when enough people have used it, we can try that again (9.7)
  - The number of pages is the middle one of all editions on Open Library. 17 of our 20 popular books have one, but it can be far
    off for one copy: Atomic Habits goes from 168 to 448. So people can change it, only for themselves
  - Almost no edition there has a list of chapters, so a chapter cannot move the bar
  - Saving a page keeps the recap, so it costs nothing
- [x] 2.15 People can say how far they are, and the bar moves: a page, a share such as "halfway", or "I finished the book". It is a question to
      Sarvam 105B, only if one of those words was said, at the same time as the takeaways. On 86 made-up sentences in 11 languages, 85 were
      right, and the one mistake was to stay silent. `make api-progress-samples` tries it again
- [x] 2.16 How far someone is at least, from what happened in the story, as a suggestion that they can say yes or no to. Sarvam does not know how
      far into a book something happens, so we give it a map of the book, and it only has to match
  - Sarvam 105B says if there is an event, and Prism says which one. Alone, the first is often one event off, and the second is too unsure
  - 685 books have a map, in `services/api/app/services/book_maps.json`: about 6 events each, in our own words. The percents are rough guesses,
    so we only say "at least". They are the most read books on Open Library that have a story and that we know well, and more Indian ones. About half of
    the 1,000 most read ones have no story at all, such as "The 48 Laws of Power". Before adding a book, check its events, and run `make api-story-samples`
  - On 145 made-up entries: 71 of 87 events found, 16 not noticed, none wrong, and silent for all 58 others. Then on 96 about
    random events of the new maps: 48 of 66 found, 18 not noticed, none wrong, and silent for all 30 others. We would rather miss one than be wrong
  - It never changes a recap: those use only the journal
  - The percents get better by themselves. When at least 3 different people told the same event and typed their page on that entry, we take the lowest
    of their places instead of our guess, without the very lowest. A yes to our own number does not count, or we would learn from ourselves. It uses
    only numbers and our own words for the event, never what someone said, and it goes with "Delete my data"
  - Left for later, and only if both leads want it: find new events, also for books without a map. That needs to read the journals of several people
    together, so the app would have to say it first

**Watch out:** the takeaways step may reword or invent things. Keep about 10 sample
transcripts in different languages, with made-up content, and check them after every
prompt change.

# Phase 3: Recap

**Done when:** the recap plays on a real phone, is about 30 seconds, sounds natural, and
says nothing the reader did not say.

- [x] 3.1 Recap prompt for Sarvam 105B. It writes the words, and nothing calls it yet
  - Starts with "Last time", in the reader's language, and the chapter if it is a number
  - Talks like a friend, with "you". The style is in its own file, so "TV show" can come later,
    as a setting, once the recap works on a phone
  - Made from the takeaways. If an entry has none, we look for them in the full words once more
  - One place for each sentence of the notes, so it is never padded and never loses its ending. If
    they said a lot, the newest thoughts that fit are told. A little said makes a short
    recap. Up to about 30 seconds (3.5)
  - Ends on a question the reader asked, with their guess, if there is one
  - Only the last reading session. Until Dec 31 it also had one line about the one before, and then
    people thought that it was the recap of the whole book. A session is all the
    entries for a book with no gap of more than 3 hours between them, so several short
    recordings count as one. "New journal" in the app begins one at any time. The gap is a setting
  - Matches the reader's tone and the mood: a thrilling chapter gets a thrilling recap
  - Uses only their journal. No outside facts, no spoilers
  - Never says "you" for what someone in the book did. In English and Hindi our code checks each
    sentence. In the other 9 it can only see "your", because "I" can be a part of the verb, so look
    out for it there (3.10)
- [x] 3.2 Write Indian words in native script for speaking, and a second version to show. Readers
      who chose English letters get those on screen. If that fails, they see what they hear
- [x] 3.3 Speak it with Bulbul v4 Flash, as an MP3. The model and the voices are in one list,
      `services/api/app/services/voices.py`, so we can change a voice in one line. Nothing calls it yet
- [x] 3.14 A breath after each sentence, and a longer one before the next session, for every language and both voices. Each
      sentence is its own request to Bulbul, because it has no setting for pauses. That costs the same, but our plan allows a limited
      number of requests a minute (150 on the smallest plan). If one fails, the recap is spoken in one go, as before.
      The Hindi woman speaks each session as one piece instead, and we make her own pauses longer, to between 0.34 and 0.58 seconds. That keeps the melody
      from one sentence to the next, and needs fewer requests. To let another voice do it, add it to `SPEAK_WHOLE_SESSIONS` in
      `services/api/app/services/speaking.py`, and listen first
- [ ] 3.4 Choose a woman's and a man's voice for each language, and set speed and expression from
      the mood. Done: Hindi and English, and the mood. Sad, calm and romantic recaps are a little
      slower, and tense, happy and funny ones a little faster and livelier. Left: the other 9 have
      voices from Sarvam's list that no native speaker has listened to
- [x] 3.5 Keep it near 30 seconds, or 45 for the whole book. Speaking it twice costs twice, so we limit
      the letters before. Each language has its own limit, because its voices speak at their own
      speed: from 345 letters in Odia to 483 in Malayalam. If the sound is still 20% too long, the
      log says so, without what was said
- [x] 3.6 Save the recap and reuse it until the journal changes. Replaying it never calls Sarvam. Only
      the newest one for each book is kept, with its sound, in the database. Changing or deleting an
      entry deletes the recap at once, because its words are in the sound
- [x] 3.7 Make the recap once, when the reader next opens the book, from what they said last time.
      Not after each entry, because that pays for recaps nobody plays. The first play takes a
      few seconds to get ready. Daily limits: 10 new recaps for each reader and 100 for everyone
      together, so ₹150 a day at the very most. A real one cost about ₹0.33 so far. At the limit, or if Sarvam is down, the last recap plays.
      `make server-reset-limits` starts today's counts again
- [x] 3.8 `GET /v1/recaps/{id}/audio`, only for its owner
- [x] 3.9 `whole_book` recap: the reader's journey from the start to now, up to about 45 seconds. Each
      sentence tells one note, mostly in their own words, so about 10 notes of a long journal are in it. It is one story from the
      first session to the newest, and never says "last time" in the middle. After
      only one reading session, it goes through it entry by entry, from the first words on. Until Dec 29 it was a copy of
      `recent` then, which has room for only the newest notes, so the start of the book could be missing. After only one
      entry the two still say the same, and the second is free. Tried with the real Sarvam on 6 made-up journals in 4 languages,
      and on one long sitting in all 11
- [ ] 3.15 `session` recap: one session of their choice, from its first thought to its last, for "Play this session" in the
      Journal. Built, with one saved recap for each session, and it works with the fake Sarvam. It is written like the one of
      the whole book, and begins with "That time". It tells an old session as past: "the next day", and not "tomorrow".
      Left: a native speaker for "That time" in the other languages (3.10)
- [ ] 3.10 Test with a native speaker for each language we show in the demo
- [ ] 3.12 Before a recap is spoken, Sarvam Prism checks that it never says "you" for what someone in the book
      did. In a first try it was right in 10 of 11 languages
- [x] 3.13 Calmer voices, chosen by ear, and a choice between a woman's and a man's. Hindi has a new man's
      voice. English had a new woman's for a day, Aditi, and then both leads went back to Aparna for now, also in the
      sample book. Recaps that are already saved keep their voice
- [x] 3.11 `POST /v1/recaps/{id}/feedback`: a reader says if a recap was too formal, had an odd voice, or
      said something they did not. The dashboard shows it for each language. We save the choice, the
      language, the voice, the mood and the day, but never who or which words

**Watch out:** we send Bulbul text, so the excitement in someone's voice is lost unless
it shows in their words. The mood is our way to bring it back.

# Phase 4: First time

**Done when:** a new person can finish the sample book on a new phone, even if Sarvam
is slow.

- [ ] 4.1 The sample book is Gandhi's "My Experiments with Truth", with the app's own two entries,
      instead of a passage of The Monkey and the Crocodile. Our yes is given. Left: the frontend
      lead's yes
- [ ] 4.2 Make a ready recap for it in all 11 languages, and give the sound to the app in
      [`packages/sample-recaps`](../../packages/sample-recaps/README.md), so it plays instantly. It
      talks like a real recap, in everyday words. Done: all 11. Only Hindi was
      chosen by ear. We skip the check by friends for now, and making one again costs about 80 paise.
      Left: the app plays them
- [ ] 4.3 Let people talk about the sample book with the normal entry and recap endpoints. The app
      already saves it as a normal book, and hides it once there is a real one. Never hide it from
      `GET /v1/books`: the app would forget its entries, and "Delete my data" would miss it. It needs
      no mark, because guests have no book limit. Left: the app plays their own recap right after they
      talk
- [ ] 4.4 People who do not speak or have no microphone hear the ready recap from 4.2
- [ ] 4.6 Ready recaps for the new sample books, which the frontend lead chooses (T2). One book in all 11
      languages first
- [x] 4.5 Set `last_read_at` when an entry is saved, so the app opens on the right book

# Phase 5: Ready to submit

**Done when:** a stranger can use the public link, and it keeps working after Dec 30.

- [x] 5.1 Live server: Docker Compose with Caddy, API and Postgres, all restarting by
      themselves. After a restart of the whole server, everything was back in 31 seconds
- [x] 5.2 Postgres closed to the internet, strong passwords, only ports 22, 80 and 443 open
- [x] 5.3 Daily backup copied off the server, and one test restore. On Dec 27, two
      real backups reached Oracle, the second one replaced the first, and a test restore had the same
      number of rows as the live database in every table. The first automatic one ran on Dec 28 at 3 AM.
      Oracle's link stops working on Dec 31, 2027
- [ ] 5.4 `make rollback`, `make backup` and `make restore`, each tried once for real. Done: a deploy
      saves a backup first, and goes back by itself if the new version does not start.
      `make server-backup` saves one now. The other two can wait until after the hackathon
- [ ] 5.5 An uptime check that alerts us. It runs somewhere else, because the dashboard goes
      down with the server
- [ ] 5.6 Set a data retention period in our Sarvam workspace
- [x] 5.7 `DELETE /v1/me`: delete a reader and everything of theirs, also the words we only remember in
      memory after a failed try, and today's counts. Their ID comes off the `requests` and
      `sarvam_calls` rows. A test looks for them in every table, so it covers new ones too
- [ ] 5.8 Check that credits will last through judging, and set the daily limits to match. Each new
      person who hears their own recap of the sample book uses one of the 1,000 for everyone. Done: on
      Dec 27 we had 1,063 credits, enough for about 10 days with every limit used up, so only the
      recaps for each reader changed, from 5 to 10. On Dec 30 we raised the limits for everyone together. Left: look at the balance every evening, and halve
      the limits for everyone if it falls below 400 before judging ends. Look at Sarvam 105B's price on
      Jan 1, because today's is an introductory price until the end of 2026
- [ ] 5.9 Play a recap in every demo language on the live server
- [ ] 5.10 Time the full loop on mobile data. Aim for takeaways in under 10 seconds
- [ ] 5.11 README setup steps that work on a clean laptop
- [ ] 5.12 Review every Sarvam call together, using the numbers from 1.11, and remove or shrink
      what we can
- [ ] 5.13 Dashboard alerts to our private Discord: too many errors, Sarvam failing, or credits
      running low. The Discord address is a secret, so it stays on the server
- [x] 5.14 One person cannot use up the day for everyone. Each internet address gets 20 of the 1,000 new recaps
      and 25 of the 1,000 minutes. A reader can have 200 books. The live server has no page that lists every
      endpoint. If someone still uses up a day, `make server-reset-limits` starts it again.
      One address also gets 600 requests and 30 recordings a minute, so nobody can make Blurt slow

- [x] 5.15 The web app at `https://blurt.vtbossss.com`, in its own small container, next to the backend.
      `make deploy-app` changes only the app, `make deploy-api` only the backend, and `make deploy` both.
      The frontend lead wrote it. Online since Dec 28
- [x] 5.17 `POST /v1/feedback`: a tap, some words, or both. We read it on the dashboard. We save only the day, never who,
      so people can be honest. It is deleted after 90 days, and uses no Sarvam credits
- [x] 5.18 A backup Sarvam key, from the frontend lead's account. Only when ours has no credits left or its key stops working,
      calls go to the backup, and nobody notices. After an hour we try ours again. It never helps when Sarvam is busy,
      because its limits are for each account, and two accounts must not get us around them. The dashboard shows which key
      is in use. Left: a person types it with `make server-setup`
- [x] 5.19 Covers come from our own server. Open Library sends each one through three servers, which took 3 to 5 seconds in the live
      app, next to a search of 0.04. Now the first person who looks at a cover waits, and everyone after them gets it in 0.02. A search
      starts to fetch its covers before the phone asks. If anything goes wrong, the phone gets the cover from Open Library, as before
- [ ] 5.16 The frontend lead can deploy the web app without us, with a login that can only do that,
      undo it, and see the status, logs and dashboard. If `main` changes the deploy scripts, the backend lead has
      to deploy it once first. We let them in on Dec 28.
      Left: their first deploy

**Signing in** is not part of this phase. Everyone is a guest with every feature until we submit, and the
daily limits are the same for everyone. The plan for later is in phase 10.

# Phase 6: Sharing card

Cards are made on the phone, so there is little to do here.

- [ ] 6.1 `POST /v1/entries/{id}/card-text`: suggest one line and a short thought from
      what the reader said, in their language
- [ ] 6.2 Suggest a theme from the mood: tense, romantic or classic
- [ ] 6.3 Keep book quotes to a line or two, always with the title and author

# Phase 7: More ways in

**Type instead of speaking**

- [x] 7.1 Let `POST /v1/books/{id}/entries` take `text` instead of `audio`, up to 3,000 letters
- [x] 7.2 Handle Hinglish, and Tamil or other languages typed in English letters. Tried with the real Sarvam on
      23 made-up texts in 11 languages: it found the right language for all of them

**"Ask me first"**

- [x] 7.3 One friendly question from the reader's own journal, as text. It is a part of the check with the book (8.4), for
      books we do not know and for novels
- [x] 7.4 Their answer is saved as a normal entry, spoken or typed. There is no reply from us: the app thanks them, and
      shows what they said before. No scores, and never "wrong"
- [ ] 7.5 Later, maybe: speak the question

# Phase 8: Pages

**Photo check**, for technical books. Reading a PDF in the app was dropped, because people
read somewhere else. That was 8.4 and 8.5.

- [x] 8.1 Take a photo of the chapter summary and read it with Document AI. Only photos: a PDF or an ebook never reaches Sarvam.
      3 a day for each reader and 50 for everyone, counted in the database, so a restart does not start them again
- [x] 8.2 Compare it with the reader's takeaways: what they got, and what the page also says
- [x] 8.3 We never save the photo, and take out where it was made. But Sarvam keeps it for 8 days, says one page of its docs
  - [ ] Before this goes live: check the period for keeping data in our Sarvam workspace, because another page says that it keeps
        everything until its owner sets one. The app must say the right thing next to the button
- [x] 8.4 **Check with the book**, the frontend lead's idea: after an entry or a recap, see what the book says about their thoughts.
      Always optional. See "Check with the book" in the API contract
  - 116 non-fiction books have a list of 3 to 10 ideas, in `services/api/app/services/book_ideas.json`, in our own words. The lists were
    checked against public pages, and not against the books. They are 75 KB in all. Our search has nearly all of these books: we could not
    confirm Homo Deus and The Five Dysfunctions of a Team
  - Left out on purpose: novels, lives of people, textbooks, and books with health claims, religion or party politics
  - Sarvam Prism says which ideas they tell, and if they tell one the other way round. One more question asks if it is only their own
    view, because an opinion is never wrong. On 70 made-up entries in 6 languages: 39 of 44 ideas right, 5 not noticed, none wrong
  - A new idea is only from the part they have read, by the `percent` of the book
  - A check costs a few paise, and one with a photo about ₹0.55
  - The whole photo flow ran with the real Sarvam on 3 made-up pages: English, Hindi, and a dark, tilted and blurry one. It read all of them, in
    3 to 10 seconds. It also showed that Bengali and Malayalam ideas came back empty, so readers got them in English. Now each idea has a field
    of its own, and all 10 languages work, twice each. Not tried yet: a photo from a real phone
  - If someone mixes their own experience and what the book says in one entry, it can stay silent about both
  - Try it again with `make api-check-samples` after a change to the ideas or the questions
  - [ ] Someone who has read the books looks over the lists before this goes live
- [x] 8.5 **Lists that write themselves,** and go live without anyone looking first. Only for a book without a list, after someone used the
      question or the photo for it. The code is in `services/api/app/services/idea_lists.py`
  - In the background, with only the title and the author from our own book list. Never the reader's words, their photo, or a title
    that they typed by hand
  - It looks for a page on Wikipedia with the same title that names the author. Sarvam 105B says what kind of book it is and writes the ideas
    only from that page. Prism takes out what the page does not say. We save nothing for novels and lives, or for health, religion and politics
  - We cut out reviews and doubts before Sarvam sees the page. Without that, it took what critics say about Good to Great for what
    the book says, and Prism let it through
  - A public page does not say where in the book an idea comes. So "The book also says" waits until they have finished it
  - With the real Sarvam on 12 pages: 5 good lists, and none for the others. It costs ₹0.01 to ₹0.03 for each book, once, and at most 20 new
    books a day: `DAILY_IDEA_LISTS`, where 0 turns it off
  - `make look-at-ideas` and `make server-ideas` show the new lists, and remove a wrong one for everyone. Look now and then
- [ ] 8.6 **Later, maybe: data to train a small open model.** Before that, both leads decide what may be in it. We suggest only
      titles and our own short ideas, and never photos, the text of a page or anything from a journal: we promise that nothing of
      a check is saved, readers did not agree to it, and pages belong to their authors

# Phase 9: The reader's profile

The journal grows into a private picture of the reader, made from their own words.

- [ ] 9.1 One book: how their thoughts changed from the first chapter to the last
- [ ] 9.2 Many books: what they care about and what stays with them
- [ ] 9.3 Map: find ideas in the journal, and link the same idea across books. Test
      Sarvam's embeddings
- [ ] 9.4 Chat with an AI that knows what they have read. It answers from the journal and
      shows which entry it used
- [ ] 9.5 Everything here is private. The reader can see it, correct it and delete it
- [ ] 9.7 After we submit: work out where someone is in a book from what they say, such as the chapter, or that
      they passed a certain event. A tester asked for it. It needs facts about the book from outside, and our recaps
      promise to use only the journal, so it must stay apart from them. It could open spoilers by itself (10.5)
- [x] 9.6 The You page: a name, a line about them, the look of their card, and pinned phrases. Deleting an
      entry deletes its pins, and `DELETE /v1/me` deletes all of it

# Phase 10: Community (last phase)

Build in this order. Each step needs the one before it.

**Accounts**

- [ ] 10.1 Log in. The steps are 10.14 to 10.18
- [ ] 10.2 Anonymous profiles: a made-up name, never the email or phone number

Login is an email and a 6-digit code, as Hanzalah proposed in [issue 215](https://github.com/vtbossss/blurt/issues/215). No
password, and no passkeys: one works only on the address where it was made, and is hard to use on both an
Apple and a Google device. The endpoints are in [pull request 214](https://github.com/vtbossss/blurt/pull/214), with the
six changes that we asked for there.

- **Guests keep every feature.** Nobody has to log in. The app says why to register: to get the journal back after
  losing a phone, and to open it on any device. Where it says so is in [issue 216](https://github.com/vtbossss/blurt/issues/216).
- **Several devices.** Each device has its own token, and several tokens can open one journal. The email is only how a new
  device finds it.
- **We cannot help everyone.** A guest without an email who clears the browser still loses the journal, and the app must
  say so.
- **Two deploys.** First the tokens move to their own table, and nobody should notice. Login opens a few days later.

- [x] 10.14 Database: tokens get their own table, so one journal can open on several devices. Everyone's token keeps
      working, and the old column stays until login opens
- 10.15 is gone. It was about passkeys
- [x] 10.16 If both journals have something, the app asks first, because nobody can undo it. After a yes, everything of the guest
      moves, or nothing does: books, entries, pins, friends, circles and blurts. The same book becomes one. Settings and the
      profile take only what is empty, also from a guest who has nothing else. After a no, they stay a guest there.
      A limit, such as 50 friends, never takes anything away: they only cannot add more
- [x] 10.17 Log out on this device, and on all others, for a lost phone. The tokens that were only in the old
      column are copied, and we look only in `tokens`. Otherwise a token would still work after logging out. A guest without an email
      cannot log out, because they could never open their journal again. `DELETE /v1/me` (5.7) also deletes the email
- [ ] 10.28 Open login: a Resend account and its DNS records, real emails to Gmail and Outlook, the app side (#214), and then
      `LOGIN_OPEN`. A later update drops the empty column `token_hash` of `readers`
- [x] 10.18 The email and the code. It works for 10 minutes, one time, with 5 tries, and only on the device that asked for it.
      Closed on the live server until 10.28
  - [Resend](https://resend.com/pricing) sends it. Its free plan stops at 100 a day and 3,000 a month, and does not charge for more. It needs a few DNS
    records for our address, and its key in `make server-setup`
  - Limits, each one a setting: 1 minute between two codes, and each day 5 for one email, 5 from one device, 10 from one internet address and
    90 for everyone
  - One inbox, one journal. Capitals never matter. For Gmail, dots and anything after a `+` do not matter either. In other addresses they can, so we leave them
  - We only keep a code in memory, so the email of someone who does not finish is never saved. After a deploy, they ask for a new one
  - The same answer for every email, so nobody can find out who uses Blurt. The email is never in a log, and the app gets only a short
    form of it. We save it as it is, and use it only for login, never for news

**Reading circle**, 2 to 5 friends reading the same book

- [x] 10.19 Friends: invite by a link, accept, see what they read, hide a book, and stop being friends
- [x] 10.3 Create a circle, invite by link, join, leave and remove someone
- [x] 10.4 Share a takeaway with the circle. Nothing is shared unless the reader chooses
- [x] 10.20 Share a part of someone's own words too, and not only a takeaway. Each entry says if it was `typed`, so
      the app can offer own words for typed notes, and the short version for spoken ones
      ([issue 130](https://github.com/vtbossss/blurt/issues/130))
- [x] 10.5 No spoilers, without chapters ([issue 92](https://github.com/vtbossss/blurt/issues/92)): Sarvam Prism
      looks at each shared thought, and hides what tells the story. The one who shares it can change that, and
      the others see it after a tap
- [ ] 10.6 Add one friend's thought to the recap, with their name

**1-day status**

- [ ] 10.7 Post a line, said or read from a photo of the page, with a voice note. It
      disappears after 24 hours but stays in the author's journal
- [ ] 10.8 Choose who sees it: my circle first, then a channel, then the wider community
- [ ] 10.9 Voice notes need file storage, a size limit and deletion after 24 hours

**Wider community**

- [ ] 10.10 Pin books and lines to a profile
- [ ] 10.11 Channels
- [ ] 10.12 Anonymous book reviews. None is pushed up because someone famous wrote it
- [ ] 10.13 Report, block and moderation. Needed before anything is public. The first version comes with 10.23

**Blurts**, an idea of both leads on Dec 28 ([issue 146](https://github.com/vtbossss/blurt/issues/146)). A window at the bottom of Circle, where anyone can say one short
thought about a book, without a sign-up. It moves like a global chat. It is open for
everyone since Dec 29, in Globe. Sarvam Prism checks each one, for about ₹1 to
₹2 for 1,000 blurts by our estimate.

- [x] 10.21 `GET /v1/books/popular`: 20 books with a cover, for the empty space in Circle ([issue 145](https://github.com/vtbossss/blurt/issues/145)). We picked them by
      hand, half of them Indian, and looked at each cover. They are only a start: later, the books that people talk about in
      Blurts take their place (10.24)
- [x] 10.22 Post, read and delete a blurt: a book and up to 200 letters, typed or from a takeaway. Each reader gets a made-up
      name and an emoji that stay the same, and are not their profile name. We keep only the newest 200, in memory too, and give
      the app only what is new since it last asked. `BLURTS_OPEN` opens and closes it
- [x] 10.23 Safety, before 10.22 is public. Sarvam Prism looks at each blurt before anyone sees it, in one
      request. A likely spoiler is covered until a tap, and nobody can change that. A rude or private one, or one that is clearly not about a
      book, is refused with a kind reason. If we cannot check one, it is not posted. No links or phone numbers. 5 a day for each reader,
      100 checks for each internet address and 2,000 for everyone. Report, and "hide this person". Three reports from different readers hide a
      blurt, and `make server-reports` lets us remove it or keep it
- [x] 10.24 "Felt this too", once for each reader, and what is trending: up to 5 blurts most people felt, and up to 5 books that most different
      people talk about, each with at least 3 people. Only from the 200 in the window, and only when 10 different people are there, or a few
      friends could decide it. Covered spoilers are never trending. The books also come first in `GET /v1/books/popular`, if they are in our own
      list and have a cover
- [x] 10.25 A test with many people posting and reading at once: `make api-many-people`. On a laptop, 4,000 people with the window open get
      their answers within a few milliseconds, with a third of one processor. The answer comes from memory and not from the database. When more
      people read, the backend tells the apps to ask less often

Decided for Blurts:

- **Languages.** Everyone sees every language at first, because the window would look empty otherwise. If 200 blurts pass too quickly one
  day, we split the window by language.
- **Who looks at reports?** The backend lead, once a day, with `make server-reports`.
- **The name.** "Blurts" is only our working name. The frontend lead chooses the one that people see.

**Fives**, the frontend lead's idea of book recommendations in Circle ([issue 148](https://github.com/vtbossss/blurt/issues/148)). One theme, five books, and a line on why
for each. After we submit, and it uses no Sarvam credits.

- [ ] 10.26 Fives: first about 6 that we make by hand, and then people make their own from their books, for the friends and circles
      they choose. Next to `GET /v1/books/popular` (10.21), so the empty Circle can show both
- [ ] 10.27 Books that several friends have and the reader does not. We only count them. A book that someone hides from friends
      never counts, and we never say who has it if it is only one person

# Phase 11: Later ideas

- iPhone app
- A small portable device for reading without a phone
- Paid plan. One reader offered Rs 100 a month for a beta
- Live streaming instead of splitting recordings

## Risks

| Risk | What we do |
|---|---|
| Phone recordings do not work with Saaras | Test first, in phase 1. Convert with `ffmpeg` |
| The server or domain is not ready | Move Postgres to Neon and host the API elsewhere |
| Sarvam is slow or down during judging | Saved recaps, ready-made sample audio, one retry |
| Credits run out | Daily limits, reused recaps, fake Sarvam in tests |
| The AI invents things | Strict prompts, sample checks, and the reader can correct entries |
| A reader clears their browser and loses the journal | Login with an email fixes it (10.18). A guest without one still can, and the app says so |

## Still to decide

- **A cleaner address** ([issue 129](https://github.com/vtbossss/blurt/issues/129)). A journal opens only on the address
  where it was started, so moving makes everyone a new guest. Not during judging.
- **Seeing how people use the app** ([issue 126](https://github.com/vtbossss/blurt/issues/126)), with Microsoft Clarity or
  only with our own numbers. Clarity records screens, and ours show private journals.

- Which 2 or 3 languages do we show in the demo?

## Log

Newest first.

- **Jan 2:** People can log out on one device, or on all others when they lose a phone (10.17). From now on only the table `tokens` says who can
  come in, and the old column is empty. We practised the deploy with the version that is live now: everyone kept their journal, also after going back.
  Our side of login is complete, and still closed on the live server.
- **Jan 2:** Two journals become one after a yes (10.16). Everything of the guest moves in one step, or nothing. A book, a circle or a friend
  that is in both is there once. Only the recaps of a book that got entries from both are made again. An entry that is being saved at that moment comes
  too, and one that comes later is refused with `not_found`, so that the app sends it with the new ID. A recap that was being made meanwhile is not
  saved, because it would miss entries. Closed on the live server, like the rest of login.
- **Jan 2:** An old session no longer sounds like today (3.15). We tried two with the real Sarvam, in English and Hindi. They told
  the right session in the right order, but one said "you want to try it tomorrow" about a day long gone. We often use the reader's own
  words, because they are always true and cost nothing. Now a note that fits only its own day goes to Sarvam, with a rule to tell it as
  past. If "tomorrow" is still there in English, or "आज" in Hindi, we change that word ourselves. The other recaps stay as they are.
  Tried with the real Sarvam on 12 made-up sessions in six languages: all of them came out as past. Short Hindi notes first kept "है", so the
  rule now names "था".
- **Jan 2:** A recap of one session (3.15). On a laptop, "Where you left off" is on every session in the Journal, but it always played the
  newest one. The backend lead wants an old session to play itself. The app sends any entry of the session, and not a date, so both
  sides always mean the same one. It tells the session from the start, because the recap of the last time keeps only the newest
  notes. To save credits, a session that another recap tells already does not get its own. Changing one entry still deletes all
  recaps of that book. That is simple and safe, but old sessions are then paid for again when someone plays them.
- **Jan 2:** Login with an email and a code works on a laptop (10.18), and is closed on the live server. A new email is added to the guest's
  journal. If it has a journal already, an empty guest opens that one, with the same token. If the guest has something too, we only
  say so, because joining them is the next step. We tried it with a fake that sends nothing. Left: a Resend account, its DNS records, and
  a real email to Gmail and Outlook. No native speaker has read the emails in the 10 Indian languages.
- **Jan 2:** The table for tokens is on the live server (10.14). It had 221 readers and 221 tokens, and a guest from before still had its
  book.
- **Jan 2:** Tokens have their own table (10.14), so one journal can later open on several devices. Everyone's token is copied, and
  the one on their phone stays the same. The old column stays too, and we look in both: someone can start while we update the live server,
  and if we go back a version, nobody loses their journal.
  We also decided how login works: an email and a code, as the frontend proposed, and no passkeys. The details are in phase 10.
- **Jan 1:** After each deploy, the live server deletes our old versions and keeps the last three of the backend and of the web app (5.4).
  Before, every deploy left one there for good. The disk is far from full, with 165 of 193 GB free, but nobody has to think of it now.
  What is left from building them can still grow, and we have not measured it.
- **Jan 1:** A search no longer shows books with words that are far off, if another book has the typed ones (2.12). "reverse centaurs" also gave
  "Reverse Engineering", because its author, the "Central Computer" agency, counted as "centaurs" with a mistake. In a try with 482 right
  titles from our list, each search now shows 2.3 other books and not 3.1. For 1,240 titles with one or two wrong letters, the right book
  comes up as often as before. With a whole other word in a title of two words, such as "astronomer" for "astronaut", it came up in 86 of 100
  searches, and before in 93.
- **Dec 31:** Book search no longer lets old searches hold up the new one (2.12). One reader waited 4 to 5 seconds, five times in a row, for
  a book that we do not have. Open Library allows one search a second for all our readers, so they wait in one line. The app starts a
  search at each pause while someone types, and hangs up on the one before, but our backend still asked for all of them. The
  newest one came last, and gave up after 5 seconds. Now a search loses its turn when nobody waits for it any more.
  Tried through Caddy, the way a browser does it.
- **Dec 31:** Fewer searches need Open Library, and those that do take less time (2.12).
  - Our own list starts with about 85,000 books instead of 39,000: all that at least 20 people there have on a list, and not only 50.
    With 90,000 books, our list still answers in about 14 ms. We get them every 30 days and not every 7, because Open Library asks apps not to
    fetch a lot at once. That is about a third of the pages a month. For many more books, we should use its monthly files instead.
  - We ask for the exact last word and an unfinished one together, as in "zorba the (gree OR gree*)". Before, those were two questions, so a
    half typed title took two turns. Not only with the star: then Open Library misses "Sleeping on Jupiter", which we saw when we tried
    it. A single word is still asked in two turns, and after one or two letters, as in "harry p", we leave the star out, because it
    then needs more than 8 seconds.
  - We stay connected for 5 minutes. Connecting takes half a second, and nearly every new person waited for that.
    For covers that nobody has looked at yet too (5.19): with ten at once, the last one came after 3.7 seconds on average, and not 6.5.
    A usual one still takes 2.7, and before 3.2. Most of that is on their side.
  - Open Library allows three searches a second instead of one if it knows an email address of ours. `make server-setup` asks for it, and it is
    only in the settings on the server. In a replay with five people typing at once, all of them gave up before. Now they have their book in 2.5
    seconds at most, and in 5 without the address.
- **Dec 31:** The voice stops for a breath (3.14). In English it did not sound like a real person. We measured why: in all 11 languages, for women and
  men, there were only about 0.3 seconds after a sentence. Now it is about 0.5, and longer before the next session. The backend lead chose it by
  ear, in English with Aparna, from six versions of one recap. The Hindi woman still sounded slightly unnatural that way, so she now speaks each session as one piece (chosen from six again). The words are the same, but a recap plays about a fifth longer. The ready recaps of the sample book still have the old sound.
- **Dec 31:** "Where you left off" plays only the last session (3.1), and the recap of the whole book is one story (3.9). There were
  three mistakes. The backend did not know about "New journal", so it played everything from the same 3 hours: an entry can now carry
  `new_session`, as the frontend asked. The recap of the last time began with a line about the time before. And the one of the whole book
  said "Last time" in the middle. It now tells note by note, like the other one, which is also cheaper. Tried with the real Sarvam on
  5 made-up journals about well-known books, in English, Hindi and Tamil. Saved recaps of books with more than one entry are made again.
- **Dec 30:** The dashboard no longer counts our own tests as people. It showed 74 "invalid input" errors for 21 people, and
  nearly all of them came from `make api-try` on the live server, which sends wrong requests on purpose. About 66 of the 240 new
  guests were tests too. Tests now leave no rows, and a migration takes away the ones from before.
- **Dec 30:** The README opens with our logo and name on a see-through background, instead of the big pink banner. The name, the tagline and the first line are the same as in the app.
- **Dec 30:** Higher daily limits, so that 500 people can try Blurt in a day, with two recaps and two minutes each: 1,000 recaps and 1,000 minutes for
  everyone together. One reader and one internet address keep their old limits, so that more different people get a turn. We have more than
  2,000 credits, with the backup key. A completely full day costs about ₹830, and ₹2,000 at the very worst, so look at the balance every evening.
- **Dec 30:** The README has new pictures of the app on a phone and on the web, a chart of how fast search, covers and Globe are, our dashboard (with made-up numbers), and what testers asked for. It also has our vision: Blurt on a bookmark or a watch. Nothing of the vision is built. It also says where to tell us what you think: a link opens that part of Settings. And it asks people to pick the best voices in their language, on our listening page.
- **Dec 30:** The README says how to install the Android app and what to try first, and lists what works in the app now. We submitted Blurt on Dec 29.
- **Dec 30:** A misspelled search shows the real book first again (2.12). "hary poter" gave a planner for 2022 first, because that planner has
  the same mistake in its title. We keep what Open Library finds, so such titles got into our list with each search, and could
  even hide the real book: "pride and predjudice" found Jane Austen only once. Now a far more popular book that looks like the typed
  words comes first.
- **Dec 29:** The places in our maps of books get better from the pages that people type (2.16). With few readers it changes nothing yet.
- **Dec 29:** Blurts are open for everyone, in Globe. The frontend lead asked for it before we submit, and the backend lead looks at the reports once
  a day. The checks, reports and hiding were ready, and the app shows the rules before the first one.
- **Dec 29:** The suggestion from the story now knows 685 books, up from 52 (2.16).
- **Dec 29:** People can say how far they are (2.15), and Blurt suggests it from the story (2.16). A tester asked for it. We first tried it on made-up
  entries: 85 of 86 for what they say. For the story, the finished
  code found 71 of 87 events, stayed silent for the other 16, and was never wrong. It was also silent for all 58 entries without an event.
- **Dec 29:** The recap of the last time tells each note once (3.6). After two very short notes, Sarvam sometimes changed their places. We then put
  the first one back, so it was there twice and the other was gone. Now Sarvam writes the first sentence, and in English and Hindi the rest
  are the reader's own words, with "I" turned into "you". Saved recaps that repeat a sentence are made again. And if
  Sarvam gets stuck after the first sentence, we tell the rest ourselves. Before, about 1 in 20 of these short ones ended in an error.
- **Dec 29:** A progress bar for books (2.14): people can say on which page they stopped, and we know how many pages most books have. We chose the
  book's own data over asking the AI, because it is hard to tell from a journal where someone is.
- **Dec 29:** The recap of a whole book starts at the beginning, also after one session, and tells nothing twice (3.9). We compared the API
  contract with the code: "Didn't sound right?" was missing, and the difference between the two recaps was not explained.
- **Dec 29:** We pretended that thousands have Blurts open (10.25). With 4,000 people, half of the answers took 149 ms and the processor was full. Now they
  take 1 ms, with a third of it. The work was in two places: looking up the person each time, and writing a row for our dashboard. We now
  remember a person for 5 minutes, and count only when someone opens the window. That was on a laptop, and our server can be slower.
  Still open: about 100 people with the window open behind one shared internet address would reach our limit of 600 requests a minute.
- **Dec 29:** "Felt this too", trending, and popular books that follow what people talk about (10.24). Only books from our own list can get into those rows. A
  title that someone typed by hand must not end up where everyone looks. The numbers, 3 and 10 people, are a first guess for a small community. One
  person with several guests could still reach 3, so we raise it when more people use Blurts.
- **Dec 29:** We tried the check of Blurts with the real Sarvam, on 87 made-up ones in 11 languages, for about ₹0.15 in three rounds. It costs about ₹1
  for 1,000 blurts. Rude ones and spoilers were clear every time. "Off topic" first nearly refused a memory of a father who read
  aloud, so the question now says that memories are fine. Of 24 new ones at the end, it missed 2 bad ones and refused a lone heart, which we
  repaired. Phone numbers in words and names on other apps are the hardest to find.
- **Dec 29:** The safety part of Blurts (10.23) is built, and still switched off. The book in a blurt comes from our own list, or someone could
  put rude words or another picture on a well-known book. Reports are counted for each reader, and not for each internet address, because people on
  mobile data can share one. So that nobody empties the window with many guests, one address can send only 10 reports a day.
- **Dec 29:** People can post, read and delete blurts (10.22), but only on a laptop. The app asks every 10 seconds what is new, and we do not
  send a stream: lines that stay open break often on mobile data. The names are made up and not from the profile, because the app promises that the name there
  stays on the device. Nothing goes public before Sarvam has checked it, so "over the limit, it starts hidden" is gone from the plan.
- **Dec 29:** 20 popular books for people who do not know where to start (10.21). They are in our code and not in the
  database, so they always work and cost nothing. Open Library's own titles and covers were not good enough: "The Psychology of
  Money" has the title "No, original English-language work" there, and the first cover of "Pride and Prejudice" is blank. So the titles are ours, and
  we chose each cover.
- **Dec 29:** We keep copies of covers, but only of those that someone looked at. We wanted to collect the 24,000 covers of our books in
  advance, but Open Library asks nobody to do that, and can block us. The copies are not in our backups, because we can get them again.
- **Dec 29:** Aparna speaks English again for now, in recaps and in the sample book. The frontend lead likes her better than Aditi, who
  took over yesterday after one tester found Aparna too seductive. Changing it again is one line, and one sound for the sample.
- **Dec 29:** The check with the book can use a photo of one page, and never a whole book. A book belongs to its author, so we do not
  want people to send us full copies, or pass those on to Sarvam. One page, used once for the reader's own check and
  never saved or shown, is a careful choice. It is not legal advice. It also saves credits: 300 pages would cost about ₹150.
- **Dec 29:** We start with the backend of Blurts now, and not after we submit. Until reports, hiding people and the checks work, it
  is switched off for real people. So it cannot hurt what the judges see, if it is not ready in time.
- **Dec 29:** Twice as many recaps and minutes a day for everyone together: 100 and 120. Real use shows that a recap costs about
  ₹0.33 and a person about ₹0.70 a day, so with 1,026 credits our own limits would stop a judge long before the credits run out.
  A completely full day costs about ₹90, and ₹210 at the very worst.
- **Dec 28:** Next to circles of friends, we want one place where strangers can talk about books: Blurts. It keeps only the newest
  200, so it is a moving window and not an archive of people. It waits until after we submit, because strangers who write to
  strangers need reports and blocking from the first day.
- **Dec 28:** A tester found the woman's voice too seductive. We listened to 16 voices in Hindi and English, without knowing
  which ones we use already. English gets Aditi in place of Aparna, whose style is made to sound like a close friend, and Hindi
  gets Anand in place of Shubh. Sarang and Roopa won again, so they stay. Someone who changes between a woman and a man hears the same words again,
  because writing them again could change what the recap says.
- **Dec 28:** People can tell us what they think of Blurt. We save the day and never who, because they are more honest
  then, and it stays apart from their journal. So we cannot reply, or delete one answer later. The app asks only once, and
  otherwise waits quietly in Settings.
- **Dec 28:** The search has its own list of books, and Open Library is the backup. A tester saw one book three times, and
  found nothing for a small mistake. And Open Library allows one search a second for all our readers, and is
  sometimes slow. We looked at copying all of it, but that is 18 GB packed, and would make our daily backups too big. So
  the list starts with the popular books, and each search adds what it finds. A first try with real searches
  showed that Open Library lists translated books only under their first title, so we also get their English and
  Indian ones. An error now says when we
  could not look, so an empty list means that nobody knows the book.
- **Dec 28:** What to share depends on how someone said it. Typed words are already clean, so people share those as they
  are. Spoken ones have gaps, "umm" and second tries, so there the takeaway is nicer to read, with the
  exact words as a second choice. The backend takes both, and says which entries were typed.
- **Dec 28:** Someone who says "I finished chapter 4" gets it saved with the entry, and the recap can say it. We never ask
  and never guess. Sarvam 105B only looks if the word for a chapter was said, at the same time as the takeaways, so it
  costs nearly nothing and nobody waits longer. With the real Sarvam it was right 24 of 24 times, in 11
  languages, also for "I read three chapters", which is not one.
- **Dec 28:** Circles work: one book, 2 to 5 people, and only the thoughts that someone chooses to share. Who joins
  later does not see older thoughts, because the others shared them with fewer people.
- **Dec 28:** Spoilers without chapters. We tried three ways with the real Sarvam. It could not say how far into a
  book something happens, and even claimed to know a book we made up. But it saw every one of 12 spoilers in
  a thought alone, and hid only 1 of 12 harmless ones. So Blurt hides a likely spoiler by itself, and the
  one who shares it can change that. If it cannot look, the thought stays hidden.
- **Dec 28:** A test with many people at the same moment found a mistake in friends, before it was live. Two people who
  had used each other's invites, and both deleted everything at once, waited for each other, and one failed.
  Now deleting first holds everyone who shares a row with the reader.
- **Dec 28:** Friends work, with an invite link and without accounts. It is the first place where one reader sees
  something about another, so a test compares the whole answer: a name, books that are not hidden, and the day.
  Books show unless someone hides them, because an empty page says nothing, and the app has to say so before
  an invite. Two people who act at the same moment wait for each other, always in the same order. So there
  is never half a friendship.
- **Dec 28:** The You page can be saved: a name, a line, the card and pinned phrases. The profile has its own table,
  so a name is not loaded with every request. A pin is a copy with its own words, and Postgres deletes it together
  with its entry, in one step. Everything is optional, and only the reader sees it.
- **Dec 28:** We build friends and circles before we submit, and leave signing in for later. "Before we submit"
  at the top lists the steps that count now.
- **Dec 28:** Each takeaway says who it is about: "I think Meera's brother sold the ring", and not "I think he
  sold it". If the reader never said a name, "he" stays, and no name is made up. "I think" while someone tries
  to remember goes, but a real guess keeps it. In English and Hindi our code adds it again if Sarvam calls
  something a guess and forgets the words.
- **Dec 28:** Our Sarvam plan allows 60 requests a minute to Sarvam 105B, and an entry or a recap needs 1 to 3.
  Tests with the real Sarvam use the same limit as the live app, so run them slowly.
- **Dec 28:** People can type instead of speaking. A tester said that most places are not private enough to
  talk. We keep their words exactly as they typed them, and only find the language, because a recap needs
  it. Nine scripts have only one language, so that is free. For Devanagari and English letters, Sarvam
  105B looks, because Sarvam's own service for this costs many times more and takes only 1,000 letters. We do not
  save a second copy in native script, as we first planned: recaps already write that by themselves.
- **Dec 28:** What the real Sarvam showed about typed texts. Malayalam in English letters was taken for Tamil,
  so the prompt now has the small words of each language. Takeaways are written straight in the letters people
  typed, because "dadu" (grandfather) became "dada" (brother) on the way through native script. Asked
  for shorter sentences of its own, Sarvam wrote that the character cried, and not the reader. So
  only long texts are asked to get much shorter.
- **Dec 28:** Sarvam Prism now chooses the takeaways if there are too many, for typed and spoken entries. It only
  gives numbers, and costs about half a paisa for an entry. Our own rule kept the last ones, and lost "he sold
  the shop and told nobody" for "the writing is slow". If Prism fails or takes over 3 seconds, our rule
  chooses again. The dashboard counts Prism at the price of Sarvam 105B, so it shows a little too much.
- **Dec 28:** A guess could lose its "I think", also in spoken entries. The prompt now asks for it in the note
  itself, and it stayed in 6 of 6 tries, instead of 2 of 5.
- **Dec 28:** A tester tried the live web app. What we suggest to the frontend lead is T1 to T10 under "Need
  from the other side". For us: typed entries come first (7.1, 7.2). Book search shows some books more than once,
  because the catalogue has the same author as "Chris Hadfield" and "HADFIELD", and it finds nothing
  useful for a small mistake, such as "astronomer" for "astronaut".
- **Dec 28:** A limit on how fast one internet address can go, in the backend. Normal Caddy has none, and a
  special one would mean changing the proxy that other apps share. It answers with `server_error` and
  `retry`, so the API stays as it is. Browsers also get rules now: no other site can show Blurt inside its
  own page. Cloudflare in front of the server waits until after the hackathon.
- **Dec 28:** Takeaways are short and clear now. In the first test with a real phone they were nearly a
  copy of the speech, with every "I think" and "basically", and the recap said all of that again. The
  prompt had asked Sarvam to stay close to the reader's words. Now it writes each thought clearly and
  says what kind it is, and our code chooses: feelings, guesses, questions and ideas before what happened.
  When Sarvam chose by itself, it lost questions and kept "I read two pages".
- **Dec 28:** Real speech showed more than our made-up samples. People come back to the same thing, so our
  code removes notes that say it twice. And for someone who mixes Hindi and English, notes sometimes
  came in English, until the name of the answer's field said the language. A second step that tidied up
  the notes sounded good, but made up a whole story when it had no notes. So we do not use one.
- **Dec 28:** A quiet part of about 20 seconds could make a whole recording fail, because Sarvam leaves out
  the language when nobody speaks, although its docs say it is always there. Fixed. It matters more with
  longer recordings.
- **Dec 28:** With fewer takeaways, the one with a person's name can be gone. Then a recap told the reader
  "you wrote a letter to your father", but Gandhi did. So the recap also gets the full words, only to
  know who is who, and never those of an entry the reader edited. Our code also puts
  the reader's own note back when the recap says "you" and the note is not about them. That works fully
  in English and Hindi, and for "your" in the other languages.
- **Dec 28:** Someone can speak Hindi first and then English. The recap left whole sentences in the other
  language. Now such a note is marked, and we ask once more if it still happens.
- **Dec 28:** Recordings stay at up to 3 minutes. We had agreed on 1, but on a phone that was too short to
  think while talking. The daily limits stay, so a day cannot cost more.
- **Dec 28:** Both leads can open the live dashboard. The frontend lead's login still cannot open a tunnel. The side
  door passes the dashboard through itself, because a tunnel right in SSH also reaches other things on the
  server, such as its own sockets.
- **Dec 28:** The dashboard runs on the live server too, without any address. It starts with what is happening
  now, because that matters most while judges use Blurt. The server writes down how it is doing every 5
  minutes itself, and not through the backend, so we also see when the backend was down.
- **Dec 28:** The frontend lead gets a side door to the server and not a normal login. Whoever can use Docker
  there can open everything: journals, keys and the other apps. The rules are in a program on the server,
  because a laptop's rules can be changed on that laptop. We do not tie the key to an internet address,
  because home addresses change often.
- **Dec 28:** The web app gets its own container on the same server, and its own deploy command. So a small
  change in a button never restarts the backend. It is only files, and needs about 15 MB of memory while it
  runs. A second server would cost money.
- **Dec 27:** We submit to the Read More Books track, because Blurt helps people remember what they read.
- **Dec 27:** Guests only until we submit. Both leads agree. It is the simplest, and leaves time for the
  recap's sound and tests on a phone. Guests also lose the planned limits of 5 minutes and 1 book,
  because the daily limits already protect our credits. After that, we suggest a passkey instead of
  Google: many people like guest mode because they do not want to share their data.
- **Dec 27:** Readers can tell us what did not sound right in a recap. We asked for three reasons instead of
  one "didn't like it", because that does not say what to fix. We cannot read the recap itself: it is
  private. Making a new one on the spot would cost up to ₹1 for each tap, so we do not. We look at the
  numbers and fix a prompt or a voice by hand.
- **Dec 27:** The sample book is Gandhi's "My Experiments with Truth" and not The Monkey and the Crocodile,
  because the app already has it in 11 languages. Its ready recap talks like a real one, and does
  not read out notes, because it is the first thing a new person hears. Sarvam 105B's words were not
  good enough: 10 of 11 left out the ending, and 4 said "me" instead of "you". So we wrote them by
  hand, and fixed the same problems in real recaps.
- **Dec 27:** Each reader gets 10 new recaps a day instead of 5. A curious person could use 5 in one sitting,
  with the sample book, their own book, a second entry and "whole book". Then the last recap plays,
  without their newest words, which looks like a fault. The 50 for everyone stay, so a day cannot cost more.
- **Dec 27:** Copies of the backups go to a private bucket in Oracle, because we already have the account and
  it is free up to 10 GB. The server gets a link that can only add files. It uses 14 names in turn, so old
  copies go by themselves, and Oracle needs no other rights in the account.
- **Dec 27:** One person could start 5 guests and use up all 50 recaps of the day, so a judge would hear
  "come back tomorrow". Now each internet address has a limit too. People in one office can share an
  address, so it is twice what one reader gets. We count an address under a made-up name, with a key
  that is never saved, so nobody can find the address in our database.
- **Dec 27:** The page that lists every endpoint is hidden on the live server. Our code is public anyway, but
  the page invites strangers to press buttons. It stays on laptops.
- **Dec 27:** Real recaps keep their ending. With room for several sentences in one part, Sarvam 105B lost
  the last ones or made up others, so each sentence has its own part now. Our code changes the safe
  words for "me" to "you" itself, because asking Sarvam again often broke the sentence. The chapter is
  left out if a session has two. A takeaway that stops halfway no longer loses the others. On the
  same 11 texts, nearly every recap is now right at the first try, and costs about 20% less.
- **Dec 27:** The first Hindi recap sounded unnatural, because its words were too formal. Everyday
  Hindi, with short sentences and English words in English letters, sounded better. Roopa at normal
  speed won over Roopa a little slower, and over a voice made for mixed Hindi and English.
- **Dec 27:** A reader can delete everything of theirs at once. If a recording is still on its way, it is not
  saved, but what it cost is still counted, without who. Copies in our backups are gone
  after about 14 days, because there is a new one every night (5.3).
- **Dec 27:** The voice changes a little with the mood of the last reading session. We compared three
  strengths by ear, and chose the small one.
- **Dec 27:** The same number of letters takes 28 seconds in Hindi and 39 in Odia. So each language has its
  own limit, measured from our test clips, instead of 450 letters for all.
- **Dec 27:** The live backend has everything up to #53. One real recording went from voice to entry to a
  19-second recap on it, in about 6 seconds in all.
- **Dec 27:** The whole-book recap tells the reader's journey, up to 45 seconds instead of 30. People tap
  it on purpose, so it can be a little longer.
- **Dec 27:** The app can open and play a recap. Its sound is in the database and not in a file, so
  deleting an entry also deletes its sound, and the live backend still cannot write files. If a new
  recap cannot be made, the last one plays.
- **Dec 27:** Bulbul v4 Flash speaks the recaps. It is public, newer than v3 and costs less: ₹2 for 1,000
  letters, so about ₹0.90 for a full recap. We listened to 8 voices and chose 4, for Hindi and
  English. A voice works with only one model, so both are in the code, and `SARVAM_TTS_MODEL` is gone.
- **Dec 27:** Readers will choose a woman's or a man's voice. We choose who that is in each language.
- **Dec 27:** The recap prompt works with the real Sarvam, on made-up journals in 11 languages. Asked to
  write freely, Sarvam 105B often answered in English, and made things up when there was little to
  say. So our code decides the shape: the opening words, how many sentences each note gets, and
  which note is the open question. In the last two runs of 15 journals nothing was made up. If a
  recap still says "I" instead of "you", we ask once more and name the wrong word.
- **Dec 27:** Hint words made no difference in our first real recording. The title and the characters came
  out right without them, and "Aravind" stayed "Arvind" in 4 different tries with them. We keep
  sending them, because Sarvam lists no extra price for them and they may help with rarer names.
- **Dec 27:** The first real try of our prompts found what the fake could not. Sarvam 105B sometimes
  added blank lines to its JSON until it ran out of room, so 4 of 16 texts got no takeaways. We
  now ask for one line, stop it at the first blank line, and keep the notes it wrote by then. At
  worst the last thought is missing, but the transcript has it. It also gave back English letters for none of 11 texts. The name of the
  answer's field and a pattern for plain letters fixed that.
- **Dec 27:** Sentences about the same thought become one takeaway, up to 220 letters. Sarvam 105B only
  marks which ones belong together and our code joins them, so the reader's words stay theirs.
- **Dec 27:** Sarvam 105B names what each note is about, and we leave out the unrelated ones. Asked
  only to skip them, it kept too many or dropped everything.
- **Dec 27:** We compared both ways to write English letters. Sarvam's transliteration service changed
  words in several languages, and costs more. So Sarvam 105B stays.
- **Dec 27:** `POST /v1/transcripts` is gone, as planned. It was only for the first test.
- **Dec 27:** Sarvam 105B writes English letters, not Sarvam's transliteration service, which costs more
  than the speech itself. We keep the text in its own script if the result looks wrong.
- **Dec 27:** If one part of a long recording fails, the others now finish and we keep their text in
  memory for a day. Trying again then pays only for the part that failed.
- **Dec 27:** A short recording counts as 10 seconds in the daily limits, because even one word makes us
  pay for takeaways.
- **Dec 27:** The takeaways prompt does not get the book's title, so Sarvam 105B is less likely to add
  things it knows about the book. If it fails, the entry has no takeaways, but keeps every word.
- **Dec 27:** Readers can save books. A book typed in by hand twice is saved once, the same as one from
  a search, so a double tap or a retry never splits a journal.
- **Dec 27:** Book search uses Open Library, waits 5 seconds at most, and shows each book once, in
  its best copy. It remembers searches for an hour, only in memory and never with who searched.
  Open Library sees the name Blurt and the search, and nothing about the reader. It allows one
  search a second without a contact email, and three with one, so add an email if that is too few.
- **Dec 27:** We want Google sign-in after the recap works, instead of in phase 10. Guests can still
  try Blurt first, with limits. A journal belongs to its reader either way, so books, entries and
  recaps are built the same. The frontend lead still has to agree.
- **Dec 27:** The backend is online, on a VM in India that it shares with other apps. So it uses that
  server's shared Caddy proxy instead of its own, under `/api` on `blurt.vtbossss.com`. The live
  backend has a database login that cannot change the tables. Only updates and backups use the
  owner's login. One computer-made Hindi clip of 5 seconds came back word for word, for about ₹0.04.
- **Dec 27:** Daily limits come before the server, so a public address cannot use up our credits:
  10 minutes of speech for each reader and 60 minutes for everyone. We count a recording before
  sending it, and give the time back if Sarvam did no work. Internet addresses are counted only
  in memory, never saved.
- **Dec 27:** Nobody has to pick a language before they speak. Language and script start on
  Automatic, and a reader can choose one later in Settings. The frontend lead still has to agree.
- **Dec 27:** We will have a private dashboard for credits, errors, speed and use. We chose
  Grafana on our own server, so no usage data goes to another company. It never shows what
  readers said.
- **Dec 27:** Every recording becomes one standard format before Sarvam sees it, so it matters
  less what a phone or browser records. Longer ones are cut at pauses into parts under 30
  seconds. If one part fails, the whole recording fails, so nobody gets text with a hole in it.
- **Dec 26:** Many short recordings instead of one long one: up to 1 minute each, saved straight
  away. This costs only a little more, because Sarvam charges for speech by the second. The
  frontend lead still has to agree to the 1 minute.
- **Dec 26:** Reading sessions start by themselves after a gap of 3 hours, with no button to
  remember. An hour is too short: people read quietly for longer than that. A button can come
  later, because we save the time of every entry. The frontend lead still has to agree.
- **Dec 26:** The recap is made once, when someone next opens the book, then saved and replayed.
  Speaking it is the most expensive step.
- **Dec 26:** Logs show which error happened and where, but never its message.
- **Dec 26:** Laptops use a fake Sarvam, even with a key. The live server never does, so made-up
  words cannot reach a journal.
- **Dec 26:** The web app can call the backend from a browser. Only listed addresses can.
- **Dec 26:** Sarvam credits are limited, so we plan for few calls. A recording is no longer sent
  again when Sarvam is slow to answer. Both leads agreed, and the API contract says so.
- **Dec 26:** First Sarvam code: a recording goes to Saaras and comes back as text. We use its
  `codemix` mode, which keeps English words in English and the rest in native script.
- **Dec 26:** Guests work: each new reader gets a private token, and we save only its hash.
- **Dec 26:** One error format for the API. Everyone starts as a guest, with no sign in.
- **Dec 26:** API agreed and moved to the contract. The GitHub checks passed on their first run.
- **Dec 26:** Built the local setup: Docker, `make` commands, config, GitHub checks, guides
  and a `/health` page. `make dev` also updates the database. A phone reaches the backend
  only after `make config-phone`, so it is closed to the Wi-Fi by default.
- **Dec 26:** Added Docker Compose for local setup, `make config`, GitHub checks, beginner
  guides, lint, types and a `make` command for everything.
- **Dec 26:** First version, from the whiteboard.
