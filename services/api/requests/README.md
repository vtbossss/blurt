# Try the API

These files send real requests to a backend and check its answers. They are plain text, like
`.http` files. The tool is [Hurl](https://hurl.dev), and it runs in Docker, so there is nothing to
install.

| Command | What it does |
|---|---|
| `make api-try` | Try the backend on your laptop. Start it first with `make dev` |
| `make api-try on=live` | Try the live server |
| `make api-try on=https://some-address` | Try any other backend |
| `make api-try file=me.m4a` | Send your own recording |
| `make api-try show=yes` | Also show every request and answer. Tokens stay hidden |

You can combine them, such as `make api-try on=live file=me.m4a show=yes`.

- **Credits:** on your laptop, the fake Sarvam is free. Anywhere else, speech is left out unless you
  add `file=`, because it uses real credits.
- **Tokens:** you never need one. Each file starts its own guest.
- **On the live server,** each run leaves one or two guests behind, one with two books, and one internet address
  can start 100 a day.
- **The dashboard does not count these tests,** because they call themselves `blurt-test`. If you try the live
  server in another way, such as with `curl`, send that name too: `--user-agent blurt-test`. What Sarvam charges still
  counts, and so do errors on our side.
- **Your recording** is never saved in this repo. Keep it that way: the repo is public.

| File | What it tries |
|---|---|
| [`health.hurl`](health.hurl) | The backend runs and reaches its database |
| [`guest.hurl`](guest.hurl) | A new guest, and their settings |
| [`refused.hurl`](refused.hurl) | What strangers must not be able to do |
| [`books.hurl`](books.hurl) | Search for a book, add books and list them. It uses the real Open Library, which is free |
| [`you.hurl`](you.hurl) | The reader's name and card, and the phrases they pin |
| [`friends.hurl`](friends.hurl) | Two guests become friends with a link, hide a book, start a circle, and stop being friends |
| [`blurts.hurl`](blurts.hurl) | Someone posts a blurt, another person sees it, and it is deleted. Only on your laptop, because everyone could read it |
| [`login.hurl`](login.hurl) | A guest adds an email with a code, a second device opens the same journal, and a third one joins it after a yes. Then they log out. Only on your laptop, where nothing is sent and the code is always 123456 |
| [`speech.hurl`](speech.hurl) | A recording becomes an entry in a book. Then the entry is changed and deleted |

**New endpoint?** Add its request to one of these files. A test fails until you do. To colour the
files in your editor, install its Hurl extension.
