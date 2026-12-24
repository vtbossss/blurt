# App (`apps/client`)

The Expo app in TypeScript. One codebase for Android, iOS and web.

```text
client/
├── assets/                  Icons, fonts and images
└── src/
    ├── app/                 Screens and navigation only
    ├── components/          Pieces shared by two or more features
    ├── features/
    │   ├── reading-session/ Pick a book, start, quiet screen, finish
    │   ├── journal/         Record an answer, see saved notes
    │   ├── recap/           Play "previously in your book"
    │   └── sharing/         Sharing cards, only if there is time
    └── lib/                 General helpers, such as the API setup
```

## Rules

- Call the backend only through `packages/api-client`.
- Keep screens thin. Logic goes in its feature folder.
- Do not import one feature from another.
- Never put a secret here. Everything in the app can be read by its users.

## Setup

To be added with the first code.
