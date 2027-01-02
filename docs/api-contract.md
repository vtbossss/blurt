# API contract

**Agreed on Dec 26, 2026.** Both sides build on this. To change it, agree first, then update
this page before the code. The You page,
friends and circles were added on Dec 28.

Every endpoint below works on `main`. The [backend plan](plans/backend.md#ready-for-the-other-side) has more
about each one. The exact shapes come from the code, in `packages/api-client/openapi.json`. Something new is
agreed here first, and until it is on `main`, the app uses fake responses in the shapes we agreed on.

## Rules for every endpoint

- **Who is asking:** on first open, the app calls `POST /v1/readers` and gets a private
  token. It sends `Authorization: Bearer <token>` with every other `/v1` call.
- **Privacy:** a reader can only reach their own data. Asking for someone else's gives
  the same `404` as something that does not exist. The one exception is
  [what friends see](#what-friends-see), and what people share in [a circle](#circles) or as
  [a blurt](#blurts).
- **Errors** always look like this. The app decides what to do from `code`, and may show
  `message`:

```json
{ "error": { "code": "audio_too_long", "message": "Keep recordings under 3 minutes.", "retry": false } }
```

- **Too fast:** one internet address gets 600 requests and 30 new entries a minute. Over that, the answer is status 429 with
  `server_error` and `retry: true`, and the header `Retry-After` says how many seconds to wait.
- **Times** are UTC, like `2026-12-27T14:05:00Z`. The app shows local time.
- **Language codes** are Sarvam's, such as `hi-IN`. Odia is `od-IN`.
- Everything needs the token, also the recap audio. Only three do not: `GET /health`, `POST /v1/readers` and
  `GET /v1/covers/{number}.jpg`, because a picture cannot send one.

## Endpoints

Phases are the ones in [the plans](plans/README.md#phases). Later phases are added here when
we agree on them.

| Phase | Method and path | App sends | Backend returns |
|---|---|---|---|
| 0 | `GET /health` | Nothing | `status` |
| 0 | `POST /v1/readers` | Nothing | `reader_id`, `token` (shown once) |
| 1 | `GET /v1/me` | Nothing | Settings: `language`, `script`, `voice` |
| 1 | `PATCH /v1/me` | Any of `language`, `script`, `voice` | Settings |
| 2 | `GET /v1/books/search?q=` | Title or author | Matches: `title`, `author`, `cover_url`, `catalogue_id` |
| 10 | `GET /v1/books/popular` | Nothing | Matches, in the same shape as a search |
| 2 | `GET /v1/covers/{number}.jpg` | Nothing, also no token | The picture, or a redirect to Open Library |
| 2 | `GET /v1/books` | Nothing | Books, last read first |
| 2 | `POST /v1/books` | `title`, optional `author`, `cover_url` and `catalogue_id` | Book |
| 2 | `POST /v1/books/{id}/entries` | `audio` or `text`, `chapter`, `client_id`, optional `new_session` | Entry |
| 2 | `GET /v1/books/{id}/entries` | Nothing | Entries, newest first |
| 2 | `PATCH /v1/entries/{id}` | Any of `takeaways`, `chapter`, `page`, `percent` | Entry |
| 2 | `DELETE /v1/entries/{id}` | Nothing | Nothing |
| 3 | `POST /v1/books/{id}/recaps` | `scope`: `recent`, `whole_book`, or `session` with an `entry_id` | Recap |
| 3 | `GET /v1/recaps/{id}/audio` | Nothing | The audio file |
| 3 | `POST /v1/recaps/{id}/feedback` | `reason`: `too_formal`, `odd_voice` or `not_what_i_said` | Nothing |
| 8 | `POST /v1/books/{id}/checks` | Optional `entry_id` | [Check](#check-with-the-book) |
| 8 | `POST /v1/books/{id}/checks/photo` | `photo`, optional `language` | [Check](#check-with-the-book) |
| 5 | `DELETE /v1/me` | Nothing | Nothing |
| 10 | `GET /v1/me/login` | Nothing | `email`, shortened, or `null` for a guest |
| 10 | `POST /v1/me/login/code` | `email`, `language` of the app, such as `hi` | Nothing. Sends the email |
| 10 | `POST /v1/me/login` | `email`, `code`, optional `join` | `email`, `joined`, `moved_books`, `needs_yes` |
| 10 | `DELETE /v1/me/login` | Nothing | Nothing. This device is logged out |
| 10 | `DELETE /v1/me/login/others` | Nothing | Nothing. Every other device is logged out |
| 5 | `POST /v1/feedback` | `feeling`, `words`, or both | Nothing |
| 9 | `GET /v1/me/profile` | Nothing | Profile |
| 9 | `PATCH /v1/me/profile` | Any of `name`, `line`, `card_colours`, `card_picture` | Profile |
| 9 | `GET /v1/pins` | Nothing | Pins, newest first |
| 9 | `POST /v1/pins` | `client_id`, `text`, optional `entry_id`, `book_id`, `book_title`, `book_author` | Pin |
| 9 | `PATCH /v1/pins/{id}` | `text` | Pin |
| 9 | `DELETE /v1/pins/{id}` | Nothing | Nothing |
| 2 | `PATCH /v1/books/{id}` | Any of `pages`, `hidden_from_friends` | Book |
| 10 | `POST /v1/invites` | Optional `circle_id` | `code` (shown once), `expires_at` |
| 10 | `POST /v1/invites/open` | `code` | `from_name`, `circle_name`, `book`, `people` |
| 10 | `POST /v1/invites/accept` | `code` | `friend_id`, and `circle_id` or `null` |
| 10 | `DELETE /v1/invites` | Nothing | Nothing. All open invites of this reader stop working |
| 10 | `GET /v1/friends` | Nothing | Friends, newest first |
| 10 | `DELETE /v1/friends/{id}` | Nothing | Nothing |
| 10 | `GET /v1/circles` | Nothing | Circles, the one with the newest thought first |
| 10 | `POST /v1/circles` | `book`, `member_ids`, optional `name` | Circle |
| 10 | `PATCH /v1/circles/{id}` | `name` | Circle |
| 10 | `DELETE /v1/circles/{id}/members/{reader_id}` | Nothing. `me` means leave | Nothing |
| 10 | `POST /v1/circles/{id}/seen` | Nothing | Nothing |
| 10 | `POST /v1/circles/{id}/thoughts` | `thoughts` (each with `entry_id` and `text`), optional `hidden` | Circle |
| 10 | `PATCH /v1/circles/{id}/thoughts/{thought_id}` | `hidden` | Circle |
| 10 | `DELETE /v1/circles/{id}/thoughts/{thought_id}` | Nothing | Nothing |
| 10 | `GET /v1/blurts` | Nothing, `after` or `before` | [The window](#the-window) |
| 10 | `POST /v1/blurts` | `client_id`, `book`, `text` | Blurt |
| 10 | `DELETE /v1/blurts/{id}` | Nothing | Nothing |
| 10 | `POST /v1/blurts/{id}/felt` | Nothing | Nothing |
| 10 | `DELETE /v1/blurts/{id}/felt` | Nothing | Nothing |
| 10 | `POST /v1/blurts/{id}/reports` | `reason`: `rude`, `spoiler`, `private` or `other` | Nothing |
| 10 | `POST /v1/blurts/{id}/hide-person` | Nothing | `gone`: the IDs to take off the screen |

## Shapes

### Book

```json
{ "id": "b1", "title": "Godan", "author": "Premchand", "cover_url": null,
  "catalogue_id": "/works/OL26112603W", "last_chapter": "4",
  "percent": 37, "at_least": null, "page": 120, "pages": 322,
  "last_read_at": "2026-12-27T14:05:00Z", "entry_count": 3, "hidden_from_friends": false }
```

### Entry

```json
{ "id": "e1", "book_id": "b1", "client_id": "5f0c", "chapter": "4", "page": 120, "percent": null, "at_least": null, "language": "hi-IN", "mood": "tense", "has_idea": false,
  "transcript": "मुझे उसके भाई पे भरोसा नहीं है…",
  "transcript_shown": "Mujhe uske bhai pe bharosa nahi hai…",
  "takeaways": ["Uska bhai kuch chhupa raha hai"],
  "recap_available": true, "typed": false, "created_at": "2026-12-27T14:05:00Z" }
```

### Recap

```json
{ "id": "r1", "book_id": "b1", "scope": "recent", "language": "hi-IN",
  "text_shown": "Pichli baar aapki kitaab mein…", "audio_url": "/v1/recaps/r1/audio",
  "seconds": 28 }
```

### Profile

```json
{ "name": "Hana", "line": "Slow, and only at night", "card_colours": null, "card_picture": "books" }
```

### Pin

```json
{ "id": "p1", "client_id": "7c1e", "text": "A cow is a wish.", "book_id": "b1",
  "book_title": "Godan", "book_author": "Premchand", "entry_id": null,
  "created_at": "2026-12-28T04:00:00Z" }
```

### Friend

```json
{ "id": "f1", "name": "Asha",
  "reading": [ { "book": { "title": "Godan", "author": "Premchand", "cover_url": null,
                           "catalogue_id": "/works/OL26112603W" },
                 "last_read_at": "2026-12-28T00:00:00Z" } ] }
```

### Circle

```json
{ "id": "c1", "name": null, "started_by_me": true,
  "book": { "title": "Godan", "author": "Premchand", "cover_url": null,
            "catalogue_id": "/works/OL26112603W" },
  "members": [ { "id": "f1", "name": "Asha" } ],
  "seen_at": "2026-12-28T04:00:00Z",
  "thoughts": [
    { "id": "t2", "author_id": null, "author_name": null, "text": "The cow is his whole dream.",
      "hidden": false, "entry_id": "e1", "created_at": "2026-12-28T04:10:00Z" },
    { "id": "t1", "author_id": "f1", "author_name": "Asha", "text": "I think I know how this ends.",
      "hidden": true, "entry_id": null, "created_at": "2026-12-28T03:10:00Z" } ] }
```

### Blurt

```json
{ "id": "u1", "name": "Sleepy Peacock", "picture": "🦚",
  "book": { "title": "Godan", "author": "Premchand", "cover_url": null,
            "catalogue_id": "/works/OL26112603W" },
  "text": "The cow is his whole dream.", "language": "en-IN", "spoiler": false,
  "felt": 4, "felt_by_me": false, "mine": false, "created_at": "2026-12-29T10:05:00Z" }
```

### Check

```json
{ "kind": "ideas", "got": ["Small habits add up over time."], "look_again": null,
  "also": ["Change the room around you, and not only your willpower."],
  "question": null, "about": null, "about_entry_id": null, "photos_left": 3 }
```

### What the fields mean

- `chapter` is text, so "4", "Prologue" and "Part 2" all work. It can be empty, and the app does not ask
  for it. If the app sends none and the reader says one, such as "I finished chapter 4", we save "4". Circles hide spoilers in another way: see `hidden` in [shared thoughts](#shared-thoughts).
- `client_id` is a random ID the app makes for each recording or typed entry. If a weak connection
  makes the app send it twice, the backend saves it once.
- `new_session` is `true` for the first entry after "New journal". It then begins a reading session of its own, also
  minutes after the last one, so the recap of the last time starts there. Leave it out for all others. If that
  entry is deleted, the next one of its session takes its place.
- `text` is for people who type instead of speaking: 1 to 3,000 letters, with line breaks if they like.
  Send it in the same form, in place of `audio`. Both or neither gives `invalid_input`. Everything else is as
  for a recording, also the daily limit: each typed entry counts as 10 seconds of speech.
- For a typed entry, `transcript` and `transcript_shown` are both exactly what they typed. Hindi, or any of our
  languages, can be typed in its own script or in English letters. On Automatic, the takeaways and
  the recap's text come back in the letters they typed.
- `typed` is `true` for an entry that someone wrote, and `false` for one they spoke. Spoken words have gaps and
  repeats, so the app can offer the takeaways for those, and the own words of a typed one.
- `script` is `native` or `latin`. It only changes what is shown, never what is spoken.
- `has_idea` is `true` if they told something that the book teaches or explains. It only says when to offer a
  [check](#check-with-the-book).
- `mood` is one of `tense`, `sad`, `happy`, `romantic`, `funny`, `calm`, `curious`,
  `neutral`.

## Error codes

| Code | When | What the app could do |
|---|---|---|
| `unauthorized` | The token is missing or wrong | Get a new reader |
| `not_found` | It does not exist, or is not theirs | Go back |
| `invalid_input` | Something is missing or wrong | Show the message |
| `audio_too_long` | Over 3 minutes | Offer to record again |
| `audio_unreadable` | The file cannot be opened | Offer to record again |
| `photo_too_large` | The photo is over 10 MB | Make it smaller, and send it again |
| `photo_unreadable` | It is not a photo, or we found no text on it | Offer to take it again |
| `no_speech` | Nothing was said | "I couldn't hear you" |
| `language_not_supported` | A recap was asked for in a language Bulbul cannot speak | Offer the 10 languages plus English |
| `nothing_to_recap` | The book has no entries | Hide the recap |
| `daily_limit` | Too many AI calls, checks, photos, new invites, blurts or feedback today | Show the message |
| `name_needed` | Making or accepting an invite, without a name in the profile | Ask for a name |
| `circle_full` | The circle has 5 people | Show the message |
| `blurt_rude` | The blurt may hurt someone | Say so kindly, and keep the text in the field |
| `blurt_private` | It has a link, a phone number, an email address or other private details | Ask to take that out, and keep the text |
| `blurt_off_topic` | It is clearly not about a book, such as an advert | Say so, and keep the text |
| `sarvam_unavailable` | Sarvam failed, was busy or was too slow. The backend tries once more by itself only if Sarvam was busy or could not be reached | Offer to try again |
| `search_unavailable` | We do not have this book, and Open Library is slow or down | Say so, and offer to add the book by hand |
| `code_wrong` | The login code is wrong, used or older than 10 minutes | Say so, and offer a new code |
| `email_unavailable` | The mail service failed | Say so, and keep them as a guest |
| `server_error` | The backend itself broke | Offer to try again |

## You

**Profile.** A field left out of `PATCH` stays as it was. Friends can see the
name, and nothing else of it.

| Field | Rule | Start value |
|---|---|---|
| `name` | Up to 40 characters. Can be empty | `""` |
| `line` | Up to 120 characters. Can be empty | `""` |
| `card_colours` | `fever`, `monsoon`, `marigold`, `dream`, or `null` for the same as the app | `null` |
| `card_picture` | `books` or `letter` | `books` |

**Pins.** `text` is 1 to 200 characters.

- `client_id` works as it does for entries: the same one again gives back the same pin, with status 200.
- `entry_id` is only for a phrase from the journal, and `null` for one they typed. The pin then has the
  book of that entry. With a `book_id`, we take the title and author from that book. Without both, the
  app can send `book_title` and `book_author` by itself.
- An entry or book of someone else gives `not_found`. The IDs of the sample book are refused with
  `invalid_input`, so send a pin from there without them.
- A pin is a copy. Correcting its entry does not change it, but deleting the entry deletes it.
- Up to 1,000 pins. One more gives `invalid_input`.

In every text here, spaces at the ends go, and a line break becomes a space. We count characters
after that, and never bytes.

## Friends

There are no accounts. A friend is another guest.

### What friends see

- The name.
- Up to 10 books that they talked about, last read first, with the day but never the hour. Not the hidden ones.

Never what they said, a takeaway, a mood, a chapter, how many entries there are, a pin, the line or the card.

**The app must say this before someone makes or accepts an invite:** friends will see your name and the books
you read. A name that was typed earlier was only for the reader, so having one is not that yes.

### Invites

- The app makes a link from the `code`, and sends the code only in the body, so it is never in a log.
- A code works for 7 days, for up to 10 people. A wrong, old, used up or cancelled one gives `not_found`.
- Opening an invite changes nothing. Accepting makes the two people friends of each other. Accepting twice
  is fine. Your own invite gives `invalid_input`.
- Making or accepting one needs a name in the profile. Without it, the answer is `name_needed`.

### Friends

- `hidden_from_friends` hides a book, and starts as `false`. Hiding one works at once.
- `last_read_at` is the start of that day in UTC.
- Removing a friend works for both at once. It also cancels the open invites of the one who removes, so the
  other one cannot come back with an old link.
- `name` is empty if a friend has taken their name away again.
- 50 friends for each reader, and 10 new invites a day. Over the invites, the answer is `daily_limit`, and over
  the friends `invalid_input`, with a message to show.

## Circles

2 to 5 people who read one book together. `id` in `members` is the same person as in Friend.

- `member_ids` are 1 to 4 friends of the reader, and they are in at once. Someone who is not a friend gives
  `not_found`. `book` is the same as in `POST /v1/books`. It need not be on the reader's shelf, and is not
  added to it.
- With one friend, `name` is `null`, and the app shows both names. With more, a name of 1 to 40 characters is
  needed. If a circle of two grows, it gets the name of its book, and members can change that.
- The same people with the same book get the circle they already have, with status 200.
- `members` leaves out the reader who asks. It is empty if everyone else has left, and they can invite someone.
- Any member can invite with `circle_id`, up to 5 people. Accepting also makes the two friends of each
  other, but not of everyone in the circle. For a friend invite, `circle_name`, `book` and `people`
  are `null`.
- Any member can rename a circle that has a name. Only the person who started it can remove others. If that
  person leaves, the member who joined first takes over.
- Leaving or being removed deletes that person's thoughts there, and stops their invites to it. When someone is
  removed, all open invites to that circle stop, so they cannot come back with an old link. When nobody is
  left, the circle is deleted.
- Removing a friend deletes a circle of only those two. Bigger circles stay, and each person can leave.
- `seen` saves the time for this reader only. A new member starts with the time they joined.
- Someone who is not in a circle gets `not_found` for all of it.
- Up to 20 circles for each reader. One more gives `invalid_input`, with a message to show.

### Shared thoughts

- Nothing goes to a circle by itself. One call shares 1 to 20 thoughts, all of them or none.
- The entry must be the reader's own, and about the same book: the same catalogue ID or, if one of the two has
  none, the same title and author in any mix of capitals.
- `text` must be exactly one of the takeaways of that entry, or an exact part of its `transcript_shown`, with
  the same letters and line breaks. Otherwise it is `invalid_input`. So only what is in the journal can be shared.
  People can correct their takeaways, so this does not promise that they said it.
- The same `entry_id` and `text` in the same circle is saved once.
- **`hidden` is for spoilers.** Leave it out, and Blurt decides for each thought: does it tell what
  happens, a secret or an ending? Then tell the reader which ones it hid. If Blurt cannot look, they are hidden.
  Send `true` or `false` if the reader chose, and use `PATCH` to change it later.
- It is not a lock. The text is sent anyway, and the app covers it until a tap.
- A thought is a copy. Correcting its entry does not change it, but deleting the entry deletes it everywhere.
- **Someone who joins later sees only what is shared from then on.** The others never agreed to show them more.
- `thoughts` has the newest 100, newest first. For the reader's own, `author_id` and `author_name` are `null`
  and `entry_id` is set. For everyone else's, `entry_id` is always `null`.
- Only the author can take a thought back, or change `hidden`.

## Blurts

Short thoughts about books that everyone using Blurt can read. "Blurts" is only our working name: the app chooses
the name that people see.

**It is open for everyone since Dec 29.** The backend lead looks at the reports once a day. We can close it again: then every endpoint here
gives `not_found`, and the app leaves the window out.

**The app must say this before someone's first one:** everyone can read this. Your name and your journal stay private.

### The window

```json
{ "blurts": [], "gone": ["u7"], "newest": "9f3c.57", "start_again": false,
  "trending": null, "ask_again_in": 10 }
```

It is not a stream. While the window is on the screen, the app asks what is new. While it is not, the app does not ask.

1. **Open it:** `GET /v1/blurts` gives the newest 50, newest first.
2. **Stay up to date:** wait `ask_again_in` seconds, then ask `GET /v1/blurts?after=` with the last `newest`. It gives
   only what is new or changed, and usually nothing. Use `ask_again_in` from each answer, because we make it longer
   when many people are reading.
3. **Scroll down:** `GET /v1/blurts?before=` with the ID of the last blurt on the screen gives up to 50 older ones. If it
   gives none, that was the end. Keep the `newest` from step 1 or 2, and not the one of this answer.

- An ID in `blurts` that is on the screen already is a change, such as one more "felt this too": replace it. One that
  is not there, and is older than the last one on the screen, comes with scrolling. Leave it out.
- `gone` are the ones to take off the screen: deleted, hidden, or no longer among the newest 200. An ID that the app does not
  know is fine.
- If `start_again` is `true`, show `blurts` in place of everything. It happens after we restart the backend, or when the app has not
  asked for a long time, or missed more than 50.
- A blurt says nothing about who wrote it, only `mine`. `name` and `picture`, an emoji, are made up. They stay the same for each person,
  they cannot change them, and they are never the name in the profile. They are in English for everyone.
- Everyone sees every language. `language` can be `null` if we do not know it.
- `trending` is `null` until at least 10 different people are in the window. Then show the popular books in its place. After that, it has up to 5
  `blurts`, the ones that most people felt, and up to 5 `books`, each with its `book` and how many `people` talk about it. Each needs
  at least 3 different people, so one of the two lists can be empty. It only counts the newest 200, and never has a covered spoiler. It comes
  with every answer, so show the newest one.

### Posting

- `text` is 1 to 200 characters after tidying, as in [You](#you). `book` is the same as in `POST /v1/books`, and need not be on the
  reader's shelf. Show the book from the answer, because its title, author and cover come from our own list. That way nobody can
  put rude words or another picture on a book. A book added by hand can be posted too, but it has no cover. `client_id` works as it does for entries: the same one again gives back the same blurt, with status 200.
- There is no recording here. To say one, people talk in their journal, and post a takeaway from there. They can
  change it first.
- **Nobody sees a blurt before we have checked it.** A rude one, one with private details or a link, or one that is
  clearly not about a book is refused with its own code, and not saved.
- If we cannot check it now, it is not posted either: `sarvam_unavailable`, with `retry`. Keep the text in the field.
- `spoiler` is for the app to cover the text until a tap. Blurt decides it alone, and nobody can change it, also not the author. The text
  is sent anyway. Tell the author when theirs is covered.
- 5 a day for each person. Over that, or when an internet address or everyone together has used up the day, the answer is
  `daily_limit`. A refused one does not count, but after 20 tries a day it ends too. The fake Sarvam is not counted.
- On a laptop, the fake lets you see each answer: "He died" is covered, "You are stupid" is rude, "My neighbour Ravi is ill" is
  private, and "Buy now" is off topic.
- Only the author can delete one. For everyone else, it is gone the next time their app asks.

### Felt, reports and hiding

- "Felt this too" counts once for each person, and sending it twice is fine. Not for their own: that gives `invalid_input`.
- Someone who reports a blurt does not see it again, so take it off the screen. One internet address can send 10 reports a day. Over
  that, the answer is `daily_limit`. After three reports from different people, it is gone for
  everyone until one of us has looked at it.
- `hide-person` hides everything of the person who wrote that blurt, now and later, only for the reader who asks. That person never
  knows. `gone` has the ones to take off the screen at once.
- People cannot report or hide their own: that gives `invalid_input`. Offer to delete it.
- A blurt that is no longer there gives `not_found`. Then take it off the screen.

## Login

Agreed on Jan 1, 2027. While login is closed on a server, `GET /v1/me/login` gives `not_found`, and then the app
shows no login anywhere.

Everyone starts as a guest and keeps every feature. An email is a way back to the same journal, also on another
device. There is no password, and no separate sign-up: the same two calls do both. No passkeys.

```json
{ "email": "as…@example.com", "joined": true, "moved_books": [ { "from": "b7", "to": "b1" } ], "needs_yes": null }
```

- **The code** has 6 digits and works for 10 minutes, one time, only for that email and only on the device that asked for it. So a
  stranger cannot cancel someone's code. The newest one counts. After 5 wrong tries it stops working.
- **One minute between two codes.** Sooner gives status 429 with `Retry-After`. The app counts down by itself. Each
  day: 5 codes for one email, 5 from one device, 10 from one internet address and 90 for everyone. Over that,
  `daily_limit`.
- **The email is tidied.** Capitals never matter. For Gmail, dots and anything after a `+` do not matter either. An email
  that cannot receive anything gives `invalid_input`.
- **`POST /v1/me/login/code` gives the same answer for every email,** so nobody can find out who uses Blurt.
- **The token of the device does not change.** A new email is added to this guest, with `joined: false`. If the
  email has a journal already, this token opens that journal from now on, with `joined: true`. So one journal has
  many tokens, and a lost answer cannot lock anyone out.
- **A join needs a yes.** If the email has a journal, and this device has something too, a call without `"join": true`
  joins nothing. It answers with `joined: false` and `"needs_yes": { "books": 2 }`. After a yes, the app sends the same
  email and code again with `"join": true`. After a no, they stay a guest here. A join cannot be undone.
  `books` can be 0, for example with only a pinned phrase here. A guest with nothing at all joins without the question.
- **When two journals join, nothing is lost.** Everything of the guest moves: books, entries, pins, friends, circles
  and blurts. Settings and the profile stay as they are in the journal of the email, and take only what is empty
  there. IDs stay the same. Only a book that is in both keeps one ID, and `moved_books` says which.
  All of it happens, or none of it.
- **The same call again,** with the same token and code within the 10 minutes, gives the same answer. The first one can get lost.
- An entry with the old ID of a moved book gives `not_found`. The app then sends it again with the new one.
- A device that is logged in cannot add another email: `invalid_input`. It logs out first.
- `DELETE /v1/me/login` stops only this token. `DELETE /v1/me` also deletes the email and every token.
- `DELETE /v1/me/login/others` is for a lost phone. Every other token of this journal stops. Those devices start again as
  guests.
- The app tells people that we use the email only to log them in. So no news or feedback to it. It also says that our mail
  service, Resend, keeps each email for 30 days, also after someone deletes their journal.

## Deleting everything

`DELETE /v1/me` deletes the reader and everything of theirs, for good: settings, books, entries, recaps
with their sound, profile, pins, friends, invites, their place and thoughts in circles, and their blurts with
everything around them. It gives
status 204.

- The token stops working at once, and every call with it gives `unauthorized`. The app then starts
  as a new guest.
- So `unauthorized` as the answer to `DELETE /v1/me` means it is already done. The app must not make a
  new guest and try again.
- A recording that is still on its way is not saved. It gives `not_found` or `unauthorized`.
- Copies in our backups are gone after about 14 days.

## Feedback

What someone thinks of Blurt, for the two leads to read.

| Field | Rule |
|---|---|
| `feeling` | `love_it`, `okay` or `not_for_me` |
| `words` | Up to 1,000 letters. Line breaks stay |

- Send one of them, or both. With neither, the answer is `invalid_input`.
- It gives status 204 with no body. Each answer is saved, so turn the button off while it sends.
- Up to 5 a day from each reader. Over that, the answer is `daily_limit`.
- We save only the answer and the day, and delete it after 90 days. We never save who it was. So we cannot reply, and
  `DELETE /v1/me` does not delete it. Say so next to the text field.

## Adding the right book

1. The reader types a title, an author or both. Half words and small mistakes are fine. The backend looks in
   its own list of books first, and answers in a moment. Without a good match, it asks
   [Open Library](https://openlibrary.org), which is free and needs no key, and keeps those books for everyone.
   It never saves what someone typed.
2. The reader taps their book. That tap is the check that it is the right one.
3. If it is not listed, they add it by hand. The cover and catalogue ID stay empty.
4. If a book with the same catalogue ID is already saved, the backend returns that
   book instead of adding it twice.

If Open Library is slow or down, our own books still show, and adding by hand still works. Only if we have
nothing to show, the search gives `search_unavailable`. An empty list means that nobody knows the book.

**Popular books.** `GET /v1/books/popular` gives 20 well-known books for someone who does not know where to start,
half of them Indian. Each has all four fields of a search match, also a cover, so it can go to `POST /v1/books` as it is.
Show them in the order they come: first the books that at least 3 different people talk about in [Blurts](#blurts), and then our own picks. So
the list changes. Never keep it in the app: ask for it again when someone opens the screen.

`author` can be left out for a book added by hand, because some people do not know it. It is then `""`.

`cover_url` is an address on our own server, because Open Library takes 3 to 5 seconds for each cover. Show it as it is, and
never build one. The first person who sees a cover can still wait. If we have no copy, the address sends the phone on to Open
Library. Books that were saved before get the new address too, and `POST /v1/books` takes both.

## How far they are

The progress bar of a book is its `percent`, from 1 to 100. If it is `null`, there is no bar. It comes from the newest entry that
says how far they are: its page out of all `pages`, or a share such as "halfway".

**Each entry has a small tag for it,** next to the time: "p. 120", "50%", or "+ page" if it has neither. A tap changes it. We never
ask for it, and an entry without one is fine. There are three ways to fill it in, for spoken and typed entries alike:

1. **They type it into the tag.** Send `page` with `PATCH /v1/entries/{id}`, or `{ "percent": 100 }` for a button like "I finished it".
2. **They say it,** in any of our languages: "I'm on page 120", "page 45 of 210", "I'm halfway", "I finished the book". Then the new entry
   has its `page` or `percent` at once, so only show it. "I read 20 pages today" or a finished chapter changes nothing.
3. **We suggest it from the story.** If they say "his brother poisoned the cow", the new entry has `at_least`, such as 24: they must be at
   least that far. Only then, ask in one small line under the entry: "Sounds like you're at least 24% in. Right?"
   - **Yes:** send it as `percent`. **No:** send `{ "at_least": null }`. A page is an answer too. Until then the bar does not move.
   - The book has the furthest `at_least` that is still open, for a lighter part of the bar. It is there only if it is further than the bar.
   - We know the stories of 685 well-known books, and most entries tell no event. So most of the time it is `null`, and then ask nothing.

The rules:

- An entry has a `page` or a `percent`, never both. A new one takes the place of the other two, and `null` takes one away.
- The newest entry that has one counts. After deleting that entry, the bar goes back to the one before.
- **`pages`** is how many the book has. It comes from Open Library, and is the middle one of all editions, so their own
  copy can have another number. Send theirs with `PATCH /v1/books/{id}`. It counts only for this reader, and `null` brings ours back.
- If they are further than the number that we had, it was wrong for their copy. Then `pages` is `null`, so ask them once.
- If they sent a number themselves and then go past it, both stay as they are, and the bar is full.
- `page` and `pages` are from 1 to 20,000.
- It changes nothing else: the recap stays, and costs nothing.
- **The chapter** does not move the bar, because nobody knows how many a book has. If they said it, it is in the entry already.
- Friends never see it.

## Check with the book

"Did I get it?" After an entry, or next to a recap, someone can ask what the book says about their thoughts. It is
help, and never a grade. **Never show a score, and never say "wrong".** They always start it themselves.

`POST /v1/books/{id}/checks` with `{ "entry_id": "e1" }` looks at that entry. With `{}` it looks at everything they
said about the book. Status is always 200, and it takes a few seconds. The answer has one of three kinds:

| `kind` | When | What the app shows |
|---|---|---|
| `ideas` | We know the ideas of this book, and they spoke about one | `got` as "You got". `look_again` as "One thing to look at again". `also` as "The book also says" |
| `question` | We do not know this book, or they spoke about something else | `question`, with `about` above it as "You said". They answer, or skip |
| `nothing` | There is nothing good to say or ask | "Nothing to check here yet". No error |

- `got` has up to 3 ideas, in our words. `look_again` is one idea of the book that they told the other way round, or
  `null`. Each list can be empty, so leave out its title then.
- `also` has ideas that they have not spoken about, and **only from the part they have read**. So it is empty if the book has no
  `percent`. It is empty too if there is a `look_again`, because one thing at a time is enough.
- **Their answer to a `question` is a normal entry.** Send it to `POST /v1/books/{id}/entries`, spoken or typed. Then thank
  them, and show `about` next to their new words. There is no second answer from us.
- `about` is one of their own takeaways, and `about_entry_id` is its entry.
- Everything comes in the language and letters of their entry.
- We know the ideas of 116 well-known non-fiction books. For a novel it would give away the story, so there we only ask.
- **Others follow by themselves.** After someone gets a `question` or sends a photo for another book, we look for a public page about
  that book in the background, and write its ideas. So the same book can give `ideas` the next time, for everyone. We use only its title and
  author from our own book list, and never who asked, their words or their photo. Not for books that they added by hand.
- Nothing that they said or sent is saved from a check, so asking again makes a new one. It never changes a recap.

**A photo of the chapter summary** is a small extra, for a book we do not know. `POST /v1/books/{id}/checks/photo` takes one
`photo` as a form: JPEG, PNG or WebP, up to 10 MB. A screenshot of an ebook is fine. It compares the page with everything they said about
the book. The answer is `ideas`, with up to 3 in `also`, or `nothing` if the page explains no ideas.

- It can take up to a minute, so show that we are reading.
- `language` is the one of the page, such as `hi-IN`. Without it, we guess from the title of the book.
- **3 photos a day for each reader, and 50 for everyone.** `photos_left` says how many they have. At 0, hide the photo
  button. The rest still works.
- **Say this next to the button:** "Sarvam AI reads your photo, and keeps it for up to 8 days. We never keep it." So
  never say that it is deleted at once. We take out where and when it was taken before we send it. The 8 days are from
  Sarvam's page on Document AI, but another page says that a workspace keeps everything until its owner sets a
  period. So the backend lead checks that setting before this goes live.

**Never pushy.** The app keeps track of this, on the device:

- Offer it in one small line under a new entry, only if its `has_idea` is `true`: "Want to check this with the book?"
- At most once a day. After they ignore it twice for a book, never again for that book.
- A small button next to the recap stays, for when they want it. Playing the recap stays the first thing.

## Recaps

`POST /v1/books/{id}/recaps` gives the recap to play. Ask each time someone opens it, and the backend decides if it
needs a new one. Status 201 is a new one, which takes a few seconds. Status 200 is the saved one, which comes at once.

| `scope` | What it tells | Up to about |
|---|---|---|
| `recent` | Only the last time they read. In a long session, only the newest thoughts | 35 seconds |
| `whole_book` | Everything so far, from the first thing they said to the last, as one story. It never says "last time" in the middle. A long journal is told in about 10 sentences | 55 seconds |
| `session` | One session, old or new, from its first thought to its last. It begins with "That time", and not with "Last time" | 55 seconds |

- For `session`, also send `entry_id`, the ID of any entry in the session that is open:
  `{ "scope": "session", "entry_id": "e1" }`. The backend finds the rest of that session. Without it, or with it for
  another `scope`, the answer is `invalid_input`. An entry that is not in this book gives `not_found`.
- If another recap tells the same, `session` gives that one, so nobody pays twice. This happens if the book has only one
  session, and if they said only one thing in the newest one. Its `scope` is then `whole_book` or `recent`, so for a title use
  what you asked for.
- We save one recap for each session, so an old one plays at once and for free the second time. It never plays another
  session. If nothing in it is about the book, the answer is `nothing_to_recap`.
- What they say within 3 hours of each other is one session, unless an entry came with `new_session`.
- After only one entry, `recent` and `whole_book` say the same, and the second is free. From two entries on they are two recaps, also
  when both are from the same session.
- Each new one counts for the daily limit. Over it, or if Sarvam is down, the last one plays. Only if there is none,
  the answer is `daily_limit` or `sarvam_unavailable`.
- Changing or deleting an entry deletes the recaps of that book. Ask again for a new one.

**"Didn't sound right?"** `POST /v1/recaps/{id}/feedback` takes one `reason`: `too_formal`, `odd_voice` or
`not_what_i_said`. It gives status 204 with no body. Only the first answer for each recap counts, so sending it twice is
safe. We never save who answered, or what the recap said. The ready recap of a sample book has no ID, so do not ask
there.

## Voice and language

The rules on languages, script and long recordings are in
[decision 3](decisions/0003-voice-and-language.md). A recording can be up to 3 minutes. The
backend splits anything over 30 seconds.

**Who speaks the recap** is the setting `voice`: `woman`, `man`, or `null` until they choose, which plays a
woman's voice. The backend picks the real voice in each language, so the app never sees its name. After a
change, each recap they already have gets the new voice the next time they open it. It says the same words, but
has a new `id`, takes a few seconds, and counts as a new recap. If we cannot do it now, the old one plays.

## Still to test

- Whether Saaras accepts what phones and browsers record: M4A from Android and WebM from the
  web. **Test this first,** in phase 1.

Once an endpoint exists, the generated `packages/api-client/openapi.json` is the exact
reference for it.
