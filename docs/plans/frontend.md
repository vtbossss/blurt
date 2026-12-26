# Frontend plan

> **Only the frontend lead and their agent edit this file.** Backend agent: read it, and
> put anything you need in your own plan. The rules are in [README.md](README.md).

**Covers:** `apps/client`: the UX, the UI, the web app and the Android app, all in
TypeScript. iPhone comes later.

This first version was written from the team whiteboard by the backend side. From here it
belongs to the frontend lead. Change anything in it, including the design suggestions.

## Where we are

- **Updated:** Dec 26, 2026
- **Working on:** phase 0, not started
- **Works on `main`:** nothing yet, only folders and docs
- **Blocked by:** nothing. Use fake responses until an endpoint is ready

## Need from the other side

- [ ] The API agreed and moved into the [API contract](../api-contract.md). The proposal
      is in the [backend plan](backend.md#api-proposal).
- [ ] The backend's public HTTPS address, needed to test on a real phone.
- [ ] Ready-made audio for the sample story, in each demo language.

## Decide first

- [ ] **Expo:** say yes or no. This plan assumes yes, because one TypeScript codebase then
      covers web and Android. If not, change phase 0 before starting.
- [ ] **Screens:** the "UI Mockup with Flow" page on the whiteboard was empty when this
      was written. Once it is ready, it wins over the layouts suggested here.

## How it should feel

- **Very minimal, zero headache to start.** One main thing on each screen.
- **The voice is the hero.** One tap starts talking.
- **A conversation, not a performance.** No scores, streak pressure or "wrong answer".
- **The phone stays out of the way** while someone reads.
- **Their language first.** Whatever they speak is what they see and hear back.

Inspiration from the whiteboard: **slice** makes payments very easy, **Fold** has simple
and intuitive flows, and **Clash Royale** puts its sections in a bottom bar.

## The main flow

```text
Open the app
  -> Hear the recap of your last book (if there is one)
  -> Start reading: phone face down, dark and quiet
  -> Finish: mic ready, small hint, just talk
  -> See your takeaways, fix anything wrong
  -> Saved. Next time, the recap plays first
```

## Screens

| Screen | What it does | Phase |
|---|---|---|
| Home | The book you are reading, its recap, and the main button | 1 to 3 |
| Talk | Record, with a small hint. Shows time and sound level | 1 |
| Add a book | Search, tap the right one, or "Add it myself" | 2 |
| Takeaways | What was saved, with edit | 2 |
| Journal | Every book, and the entries inside it | 2 |
| Recap | Plays "Previously in your book" with its text | 3 |
| Reading | Zen mode: dark, quiet, one Finish button | 4 |
| First time | The sample story, step by step | 4 |
| Settings | Language, English letters or native script, delete my data | 4 to 5 |
| Card | Design and share a line | 6 |

**Bottom bar.** The whiteboard asks for four sections: Read, Journal, Community and More.
Community comes last, so suggest starting with Read and Journal, with settings under More.
Do not show a section that does nothing.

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

- [ ] 0.1 Expo app in TypeScript, with strict type checks
- [ ] 0.2 Folders as in `apps/client/README.md`: screens, features, components, lib
- [ ] 0.3 Navigation, with one placeholder for each phase 1 to 3 screen
- [ ] 0.4 Basic design pieces: colours, text sizes, spacing, button, card, sheet
- [ ] 0.5 Fonts that cover all 10 Indian scripts on Android and web
- [ ] 0.6 Backend address from `EXPO_PUBLIC_API_URL`. No secrets in the app
- [ ] 0.7 Use `packages/api-client` for every call. Until it exists, use fake responses in
      the agreed shapes
- [ ] 0.8 On first open, call `POST /v1/readers` and keep the token: secure storage on
      Android, browser storage on web
- [ ] 0.9 GitHub check for types and style on every pull request
- [ ] 0.10 Setup steps in `apps/client/README.md`

# Phase 1: Speak

**Done when:** you talk on a real Android phone and in Chrome, and see your words.

This is the riskiest part, so do it before designing more screens.

- [ ] 1.1 Ask for the microphone only when someone first taps to talk, and say why
- [ ] 1.2 Record with `expo-audio`. It makes M4A on Android and WebM on web
- [ ] 1.3 Talk screen: big button, time, moving sound level, stop, cancel
- [ ] 1.4 The small hint: "What stayed with you?" It fades once they start talking
- [ ] 1.5 Stop at the 3 minute limit, with a warning 15 seconds before
- [ ] 1.6 Send the recording and show the text
- [ ] 1.7 Keep the recording on the phone until the backend confirms it is saved
- [ ] 1.8 Handle: microphone refused, no speech, weak connection, app closed while recording
- [ ] 1.9 Pick a language on first use. Offer only the 10 Indian languages and English
- [ ] 1.10 Give the backend side test recordings from Android and Chrome, short and long

**Watch out:** browsers only allow the microphone on HTTPS or `localhost`. A phone opening
your laptop's address over plain HTTP will not record on the web.

# Phase 2: Books and journal

**Done when:** you can add a book, speak, close the app, and find it all again.

- [ ] 2.1 Add a book: search as they type, with a short pause so it does not search on
      every letter
- [ ] 2.2 Results with cover, title and author. Tap the right one
- [ ] 2.3 "Add it myself", always visible, with title and author
- [ ] 2.4 A nice cover for books that have none
- [ ] 2.5 Home opens on the last book read, with one tap to change it
- [ ] 2.6 Ask for the chapter after talking. Suggest the next one, so it is one tap
- [ ] 2.7 Takeaways screen: what the AI kept, with edit and delete for each
- [ ] 2.8 Show the full transcript behind a tap
- [ ] 2.9 Journal: books, then entries by date and chapter
- [ ] 2.10 Delete an entry, with a check first
- [ ] 2.11 If the language cannot be spoken back, say so kindly. The entry is still saved
- [ ] 2.12 Send a `client_id` with each recording, so a retry is not saved twice

# Phase 3: Recap

**Done when:** you open the app the next day and hear your own words, with nothing to set up.

This is the moment judges should remember.

- [ ] 3.1 "Previously in your book" card on Home, ready to play in one tap
- [ ] 3.2 Recap screen: play, pause, replay, progress, and the text as it speaks
- [ ] 3.3 Make it feel like the start of a series episode. Let the look follow the mood
- [ ] 3.4 "Whole book so far", as a second choice under the main recap
- [ ] 3.5 Go straight from the end of the recap to Start reading
- [ ] 3.6 A waiting state if the recap is not ready yet
- [ ] 3.7 Handle silent mode, headphones, and a phone call in the middle
- [ ] 3.8 Browsers block sound that starts by itself, so on web it always needs a tap

# Phase 4: Reading and first time

**Done when:** someone who has never seen Blurt gets to their own recap in about a minute,
without help.

**Zen mode**

- [ ] 4.1 Start reading: the screen goes dark and quiet. No timer
- [ ] 4.2 Say "put your phone face down" once, then stay out of the way
- [ ] 4.3 One Finish button, which opens the Talk screen with the mic ready
- [ ] 4.4 Remember the session if the app closes, and offer to finish it
- [ ] 4.5 Test: can turning the phone face up bring back the Finish button by itself?

**First time**

- [ ] 4.6 Pick a language
- [ ] 4.7 Hear a ready recap straight away. The audio is inside the app, so it is instant
- [ ] 4.8 Read about 5 lines of the sample story
- [ ] 4.9 Tap to talk, and say what stuck
- [ ] 4.10 Hear your own recap, then "Now add your book"
- [ ] 4.11 Skip on every step, and replay it later from Settings
- [ ] 4.12 If they do not speak or the mic is refused, play the ready example

**Settings**

- [ ] 4.13 Language, and native script or English letters

# Phase 5: Ready to submit

**Done when:** a stranger can open the link or install the app and finish the flow.

- [ ] 5.1 Host the web app on HTTPS, and give the backend side its address
- [ ] 5.2 Build an Android app file that installs on a phone without our laptops
- [ ] 5.3 App name, icon, splash screen and link preview
- [ ] 5.4 Go through every loading, empty, error and offline state
- [ ] 5.5 Test on a small cheap Android phone, on mobile data, in a noisy room
- [ ] 5.6 Watch 3 to 5 people use it without helping. Fix what stops them
- [ ] 5.7 "Delete my data" in Settings
- [ ] 5.8 Say plainly what happens to their voice: turned into text, then deleted by us
- [ ] 5.9 Record the demo video on a real phone: English book, Hinglish journal, two
      evenings. The whiteboard storyboard is the script
- [ ] 5.10 Never write "any language" in the app or the video

# Phase 6: Sharing card

Works with one user, with no account. Three samples are on the whiteboard.

- [ ] 6.1 After an entry, ask "Any line that stayed with you?" Say it or type it
- [ ] 6.2 Card with the line, the reader's own thought, the book and author, and Blurt
- [ ] 6.3 **Look:** themes that set background, colours and font. Start with Tense,
      Romantic and Classic
- [ ] 6.4 **Words:** the line alone, or with their thought in their language
- [ ] 6.5 **Shape:** tall for stories and status, square for posts and chats
- [ ] 6.6 Save as a picture and share to any app: Instagram, WhatsApp, X, LinkedIn
- [ ] 6.7 On web, download the picture where sharing is not available
- [ ] 6.8 Keep the line short, and always name the book and author

# Phase 7: More ways in

**Type instead of speaking**, for shy moments

- [ ] 7.1 A small "Type instead" link under the talk button. Talking stays the main way
- [ ] 7.2 Accept Hinglish, or Tamil in English letters, and show it back the same way

**"Ask me first"**

- [ ] 7.3 A small button next to the recap. Playing the recap stays the default
- [ ] 7.4 Hear a question from your own journal, answer by voice, then hear the recap
- [ ] 7.5 Keep it kind. No scores, and never "wrong"

# Phase 8: Pages

**Photo check**, for technical books

- [ ] 8.1 Take a photo of the chapter summary
- [ ] 8.2 Show what they got and what they missed, as help and not as a grade

**PDF in the app**

- [ ] 8.3 Open a PDF from the phone, and remember the page
- [ ] 8.4 Know the book and the page without asking
- [ ] 8.5 Keep the same quiet feel as zen mode

# Phase 9: The reader's profile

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

- [ ] 10.4 Community section in the bottom bar
- [ ] 10.5 Make a circle, invite by link, join, leave
- [ ] 10.6 Share a takeaway: a clear choice every time, never automatic
- [ ] 10.7 Friends' takeaways, hidden until you finish that chapter. "Tap to reveal" when
      the chapter is unknown
- [ ] 10.8 A friend's thought inside your recap

**1-day status**

- [ ] 10.9 Say a line or snap the page, then say why, in your language
- [ ] 10.10 Choose who sees it: my circle, a channel or everyone
- [ ] 10.11 Gone after 24 hours, but kept in your journal
- [ ] 10.12 Show the book and chapter first, so nobody gets a spoiler

**Wider community**

- [ ] 10.13 Pin books and lines to your profile, like pinned repos on GitHub
- [ ] 10.14 Channels
- [ ] 10.15 Anonymous book reviews
- [ ] 10.16 Report and block, on everything other people can post
- [ ] 10.17 A good empty state: a new community has nobody in it yet

# Phase 11: Later ideas

- iPhone app. The same code should cover most of it
- A small portable device for reading without a phone
- Paid plan
- Playing recaps in the background, for audiobook listeners

## Still to decide

- What does the main button say: Start reading or Tap to talk? Suggestion: Start reading,
  then Tap to talk once they finish
- Which four sections go in the bottom bar?
- What goes under More?
- Is the sample story The Monkey and the Crocodile?
- Where is the web app hosted?

## Log

Newest first.

- **Dec 26:** First version, from the whiteboard, written by the backend side for the
  frontend lead to take over.
