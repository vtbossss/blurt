# API contract

**Draft. Agree on this together before building.** It is a proposal for the core
loop, so both sides can start at the same time.

| Method | Path | What it does | App sends | Backend returns |
|---|---|---|---|---|
| GET | `/health` | Check the backend is up | Nothing | Status |
| GET | `/v1/books` | List the reader's books | Nothing | Books |
| POST | `/v1/books` | Add a book | Title, author | Book |
| POST | `/v1/books/{book_id}/entries` | Turn a recording into a journal entry | Audio file, chapter (optional) | Transcript and short notes |
| GET | `/v1/books/{book_id}/entries` | Show the journal | Nothing | Entries, newest first |
| POST | `/v1/books/{book_id}/recap` | Make the recap | Nothing | Recap text to show, and audio |

The rules on languages, script and long recordings are in
[decision 3](decisions/0003-voice-and-language.md).

## To agree

- Which audio formats phones and browsers record, and whether Saaras accepts each.
  **Test this first.**
- The longest recording allowed. The backend splits anything over 30 seconds
- What the app says when someone speaks a language the recap voice does not support
- How the recap audio is returned: a link or the file itself
- One error format for every endpoint
- How the backend knows who the reader is, if there are no accounts

Once the backend exists, its generated OpenAPI file becomes the exact reference.
This page then only explains the decisions behind it.
