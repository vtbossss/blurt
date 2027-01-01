# Frontend plan

> **Only the frontend lead and their agent edit this file.** Backend agent: read it, and
> put anything you need in your own plan. The rules are in [README.md](README.md).

**Covers:** `apps/client`: the UX, the UI, the web app and the Android app, all in
TypeScript. iPhone comes later.

**Blurt is a journaling app, not a reader.** People read somewhere else: on paper, on a
Kindle or in another app. They come to Blurt to say what stuck, and to hear it again.

## Where we are

- **Updated:** Jan 2, 2027
- **Working on:** phases 1 to 6 are built, recaps with sound too. They work in Chrome with the
  real backend and the fake Sarvam. Nobody has tried them on an Android phone or in Safari
- **Real today:** the reader's token and settings, book search, books, and entries with
  takeaways: add, list, correct and delete. Recaps with their sound, and the ready recaps of the
  sample book in all 11 languages. The device keeps a copy, so the app opens at once
  and works without internet
- **Friends are real** since Dec 29, with an invite link ([issue 111](https://github.com/vtbossss/blurt/issues/111)),
  and **circles** since Dec 30 ([issue 119](https://github.com/vtbossss/blurt/issues/119)). The example friends are only for
  someone who has nobody yet, and go away when the first real one comes
- **On `main` since Dec 27:** the whole app
- **Blocked by:** nothing. Next: a real Android phone, Safari, and a real voice

## Need from the other side

- [x] The API agreed and moved into the [API contract](../api-contract.md).
- [x] CORS (0.14), `POST /v1/readers` (0.12), `POST /v1/transcripts` (1.8) and Node 22.
- [x] Books and entries, with `client_id` in each entry.
- [x] Recaps (phase 3 of the contract).
- [x] **The `voice` setting** in `/v1/me`. The frontend lead said yes on Dec 27: a woman's voice
      first, and a man's voice as a choice. We add it to Settings once it is on `main`.
- [ ] **The sound of the new sample book,** The Adventures of Sherlock Holmes (#83, #84, #99). The frontend lead chose it on Dec 30.
      The words of its recap are in `packages/sample-recaps/sherlock/recaps.json` in 11 languages, with `seconds: null`, and its two entries
      are `sherlock.hairSaid` and `sherlock.kneesSaid` in `apps/client/src/locales`. Correct our words where a voice says them badly. An AI
      wrote them, and no native speaker has read them. Then list the 11 files in `apps/client/src/lib/api/sampleRecaps.ts`, and new
      people get this book in place of Gandhi's by themselves.
- [x] `DELETE /v1/me` (5.7). "Delete my data" uses it.
- [ ] **The chapter.** The frontend lead chose on Dec 27 that the app does not ask for it. The API
      contract says that the app always asks, because circles need it to hide spoilers. Please
      change that line. Circles then need another way to hide spoilers.
- [ ] A place for the reader's name, their line about themselves, the look of their card and their
      pinned phrases. Today they are only on the device, so they are lost with it. Deleting an entry
      must also delete the pins that come from it. Not needed before the submission.
- [x] **Circles.** In use since Dec 30. This is what we asked for:
  - A name for the reader, the same one as on You. Others see it only after a clear yes.
  - ~~Friends by an invite link, and a way to stop being friends.~~ In use since Dec 29.
  - What each friend reads now, with the last day they read, and a way to hide a book.
  - Circles of 2 to 5 people with one book: start, invite, rename, remove someone, leave.
  - Shared thoughts: a copy of one of their own sentences, with a `hidden` mark, the entry it comes from, and a
    way to take it back. `hidden` takes the place of the chapter lock.
  - When the reader last opened a circle, so that the app can say what is new.
  - Deleting an entry also deletes its shared thoughts.
  The shapes that the app uses are at the top of `apps/client/src/lib/circles.ts`.
- [x] **Shared thoughts in their own words.** Done in the contract. Since Dec 28 the app offers the reader's own sentences, and not
      the takeaways. The contract says that `text` must be exactly one of the takeaways, so this would
      be `invalid_input`. Please also accept a `text` that is a part of `transcript_shown`. We must agree
      on this before the app uses the circles of the backend.
- [ ] **Sound for one entry,** if we want Play on each older entry. Today there is only a recap of the
      book. Not needed before the submission.
- [x] An author that can be left out for a book added by hand, for people who do not know it.
- [ ] **More than one woman's and one man's voice,** if you agree. The frontend lead asked for it on Dec 29. A
      real voice speaks only one language, so the choice must be a kind of voice that exists in all 11, for example
      `woman_lively` next to `woman`. A change from one woman to another must also speak the saved recaps
      again. A short ready clip for each voice lets people hear it first. Settings > Recap has a place for it.
- [ ] **A session that begins on request.** Since Dec 29 people can start a new one with "New journal". Only
      the device knows it, by the `client_id` of its first entry. For the backend, everything within 3 hours
      is still one session, so the recap of the last time covers both. If you agree, an entry could carry
      `new_session: true`. Not needed before the submission.
- [ ] The web app's address in `WEB_ORIGINS`, unless the app and the API share one address.
- [x] The backend's public HTTPS address, needed to test on a real phone.
- [x] Ready-made audio for the sample book, in all 11 languages of the app.
- [ ] Reading inside the app is dropped: no "Start reading", no zen mode, no PDF reader.
      Please update the shared pages that still show it: the main `README.md`, phases 4
      and 8 in [README.md](README.md), and 8.4 and 8.5 in the backend plan.

## Answers for the other side

The frontend lead said yes to these on Dec 27:

- **3 minutes for each recording,** and not 1. Agreed on Dec 28, after your test on a phone. With
  10 minutes of speech a day, a reader can make 3 full ones.
- **Every takeaway in full.** Repaired on Dec 28. Please look at it on your Android phone.
- **A new reading session after a gap of 3 hours.** The app already does this.
- **No language question on first use,** because Sarvam hears by itself which language it is.
  Built that way, with an Automatic choice in Settings.
- **A choice of voice for the recap,** with the woman's voice first.

- **The line about losing the journal.** It is in Settings, in your words, in all 11 languages.

The frontend lead still has to confirm these:

- The "Didn't sound right?" line after a recap: not built. No answer yet.
- "Play my recap" right after someone talks about the sample book: suggested yes, and built. It is
  easy to take out.
- Sample entries in everyday words, like `recaps.json`: suggested yes. Not done yet.
- `created_at` from the app, for something said without internet: suggested yes. Today such an
  entry gets the time it arrived, and can land in the wrong session.
- The same title and author by hand give back the same book: suggested yes. The app counts on it
  for the sample book.
- Google sign-in after the recap: suggested yes, but the frontend lead decides. If guests get only
  1 book, please do not count the sample book. It is saved as a normal book once they talk about it.
- `daily_limit` also for too many new guests from one address: suggested yes. The app needs no
  change for it. After any daily limit, the app keeps the recording and sends it again by
  itself the next time it opens.
- `server_error` in the contract: in use, and the app shows it as "try again".
- `apps/client/Makefile` has every command you asked for, also `app-build-android`.
- Test recordings from Android and Chrome (1.10): not made yet. They need a real voice.

## Decided

- **Expo:** yes. One codebase covers web and Android.
- **Web first,** in landscape, because the hackathon needs a live link. The same screens
  work on a phone.
- **Phone menu:** Journal, Circle, Home in the middle, Globe, You. The mic is large on Home, and no
  longer in the menu. Icons only, and one pink shape moves between them (Dec 29).
- **Globe** (it was Community until Dec 29): one list with everyone's short public thoughts, newest first, and the
  popular books. Circle is for friends, Globe is for everyone. While the backend has blurts switched off, only the
  popular books show. The name is in the texts under `menu.globe`.
- **Font:** Fredoka. It has no Indian letters, so each Indian script uses its Baloo font.
- **Colours:** Fever Silk, with Blue Dream, and Black and White, among the extra themes. The silk always means
  voice. Soft light behind the You page is for the reader.
- **Buttons are flat.** No shadow or edge under them.

## How it should feel

- **Very minimal, zero headache to start.** One main thing on each screen.
- **The voice is the hero.** One tap starts talking.
- **A conversation, not a performance.** No scores, streak pressure or "wrong answer".
- **Their language first.** Whatever they speak is what they see and hear back.

Inspiration from the whiteboard: **slice** makes payments very easy, **Fold** has simple
and intuitive flows, and **Clash Royale** puts its sections in a bottom bar.

## The main flow

```text
Open the app, on your last book
  -> Hear the recap (if there is one)
  -> Tap the mic, and just talk. As many times as you like while you read
  -> See your takeaways, fix anything wrong
  -> Saved in today's session. Next time, the recap plays first
```

A book has reading sessions, and a session has entries, like chats in a chat app. The app
does not ask for the chapter or the page. It is a journal, so people just talk.

## Screens

| Screen | What it does | Phase |
|---|---|---|
| Home | The last book, its recap, and the mic | 1 to 3 |
| Talk | Record, with a small hint. Shows time and sound level | 1 |
| Add a book | Search, tap the right one, or "Add it myself" | 2 |
| Journal | Every book, and the sessions inside it | 2 |
| Session | What was said and what was kept, with edit | 2 |
| Recap | Plays "Previously in your book" with its text | 3 |
| First time | A sample book, in the language of the phone or browser | 4 |
| You | The reader: name, pinned phrases, how their books felt, their books | 9 |
| Settings | A list of parts, one open at a time: app language, recap, letters, theme, feedback, data. The tour too. Opens from the side menu, and from You on a phone | 0 to 5 |
| Card | Design and share a line | 6 |
| Circle | Who you read with, what is new there, and what friends read now | 10 |
| Inside a circle | One book, its people, their week, and the thoughts they shared | 10 |
| Friend | What one friend reads now, and a way to read it together | 10 |
| Read together | Choose a book and up to 4 friends | 10 |

**Menu.** A bar at the bottom on a phone, and a side menu from 900 pixels wide. A top bar
for the web is still open.

## Every screen needs these

- **Loading:** AI steps take several seconds. Say what is happening, such as "Writing your
  takeaways", instead of only a spinner
- **Empty:** what to do first
- **Error:** what went wrong in plain words, and one button to fix it. The codes are in the
  [backend plan](backend.md#error-codes)
- **Offline:** never lose a recording. Keep it on the phone and send it later
- **Both sizes:** a small Android phone and a laptop browser
- **Accessible:** large tap targets, readable contrast, labels for screen readers, and
  layouts that still work with large text
- **Every script:** test with Hindi, Tamil and Malayalam text. They are taller and wider
  than English

---

# Phase 0: Set up

**Done when:** the same screen opens on an Android phone and in a browser, and shows that
the backend is reachable.

- [x] 0.1 Expo app in TypeScript, with strict type checks
- [x] 0.2 Folders as in `apps/client/README.md`: screens, features, components, lib
- [x] 0.3 Navigation, with one placeholder for each phase 1 to 3 screen
- [x] 0.4 Basic design pieces: colours, text sizes, spacing, button, card, sheet
- [ ] 0.5 Fonts that cover all 10 Indian scripts on Android and web. Works on the web. Still
      to check on Android
- [x] 0.6 Backend address from `EXPO_PUBLIC_API_URL`. No secrets in the app
- [x] 0.7 Use `packages/api-client` for every call. Until it exists, use fake responses in
      the agreed shapes
- [x] 0.8 On first open, call `POST /v1/readers` and keep the token: secure storage on
      Android, browser storage on web
- [x] 0.9 GitHub check for types and style on every pull request. It runs `make app-check`
- [x] 0.10 Setup steps in `apps/client/README.md`

# Phase 1: Speak

**Done when:** you talk on a real Android phone and in Chrome, and see your words.

This is the riskiest part, so do it before designing more screens.

- [x] 1.1 Ask for the microphone only when someone first taps to talk, and say why
- [ ] 1.2 Record with `expo-audio`. It makes M4A on Android and WebM on web.
      Works in Chrome. Still to check on Android
- [x] 1.3 Talk screen: big button, time, moving sound level, stop, cancel
- [x] 1.4 The small hint: "Blurt out your thoughts". It fades once they start talking
- [x] 1.5 Stop at the 3 minute limit, with a warning 15 seconds before
- [x] 1.6 Send the recording and show the text
- [x] 1.7 Keep the recording on the phone until the backend confirms it is saved.
      On the web it stays in the browser
- [ ] 1.8 Handle: microphone refused, no speech, weak connection, app closed while recording.
      Built. Still to check: the app closed while recording, on Android
- [x] 1.9 No language question on first use. Blurt follows the language they speak, as the
      backend side suggested. Settings offers only the 10 Indian languages and English
- [ ] 1.10 Give the backend side test recordings from Android and Chrome, short and long

**Watch out:** browsers only allow the microphone on HTTPS or `localhost`. A phone opening
your laptop's address over plain HTTP will not record on the web.

# Phase 2: Books and journal

**Done when:** you can add a book, speak, close the app, and find it all again.

- [ ] 2.1 Add a book: search as they type, from the third letter, and at most twice a second so
      it does not search on every letter. Built. Still to check with the real Open Library, on the live backend
- [x] 2.2 Results with cover, title and author. Tap the right one. On the first screen they open
      under the search, on the same page. On the web they use the whole width
- [x] 2.3 "Add it myself", always visible, with title and author
- [x] 2.4 A nice drawn cover for books that have none, and for each book until its real cover is there
- [x] 2.5 Home opens on the last book read, with one tap to change it
- [x] 2.6 Asking for the chapter: built, then removed on Dec 27, because this is a journal
- [x] 2.7 Session screen: what the AI kept, with edit and delete for each
- [x] 2.8 Show the full transcript behind a tap.
      Long ones are cut to 4 lines
- [x] 2.9 Journal: books, then sessions. Group entries that are close in time
- [x] 2.10 Delete an entry, with a check first
- [x] 2.11 If the language cannot be spoken back, say so kindly. The entry is still saved
- [x] 2.12 Send a `client_id` with each recording, so a retry is not saved twice
- [x] 2.13 How far they are in a book ([issue 172](https://github.com/vtbossss/blurt/issues/172)): a small "+ page" tag on
      each entry, and a thin line under the cover on Home. Nothing asks for it
- [ ] 2.14 "Sounds like you're at least 24% in. Right?" under an entry, the light part of the line, and something kind at 100%

# Phase 3: Recap

**Done when:** you open the app the next day and hear your own words, with nothing to set up.

This is the moment judges should remember.

- [x] 3.1 "Previously in your book" card on Home, ready to play in one tap
- [x] 3.2 Recap screen: play, pause, replay, progress, and the text as it speaks. Long text
      moves along with the voice
- [ ] 3.3 Make it feel like the start of a series episode. Let the look follow the mood
- [x] 3.4 "Whole book so far", as a second choice under the main recap
- [x] 3.5 Go straight from the end of the recap to the mic
- [x] 3.6 A waiting state if the recap is not ready yet. The words come first, and their sound can
      take a moment more
- [ ] 3.7 Handle silent mode, headphones, and a phone call in the middle. Built: it plays with the
      ringer off, other music stops, and it pauses for a call. Still to check on a real phone
- [ ] 3.8 The tap that opens the recap also starts the sound. If a browser refuses, for example
      after a reload, Play is there. Works in Chrome. Still to check in Safari

# Phase 4: First time

**Done when:** someone who has never seen Blurt gets to their own recap in about a minute,
without help.

Items 4.1 to 4.5 were the reading mode, which is dropped.

**First time**

- 4.6 is dropped. Nobody picks a language before they speak
- [x] 4.7 Hear a ready recap with one tap, in the language of the app. It needs no backend. On the
      web only that one language is loaded, about 400 KB
- [x] 4.8 Open a sample book that already has entries. No sound plays by itself. It leaves the
      shelf once there is a real book
- [x] 4.11 Four steps before Home, which nobody can skip: what it is for, your book, talk
      in any language, and hear it next time. They need no sound and no microphone to go on
- [x] 4.9 Tap to talk, and say what stuck
- [x] 4.10 See your own words on the fourth step, and hear your own recap there
- [x] 4.17 Then a tour of the real buttons on Home: the mic, the recap, Journal, Circle, Globe and You. It can be
      skipped, and seen again from Settings
- [x] 4.12 If they do not speak or the mic is refused, play the ready example

**Settings**

- [x] 4.13 Recap language, a woman's or a man's voice, and native script or English letters. Saved with `/v1/me`. The
      letters work for new entries, and the language for the next recap
- [x] 4.14 The app itself in 10 Indian languages and English. It follows the phone or browser,
      and Settings can change it. One file for each language, in `src/locales`
- [x] 4.15 The sample book in all 11 languages, so that each one can be tested and shown
- [ ] 4.18 Ask what people think of Blurt (#93). A popup, once, after 3 entries in their own books, and
      a row in Settings that is always there. Works in Chrome. Still to check with the keyboard of a
      real phone
- [ ] 4.16 A native speaker reads each language once. An AI wrote them, and nobody has
      checked them yet. Check the printed title of the sample book too

# Phase 5: Ready to submit

**Done when:** a stranger can open the link or install the app and finish the flow.

- [ ] 5.1 Host the web app on HTTPS, and give the backend side its address
- [ ] 5.2 Build an Android app file that installs on a phone without our laptops.
      GitHub builds it. Still to install on a real phone
- [x] 5.3 App name, icon, splash screen and link preview. The logo is six books
      that stand like a sound wave
- [x] 5.4 Go through every loading, empty, error and offline state. Also a wrong link, a
      broken screen, and the smallest phone (320 pixels). Look again when the real books,
      entries and recaps come
- [ ] 5.5 Test on a small cheap Android phone, on mobile data, in a noisy room
- [ ] 5.6 Watch 3 to 5 people use it without helping. Fix what stops them
- [x] 5.7 "Delete my data" in Settings. Deletes everything on the backend with `DELETE /v1/me`, and
      everything on the device
- [x] 5.8 Say plainly what happens to their voice: turned into text, then deleted by us
- [ ] 5.9 Record the demo video on a real phone: English book, Hinglish journal, two
      evenings. The whiteboard storyboard is the script
- [ ] 5.10 Never write "any language" in the app or the video

# Phase 6: Sharing card

Works with one user, with no account. Three samples are on the whiteboard.

- [ ] 6.1 After an entry, ask "Any line that stayed with you?" Say it or type it. Typing works,
      from the share button on an entry. Saying it waits for the backend side (6.1 there)
- [x] 6.2 Card with the line, the reader's own thought, the book and author, and Blurt
- [x] 6.3 **Look:** themes that set background, colours and font. Start with Tense,
      Romantic and Classic
- [x] 6.4 **Words:** the line alone, their thought alone, or both, in their language
- [x] 6.5 **Shape:** tall for stories and status, square for posts and chats
- [ ] 6.6 Save as a picture and share to any app: Instagram, WhatsApp, X, LinkedIn. Built.
      Still to check on a real phone
- [x] 6.7 On web, download the picture where sharing is not available
- [x] 6.8 Keep the line short, and always name the book and author
- [x] 6.9 A card from anything they type, with no journal entry. It starts on You, and a book is a
      choice. A line from a book still always names its book

# Phase 7: More ways in

**Type instead of speaking**, for shy moments

- [x] 7.1 A quiet "Type instead" under the mic. Talking stays the main way, so on a phone Home has its own
      large mic. On a phone it opens a sheet above the keyboard, and on the web a place to type unfolds below it.
      A session in the journal has a small keyboard button beside the talk button, or the same line on the web.
      It is also in an empty journal, and in the first steps if the microphone does not work. The words stay
      on the device until they are saved, also half a thought
- [x] 7.1b A clear way to say more. Below a session, "Add another Blurt" with the mic, then typing. "New journal"
      opens an empty session for the same book, also before 3 hours have passed. It is above the sessions, and
      at the top of a session on a phone
- [x] 7.2 Accept Hinglish, or Tamil in English letters, and show it back the same way. The backend finds the
      language, and the app shows the words exactly as they were typed

**"Ask me first"**

- [x] 7.3 A small button next to the recap. Playing the recap stays the default. "Check my thoughts" is below
      Play, on every recap but the ready one of the sample book
- [ ] 7.4 Hear a question from your own journal, answer by voice, then hear the recap. Built (#187): they read the
      question, and answer by voice or by typing. Nobody hears it yet
- [x] 7.5 Keep it kind. No scores, and never "wrong"

# Phase 8: Pages

**Photo check**, for technical books

- [ ] 8.1 Take a photo of the chapter summary
- [x] 8.2 Show what they got and what they missed, as help and not as a grade. For books whose ideas we know (#187)

Items 8.3 to 8.5 were the PDF reader, which is dropped.

# Phase 9: The reader's profile

- [x] 9.0 The You screen is about the reader: name, a line about them, pinned phrases, their most
      common moods, languages and books. It uses what the backend already sends. The name
      and the pins stay on the device
- [ ] 9.1 One book: how your thoughts changed from start to finish
- [ ] 9.2 Many books: what you care about, and what stays with you
- [ ] 9.3 Map: ideas linked across books. It must work on a small screen
- [ ] 9.4 Chat with an AI that knows what you have read, and shows the entry it used
- [ ] 9.5 Private by default. See it, correct it, delete it

# Phase 10: Community (last phase)

Build in this order, together with the backend.

**Accounts**

- [ ] 10.1 Sign in, only when someone wants a circle. Everything else works without it
- [ ] 10.2 Bring the journal on this phone into the account
- [ ] 10.3 Anonymous profile: a made-up name and picture

**Reading circle**, 2 to 5 friends

- [x] 10.4 The Circle screens: who you read with, a week with the days they shared, and what
      friends read now
- [x] 10.5 Make a circle, invite by link, join, rename, remove someone, leave. Tried with three browsers and
      the backend on a laptop
- [x] 10.6 Share a takeaway: a clear choice every time, never automatic. From an entry to a circle,
      or from a circle out of the journal. It can be taken back
- [x] 10.7 A thought that gives away the story is hidden until a tap. The one who shares it can choose.
      If they do not, Blurt looks for spoilers, says which ones it hid, and they can show them again
- [x] 10.18 Real friends in place of the examples: an invite link, the page at `/join`, their books, and
      a way to remove a friend. Tried with two browsers and the backend on a laptop
- [x] 10.20 Hide a book from friends: "What friends see" on Circle
- [ ] 10.19 Open the invite link in the Android app
- [ ] 10.8 A friend's thought inside your recap

**1-day status**

- [ ] 10.9 Say a line or snap the page, then say why, in your language
- [ ] 10.10 Choose who sees it: my circle, a channel or everyone
- [ ] 10.11 Gone after 24 hours, but kept in your journal
- [ ] 10.12 Show the book and chapter first, so nobody gets a spoiler

**Wider community**

- [ ] 10.13 Pin books and lines to your profile, like pinned repos on GitHub. Pinning lines works,
      but only the reader sees them
- [ ] 10.14 Channels
- [ ] 10.15 Anonymous book reviews
- [ ] 10.16 Report and block, on everything other people can post. Works on Globe
- [x] 10.17 A good empty state: a new community has nobody in it yet
- [x] 10.18 Globe: the list, a place to write, covered spoilers, report, hide, delete, and the rules
      ([issue 146](https://github.com/vtbossss/blurt/issues/146))
- [ ] 10.19 Globe, later: trending, "Felt this too", older ones when they scroll down, and posting a takeaway

# Phase 11: Later ideas

- iPhone app. The same code should cover most of it
- A small portable device for reading without a phone
- Paid plan
- Playing recaps in the background, for audiobook listeners

## Still to decide

- Side menu or top bar on the web? The side menu is built
- Is the sample book Gandhi's "My Experiments with Truth"? It is built with that book, because
  it is in print in all 11 languages. It replaces The Monkey and the Crocodile. Both leads
  still have to say yes
- Where is the web app hosted?

## Log

Newest first.

- **Jan 2:** On Android the tour is a layer in the app and not a popup, so its light is no longer too low by the
  status bar (#201). Back ends it, like before. Not tried yet on a real phone.
- **Jan 1:** Home says "+ Add another book" in words (#200). On a laptop it stands under the book, and the other books
  are below it. On a phone a small + is on the corner of the cover, so
  the mic does not move down. A phone too low for a cover has a small + in the corner.
- **Jan 1:** A new theme, Black and White: white pages, grey covers and a shiny black voice panel. Its
  reflections are drawn as SVG and stand still, so Android shows them too. Fever Silk stays the default.
- **Dec 30:** The sample book has a language switch in its session (#85). It changes the entries and the ready recap together, and
  the app keeps its own language. Sherlock Holmes is ready as the next sample book, with a cover that we drew (#83, #84). Gandhi's
  book stays until the new one has its sound, because a recap without a voice is a poor first look.
- **Dec 30:** Keys on the web (#101): Cmd+Enter or Ctrl+Enter saves, `/` opens the search for a book from Home and
  Journal, and Space also plays and pauses a recap. A small key stands beside each button, on a wide screen with a mouse.
- **Dec 30:** "Check my thoughts" (#187): a line under a new entry that tells an idea, at most once a day, and a button by the recap.
  The photo (8.1) waits until the backend lead has checked how long Sarvam keeps it. After a recap, "Didn't sound right?"
  with three answers (#108).
- **Dec 30:** First steps, walked through again as someone new: people can type on the step where they talk, and
  the tour no longer speaks of example friends. Until the first entry, a small line by the mic says that Sarvam AI
  turns the voice into words and that we never keep the recording. A tap on it tells more.
- **Dec 30:** Circles use the backend, so two people see each other's thoughts. A link can now also bring someone into
  a circle. While Circle is open it asks for news every 15 seconds.
- **Dec 29:** Globe and the Circle pages fill a large screen. Blurts, days, books and friends stand in more
  columns when there is room, so no line gets too long. Phones look the same as before.
- **Dec 29:** "What are you reading?" has a "Next" button too, which goes on with the sample book
  ([issue 192](https://github.com/vtbossss/blurt/issues/192)). The box on Globe has a plus and "Post", so it no
  longer looks like a search ([issue 191](https://github.com/vtbossss/blurt/issues/191)).
- **Dec 29:** Real friends with an invite link. Reading together stays with the example friends, because a
  real friend would not see such a circle yet.
- **Dec 29:** Each entry has a small tag for the page, "+ page" or "p. 120" or "50%", and Home has a thin line under the
  cover. The line has no number, because it is not a score, and it is not there until someone says how far they are. A tap on
  the tag opens the page and the number of pages. It asks for the pages of their copy only when they are past the end of
  what we knew. The frontend lead chose this over a bookmark on the cover, and over a question after each entry.
- **Dec 29:** Someone did not know what to do in the journal. So a session has "Add another Blurt" below it, with
  the mic first, and "New journal" opens an empty session at any time. On the web, the small talk
  button in the side menu is hidden in the journal, because the new one does the same.
- **Dec 29:** Community is now Globe, and has everyone's newest blurts beside the popular books. New ones wait
  behind "3 new blurts", so nothing moves while someone reads. It asks the backend only while Globe is open. With
  fewer than 5 blurts, the popular books fill the page on a phone. Nothing shows until the backend switches blurts on.
- **Dec 29:** On the web, the tour uses driver.js, and its light slides from one stop to the next. The library
  before took the light and the box away for a moment at every stop, and then put them back somewhere
  else. The tour also stops at Community now, and waits until the recap button is on Home. Android and
  iPhone still use @wrack/react-native-tour-guide, because driver.js works only in a browser.
- **Dec 29:** The fourth step says "Next time, Blurt gives you a recap" and "Blurt remembers what you
  felt, and tells you in your own language." The frontend lead did not want the book to be the one that
  remembers.
- **Dec 29:** "Blurt card" on You starts an empty card for any words. In the Share sheet of an
  entry, the card now comes before the circle, because it works with no friends here.
- **Dec 28:** After the third entry in their own books, a popup asks once how Blurt is so far. It comes in the
  journal, a moment after they see their words, so never over a recording, a recap or the tour. The
  backend side suggested one quiet line; the frontend lead chose a popup. "Tell us what you think" in Settings
  opens the same questions at any time. Every sheet now moves up for the keyboard on an iPhone.
- **Dec 29:** The Circle screen no longer breaks on a Mac: `week.ts` is now `days.ts`, because a Mac
  cannot tell it apart from `Week.tsx`. A test fails if two files get such names again.
- **Dec 28:** The browser tab icon is drawn for 16, 32 and 48 pixels, because the six books became a blur when a
  big picture was made small. An iPhone home screen has an icon too.
- **Dec 28:** The final logo is in the app: six books that stand like a sound wave, in one colour. It
  replaces the placeholder in the menu, the first steps, the app icon, the splash screen, the browser tab
  and the link preview, and it is new on the sharing card. The name beside it is in small letters.
- **Dec 29:** After a daily limit, a recap offers "Try again" next to "Start talking". The words no
  longer say that the reader had enough, because the limit can be everyone's together. They say when
  more comes: at midnight in India.
- **Dec 28:** In a session, Play is on what Blurt kept, for the newest entry, and opens the recap. Pin and
  Share moved to the person's own words. Pins, circles and pictures now offer their own sentences, and
  no longer the takeaways, because nobody wants to share what an AI wrote as their own.
- **Dec 28:** The recap button says "Where you left off", and no longer "Last time, in 30 seconds", which
  sounded like a playback of their recording. The tour says that Blurt sums it up in its own voice.
- **Dec 29:** Every book shows its drawn cover at once, and the real one fades in over it. Settings says
  that the books and covers come from Open Library, with a link, because they ask for that.
- **Dec 28:** The tour that points at the real buttons on Home is back, for the new Home. It starts by
  itself right after the first four steps, and from "Show me around" in Settings. That button no longer opens
  the four steps, and the steps now always end on Home. The library is @wrack/react-native-tour-guide again.
- **Dec 28:** Home on a phone shows only the book, its recap and the mic. What they said last is in the
  journal, one tap on the book away.
- **Dec 29:** Home says under "Where you left off" that the recap is made from what they said last time.
  The fourth step says: "Your book remembers what you felt, and tells you in your own language." The
  tour keeps its sentence about Blurt's own voice.
- **Dec 28:** The fourth step plays the recap of what they said a moment ago, for any book. While
  the backend writes it down and speaks it, they see their own words and what happens. The sound
  loads before Play shows, so it plays at once. Only someone who said nothing hears the example, which
  now says that it is from the sample book.
- **Dec 28:** The folds of the silk sway slowly on the web, like a curtain. They stand still for
  someone who asked their device for less motion, and on Android, which has no folds.
- **Dec 29:** The tour stops at Circle, between Journal and You. Before, its light passed over Circle
  without a word. On a phone the light fades there, so that it does not slide over the mic. The text
  says that the friends are examples for now.
- **Dec 28:** Four steps show a new person what Blurt is, in place of the first screen and the tour.
  They choose a book and talk inside the steps. For the sample book they see its last entry and
  hear its recap, and nobody asks them to talk about a book they have not read. The names of the
  11 languages take turns on the third one. Until someone talks, Home shows an example of what to
  say. "Show me around" in Settings opens the steps again. The tour library is gone.
- **Dec 28:** Recordings can be 3 minutes long. Takeaways and "Kept in your journal" show in full on
  Android: the bubble was too narrow there, which a browser does not show.
- **Dec 29:** Book search starts at the third letter, and then searches at most twice a second while
  someone types. The last search always has the whole text. A book added by hand no longer needs an
  author.
- **Dec 28:** Circle is built, with example friends until the backend has real ones. An entry can go
  to a circle, and a circle can pick from the journal. Sharing copies the words, so a later
  correction does not change them, but deleting the entry takes them away. The picture card is
  now a choice in the same Share sheet. Covers without a picture choose their drawing in a new way,
  because too many books had the same one.
- **Dec 28:** Settings opens from the side menu on the web, and from above the card on a phone. The
  button on the card changes the card: name, line, colours and picture.
- **Dec 29:** On an iPhone, a page now makes room for the keyboard, so the name of a new circle and the
  fields of the sharing card stay in view. Still to check on a real iPhone and on Android.
- **Dec 28:** You has a tall profile card with the last three books in place of a photo, and soft
  light behind the page. The light is drawn as SVG, because older Android cannot blur.
- **Dec 27:** You is now about the reader, and Settings has its own page behind the button at the
  top. A phrase can be typed on You, or pinned from an entry. Deleting an entry also takes its
  pinned phrase away.
- **Dec 29:** "Delete my data" now deletes everything on the backend in one step, also the titles of the
  books. The text says so, and that copies in the backups are gone after about two weeks.
- **Dec 28:** The Talk button says "Blurt" in every language. The logo is beside the name at the
  top.
- **Dec 28:** The sample button opens Home with the tour. Before, it played the recap at once.
- **Dec 29:** Settings is a list of parts, and one part is open at a time: beside the list on a wide screen, on a
  page of its own on a phone. The voice and the language of the recap are together under Recap.
  A new part is one line in `sections.ts` and one in `Section.tsx`. `/settings?section=recap` opens a part directly.
- **Dec 29:** Settings asks "Who tells you your recap?", with a woman's or a man's voice. A woman speaks
  until they choose. After a change, the next recap is made in the new voice. The sample book keeps its
  one ready voice.
- **Dec 27:** The app no longer asks for the chapter or shows it. Every new entry has an empty
  `chapter`, which the API allows. The tour has 4 steps now.
- **Dec 27:** A short tour points at the main buttons the first time someone has a book. It uses
  `@wrack/react-native-tour-guide`, which works on the web and on Android. Settings can show it
  again. No internet, a slow recap, the daily limit and a recording without words each say what
  happened and what to do. What waited for the internet is sent by itself. On the web, every page
  now loads at the start, because a page that was not opened yet broke without internet.
- **Dec 27:** While someone looks for a book, the question and the search stay in view. Only the
  box with the books scrolls, on Home and on the screen for another book.
- **Dec 27:** The text of a recap fades at its edges, and its scroll bar is at the edge of the
  panel. No ring around a selected text box. "Currently reading" stands above the book on Home.
- **Dec 27:** Adding a first book stays on one page: the books open under the search. Skeletons
  show the place of books, a journal, a recap and an entry that are on their way.
- **Dec 27:** Recaps come from the backend, and speak. The sample book plays its ready recap. A new
  entry does not cut off a recap that is playing, but a correction takes the old one away. The
  sound of a recap is private: a browser keeps it only until the page closes, and "Delete my data"
  removes it from a phone. Recordings stop at 1 minute.
- **Dec 27:** Book search, books and entries come from the backend. The device keeps a copy. A
  review found and fixed: a chapter that was forgotten after closing the app, private data that
  stayed after "Delete my data", a recording that two open tabs could lose, and a deleted entry
  that could come back.
- **Dec 27:** The app and its sample book speak 10 Indian languages and English. Tests fail if a
  language misses a text, and `make app-check` refuses text written straight into a screen.
- **Dec 27:** Screens for slow loading, a wrong link and a crash. Tests check that every theme
  is readable.
- **Dec 27:** Sharing card: three looks, two shapes, and a picture to share or download.
- **Dec 27:** First time: a sample story with a ready recap, on the first screen.
- **Dec 27:** Settings: recap language, letters, theme, what happens to a voice, and delete my
  data.
- **Dec 27:** GitHub builds the Android app file. The app has an icon, a splash screen and a
  link preview.
- **Dec 27:** The recorder and the outbox are now checked in every order of taps, answers,
  failures and closing the app, not only in the orders we thought of. It found two real
  faults: a recording was called safe before it was on the disk, and a fast cancel and start
  could stop the new recording. A browser test found a third: leaving Home while the
  microphone was starting left it on. All three are fixed.
- **Dec 27:** Talk, books, journal and recap screens built, with stand-ins on the device for
  the endpoints that do not exist yet. The reader's token and the words are real.
- **Dec 26:** Phase 0 built: Expo app, menu, themes, fonts, API client and `make` commands.
  Plan changed to match the new direction: journaling only, web first.
- **Dec 26:** First version, from the whiteboard, written by the backend side for the
  frontend lead to take over.
